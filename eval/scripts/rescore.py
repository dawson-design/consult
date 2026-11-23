#!/usr/bin/env python3
"""Rescore finished Harbor jobs offline against the current task tests.

  uv run --project eval eval/scripts/rescore.py runs/<job> [runs/<job> ...]
                        [--tasks a,b] [--concurrency 4] [--dry-run]
                        [--rejudge [--yes] [--suffix rejudged]]
                        [--environment-checked REASON]

Per trial it rebuilds the final workspace: the task image's /app scaffold
with the final step's judge-bundle.md applied. It then runs the task's current
tests/ in that image as Harbor's shared verifier does, with the final step's
agent logs at /logs/agent and CONSULT_EVAL_SKIP_JUDGE=1, so no model is called.
The judge saw the same bundle, so the trial keeps its original judge score and
the reward is recomputed with the weights in the task's tests/reward.toml. A
multi-step trial's reward is its final step's (multi_step_reward_strategy =
"final"); its first step is copied unchanged.

Output goes to <job>-rescored/, in the layout lift.py reads, with rescore.md
and rescore.json listing old and new values per trial. A trial is not scored
when the original run recorded no reward (a crashed judge leaves no judge
score to keep), when its bundle is missing, truncated, or does not apply,
when the task's environment/ changed since the trial ran, when the verifier
fails, or when the verifier's rebuilt judge-bundle.md differs from the
original. Such a trial's result.json carries a RescoreError, so lift.py lists
it as a failed trial. The bundle holds only the agent's changes, so the bundle
comparison cannot see a scaffold edit. The environment/ check covers that: it
compares the digest run.py recorded in the job's environment-digests.json, or,
for a job without one, the trial's start time with environment/'s last change.

--environment-checked REASON scores trials whose environment/ changed anyway,
for when you have checked that the scaffold the agent saw matches today's (the
same instructions and the same files the agent read, for example). It applies
only to jobs without a recorded digest; a digest that differs still stops the
trial. REASON goes into each such trial's notes, and lift.py lists those trials.

--dry-run builds the images, rebuilds every workspace, and prints the flags.
It runs no verifier and writes nothing.

--rejudge runs the rubric judges again instead of keeping the original judge
score. The verifier gets CLAUDE_CODE_OAUTH_TOKEN and no CONSULT_EVAL_SKIP_JUDGE,
so tests/test.sh calls tests/judge_runner.py as a live run does, and the trial
takes the new rubric score and judge-items.json. Each judge call bills the
maintainer's Claude subscription through the official `claude` CLI, so
--rejudge prints the planned call count and stops unless --yes is given.
Trials run one at a time: the runner already makes two calls at once. Only
code tasks with a rubric can be rejudged; the original run needs no recorded
reward. Output goes to <job>-rejudged/, or <job>-<suffix>/ with --suffix, so a
repeat pass can sit beside the first.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from itertools import chain
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent.parent
TASKS_DIR = EVAL_DIR / "tasks"
sys.path.insert(0, str(EVAL_DIR / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "verifier" / "shared"))
import baseline
import consult_lib as cl
import lift
from bundle import Bundle, RebuildError, parse_bundle
from sync_tests import step_names

HUNK_RE = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
# Host git must ignore the user's config: a global diff or apply setting changes the result.
GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
VERIFIER_ENV = {"CONSULT_EVAL_SKIP_JUDGE": "1"}
# Harbor's build_execution_command for /tests/test.sh with the verifier's stdout path.
VERIFIER_COMMAND = "(/tests/test.sh) > /logs/verifier/test-stdout.txt 2>&1"
VERIFIER_TIMEOUT_SEC = 900
# A live verifier gets 60 minutes (task.toml); the judges dominate it.
REJUDGE_TIMEOUT_SEC = 3600
SUMMARY_KEYS = ("verification", "proof", "change_quality", "reward")
# Harbor's exceptions from the verifier stage, which a rejudge that scores the trial supersedes.
VERIFIER_EXCEPTION_RE = re.compile(r"Reward|Verifier")
REJUDGE_SUMMARY_KEYS = ("verification", "proof", "change_quality", "rubric", "reward")


class DockerError(RuntimeError):
    pass


@dataclass(frozen=True)
class Trial:
    job: Path
    dir: Path
    task: str
    steps: tuple[str, ...]
    result: dict
    suffix: str = "rescored"
    environment_checked: str | None = None

    @property
    def name(self) -> str:
        return self.dir.name

    @property
    def final_rel(self) -> Path:
        return Path("steps", self.steps[-1]) if self.steps else Path()

    @property
    def bundle_path(self) -> Path:
        return self.dir / self.final_rel / "verifier" / "judge-bundle.md"

    @property
    def old_rewards(self) -> dict:
        return (self.result.get("verifier_result") or {}).get("rewards") or {}

    @property
    def out_dir(self) -> Path:
        return self.job.with_name(f"{self.job.name}-{self.suffix}")


# ------------------------------------------------------------------- bundle


def patch_text(diff: str) -> str:
    """The diff as git printed it: build_bundle strips the final newline and any blank context lines before it."""
    if not diff:
        return ""
    lines = diff.split("\n")
    return "\n".join(lines + [" "] * stripped_context(lines)) + "\n"


def stripped_context(lines: list[str]) -> int:
    """Blank context lines the last hunk lacks against its header counts."""
    start = last_hunk_start(lines)
    if start is None:
        return 0
    match = HUNK_RE.match(lines[start])
    old_count, new_count = int(match.group(1) or 1), int(match.group(2) or 1)
    body = lines[start + 1 :]
    missing = old_count - sum(1 for line in body if line[:1] in (" ", "-"))
    new_missing = new_count - sum(1 for line in body if line[:1] in (" ", "+"))
    return missing if missing > 0 and missing == new_missing else 0


def last_hunk_start(lines: list[str]) -> int | None:
    """Index of the last hunk header, or None when the last file in the diff has no hunk."""
    for index in range(len(lines) - 1, -1, -1):
        if lines[index].startswith("diff --git "):
            return None
        if HUNK_RE.match(lines[index]):
            return index
    return None


def git(workspace: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(workspace), *args],
        input=stdin,
        capture_output=True,
        text=True,
        env={**os.environ, **GIT_ENV},
        check=False,
    )


def reconstruct(workspace: Path, bundle: Bundle) -> None:
    """Apply the bundle to a checkout of the scaffold commit, as the verifier found it."""
    patch = patch_text(bundle.diff)
    if patch:
        git(workspace, "update-index", "-q", "--refresh")
        # --index: a file the agent added to git shows in the diff, not as untracked.
        applied = git(workspace, "apply", "--index", "--whitespace=nowarn", "-", stdin=patch)
        if applied.returncode:
            raise RebuildError(f"diff does not apply: {applied.stderr.strip()[-300:]}")
    for rel, content in bundle.new_files:
        write_new_file(workspace, rel, content)


def write_new_file(workspace: Path, rel: str, content: str) -> None:
    path = (workspace / rel).resolve()
    if workspace.resolve() not in path.parents:
        raise RebuildError(f"new file outside the workspace: {rel}")
    if path.exists():
        raise RebuildError(f"new file already exists after the diff: {rel}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def original_flags(trial: Trial, rejudge: bool = False) -> list[str]:
    """Why the original run cannot be rescored: no bundle, no judge score to keep, no rubric, or a changed scaffold."""
    if not trial.bundle_path.is_file():
        return ["no judge-bundle.md: the original verifier did not run"]
    if rejudge:
        if not rubric_path(trial.task).is_file():
            return [f"tasks/{trial.task} has no rubric (tests/rubric/items.json): there is nothing to rejudge"]
        return environment_flags(trial)
    if "reward" not in trial.old_rewards:
        error = (trial.result.get("exception_info") or {}).get("exception_type") or "no exception recorded"
        return [f"the original verifier recorded no reward ({error}): there is no judge score to keep"]
    return environment_flags(trial)


def environment_flags(trial: Trial) -> list[str]:
    """The scaffold is built from the current environment/, so one changed since the trial ran may differ.
    None when --environment-checked waives the check (environment_waived): environment_notes records it."""
    return [] if environment_waived(trial) else environment_changes(trial)


def environment_notes(trial: Trial) -> list[str]:
    """The --environment-checked reason, for a trial whose environment/ changed since it ran."""
    if environment_waived(trial) and environment_changes(trial):
        return [f"{lift.ENVIRONMENT_CHECKED_NOTE}{trial.environment_checked}"]
    return []


def environment_waived(trial: Trial) -> bool:
    """--environment-checked covers only a job with no recorded digest, where the time check can only say that
    environment/ changed. A recorded digest that differs proves the scaffold changed, so it always flags."""
    return bool(trial.environment_checked) and recorded_digest(trial) is None


def environment_changes(trial: Trial) -> list[str]:
    """Why the current environment/ may not be the one the trial saw: its digest differs from the one run.py
    recorded for the job, or, with no recorded digest, it changed after the trial started."""
    recorded = recorded_digest(trial)
    if recorded is not None:
        if recorded == baseline.task_hash(TASKS_DIR / trial.task / "environment"):
            return []
        return [
            f"tasks/{trial.task}/environment differs from the one the run recorded: the scaffold is not the one the agent saw"
        ]
    started = trial.result.get("started_at")
    if not started:
        return ["result.json has no started_at: cannot tell whether the task environment changed since the run"]
    if environment_changed_at(trial.task) > datetime.fromisoformat(started).timestamp():
        return [
            (
                f"tasks/{trial.task}/environment changed after the trial started: "
                "the scaffold may not be the one the agent saw"
            )
        ]
    return []


def recorded_digest(trial: Trial) -> str | None:
    """The environment/ digest run.py wrote for this trial's task when the job started; None for older jobs."""
    path = trial.job / baseline.ENVIRONMENT_DIGESTS
    return json.loads(path.read_text()).get(trial.task) if path.is_file() else None


def environment_changed_at(task: str) -> float:
    """When tasks/<task>/environment last changed, as a Unix time.

    The last commit on this checkout's first-parent history that touched it,
    so a fresh checkout or worktree does not look newer than every trial, and
    a change merged after a trial counts from the merge, not from the branch
    commit. When the directory has uncommitted changes, or git cannot say, the
    newest file time there. It cannot see a trial run from another branch, or
    on uncommitted edits since discarded.
    """
    environment = TASKS_DIR / task / "environment"
    status = git(EVAL_DIR, "status", "--porcelain", "--", str(environment))
    log = git(EVAL_DIR, "log", "-1", "--first-parent", "--format=%ct", "--", str(environment))
    if status.returncode or log.returncode or status.stdout.strip() or not log.stdout.strip():
        return max(p.lstat().st_mtime for p in [environment, *environment.rglob("*")])
    return float(log.stdout)


def rubric_path(task: str) -> Path:
    return TASKS_DIR / task / "tests" / "rubric" / "items.json"


def rubric_calls(task: str) -> int:
    """Judge calls one rejudge of this task makes: one per rubric dimension, retries aside."""
    path = rubric_path(task)
    if not path.is_file():
        return 0
    return len({item["dimension"] for item in json.loads(path.read_text())["items"]})


def rebuild(trial: Trial, scaffold: Path, workspace: Path, rejudge: bool = False) -> list[str]:
    """Rebuild the trial's final workspace from a copy of the scaffold; the flags say why it could not.

    A rejudge also checks the rebuilt changes against the bundle before any
    judge is billed; a plain rescore checks the whole bundle after the verifier.
    """
    flags = original_flags(trial, rejudge)
    if flags:
        return flags
    shutil.copytree(scaffold, workspace, symlinks=True)
    try:
        reconstruct(workspace, parse_bundle(trial.bundle_path.read_bytes().decode("utf-8")))
    except (RebuildError, UnicodeDecodeError) as error:
        return [str(error)]
    return changes_flags(trial, workspace) if rejudge else []


def changes_flags(trial: Trial, workspace: Path) -> list[str]:
    """The rebuilt workspace's changes, as the verifier will write them, open the original bundle."""
    expected = f"{cl.changes_text(workspace)}\n## Final agent message\n"
    if not trial.bundle_path.read_text(encoding="utf-8").startswith(expected):
        return ["the rebuilt changes differ from the original judge-bundle.md: the workspace is not the one judged"]
    return []


def dependency_notes(workspace: Path) -> list[str]:
    """The bundle never carries node_modules; the container reinstalls from a lockfile, so only a lockless rebuild lacks them."""
    manifest = workspace / "package.json"
    if (workspace / "package-lock.json").is_file():
        return []
    try:
        declared = json.loads(manifest.read_text()) if manifest.is_file() else {}
    except ValueError:
        return []
    if not isinstance(declared, dict) or not (declared.get("dependencies") or declared.get("devDependencies")):
        return []
    return [
        "package.json declares dependencies without a package-lock.json, so the rebuild has no node_modules: checks that run them may drop"
    ]


# ------------------------------------------------------------------- rewards


def weighted_reward(dimensions: dict[str, float], weights: dict[str, float]) -> float:
    """RewardKit's weighted mean over the dimensions present, rounded as it rounds; an unlisted dimension weighs 1."""
    total = sum(weights.get(d, 1.0) for d in dimensions)
    if not total:
        return 0.0
    return round(sum(float(v) * weights.get(d, 1.0) for d, v in dimensions.items()) / total, 4)


def merge_rewards(old: dict, new: dict, weights: dict[str, float]) -> dict:
    """The new deterministic dimensions, the original model scores, and the reward recomputed from both.

    A code trial judged before the rubric replaced the generic judge keeps its
    judge score at the weight the task now gives the rubric, so the model share
    of its reward stays what it was.
    """
    model = cl.MODEL_DIMENSIONS
    dimensions = {d: v for d, v in new.items() if d != "reward" and d not in model}
    dimensions.update({d: old[d] for d in model if d in old})
    weights = {"judge": weights.get("rubric", 1.0), **weights}
    return {**dimensions, "reward": weighted_reward(dimensions, weights)}


def merge_details(old_path: Path, new_path: Path) -> dict:
    new = json.loads(new_path.read_text())
    old = json.loads(old_path.read_text()) if old_path.is_file() else {}
    return {**new, **{d: old[d] for d in cl.MODEL_DIMENSIONS if d in old}}


def merge_final(trial: Trial, verifier_dir: Path) -> dict:
    """Merge the original model scores into the new reward.json and reward-details.json; returns the rewards."""
    rewards = merge_rewards(
        trial.old_rewards, json.loads((verifier_dir / "reward.json").read_text()), lift.task_weights(trial.task)
    )
    details = merge_details(trial.bundle_path.parent / "reward-details.json", verifier_dir / "reward-details.json")
    replace_file(verifier_dir / "reward.json", json.dumps(rewards, indent=2))
    replace_file(verifier_dir / "reward-details.json", json.dumps(details, indent=2))
    keep_judge_answers(trial.bundle_path.parent, verifier_dir)
    return rewards


def keep_judge_answers(original: Path, verifier_dir: Path) -> None:
    """Copy the rubric judges' answers and transcripts, which back the kept rubric score, into the new verifier dir."""
    if (original / "judge-items.json").is_file():
        shutil.copy2(original / "judge-items.json", verifier_dir / "judge-items.json")
    if (original / "judge").is_dir():
        shutil.copytree(original / "judge", verifier_dir / "judge", dirs_exist_ok=True)


def replace_file(path: Path, text: str) -> None:
    """Rootful Docker on Linux leaves the verifier files root-owned: the host user can replace them, not write them."""
    staged = path.with_name(f".{path.name}.rescore")
    staged.write_text(text)
    os.replace(staged, path)


# ------------------------------------------------------------------- docker


def docker(*args: str) -> str:
    proc = subprocess.run(["docker", *args], capture_output=True, text=True, check=False)
    if proc.returncode:
        raise DockerError(f"docker {args[0]} failed: {proc.stderr.strip()[-1000:]}")
    return proc.stdout


def image_tag(task: str) -> str:
    return f"consult-rescore/{task}"


def build_scaffold(task: str, dest: Path) -> Path:
    """Build the task image and copy out its /app; environment_flags checks it predates each trial."""
    print(f"building {image_tag(task)}", flush=True)
    docker("build", "-q", "-t", image_tag(task), str(TASKS_DIR / task / "environment"))
    container = docker("create", image_tag(task)).strip()
    try:
        docker("cp", f"{container}:/app", str(dest))
    finally:
        docker("rm", container)
    return dest


def build_scaffolds(tasks: list[str], root: Path) -> dict[str, Path]:
    try:
        return {task: build_scaffold(task, root / task) for task in tasks}
    except DockerError as error:
        raise SystemExit(str(error)) from error


def test_dirs(trial: Trial) -> list[Path]:
    """Harbor uploads the task's tests/, then the final step's own tests/ over it.

    A trial recorded before its task gained a step can end on what is now a
    middle step, whose own tests are an unscored placeholder; it gets the
    shared tests alone.
    """
    task_dir = TASKS_DIR / trial.task
    middle = step_names(task_dir)[1:-1]
    final = [task_dir / "steps" / trial.steps[-1] / "tests"] if trial.steps and trial.steps[-1] not in middle else []
    dirs = [task_dir / "tests", *final]
    return [d for d in dirs if d.is_dir()]


NPM_RESTORE = "if [ -f package-lock.json ]; then npm ci --no-audit --no-fund --loglevel=error; fi"


def load_container(name: str, trial: Trial, workspace: Path) -> None:
    docker("exec", name, "sh", "-c", "rm -rf /app && mkdir /app")
    docker("cp", f"{workspace}/.", f"{name}:/app")
    # docker cp keeps the host uid, and git refuses a repository another user owns.
    docker("exec", name, "chown", "-R", "root:root", "/app")
    for tests in test_dirs(trial):
        docker("cp", f"{tests}/.", f"{name}:/tests")
    docker("exec", name, "chmod", "+x", "/tests/test.sh")
    # The bundle never carries node_modules, so reinstall the agent's dependencies from its lockfile.
    docker("exec", "-w", "/app", name, "sh", "-c", NPM_RESTORE)


def verifier_env(rejudge: bool) -> list[str]:
    """docker exec -e flags. A rejudge passes the token by name, so its value never appears in argv."""
    if rejudge:
        return ["-e", "CLAUDE_CODE_OAUTH_TOKEN"]
    return list(chain.from_iterable(["-e", f"{k}={v}"] for k, v in VERIFIER_ENV.items()))


def run_container(trial: Trial, workspace: Path, final_dest: Path, rejudge: bool = False) -> list[str]:
    """Run the verifier on the rebuilt workspace; outputs land in final_dest/verifier. Returns failure flags."""
    name = f"consult-rescore-{os.getpid()}-{trial.name}"
    logs = final_dest.resolve()
    mounts = ["-v", f"{logs / 'agent'}:/logs/agent", "-v", f"{logs / 'verifier'}:/logs/verifier"]
    env = verifier_env(rejudge)
    timeout = REJUDGE_TIMEOUT_SEC if rejudge else VERIFIER_TIMEOUT_SEC
    try:
        docker("run", "-d", "--name", name, *mounts, image_tag(trial.task), "sleep", "infinity")
        load_container(name, trial, workspace)
        subprocess.run(
            ["docker", "exec", "-w", "/app", *env, name, "bash", "-c", VERIFIER_COMMAND],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except DockerError as error:
        return [str(error)]
    except subprocess.TimeoutExpired:
        return [f"verifier timed out after {timeout}s"]
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, check=False)
    return []


def verifier_flags(trial: Trial, verifier_dir: Path, rejudge: bool = False) -> list[str]:
    """The verifier scored, the bundle it rebuilt matches the one the judge read, and a rejudge left answers."""
    if not (verifier_dir / "reward.json").is_file():
        return ["verifier wrote no reward.json; see test-stdout.txt"]
    if rejudge and not (verifier_dir / "judge-items.json").is_file():
        return ["the rubric judges wrote no judge-items.json; see test-stdout.txt"]
    rebuilt = verifier_dir / "judge-bundle.md"
    if not rebuilt.is_file() or rebuilt.read_bytes() != trial.bundle_path.read_bytes():
        return ["rebuilt judge-bundle.md differs from the original: the workspace is not the one judged"]
    return []


# ------------------------------------------------------------------- trials


def load_trial(trial_dir: Path, suffix: str = "rescored", environment_checked: str | None = None) -> Trial:
    result = json.loads((trial_dir / "result.json").read_text())
    task = (result.get("task_name") or trial_dir.name.split("__")[0]).split("/")[-1]
    steps = tuple(s["step_name"] for s in result.get("step_results") or [])
    return Trial(trial_dir.parent, trial_dir, task, steps, result, suffix, environment_checked)


def load_job(
    job_dir: Path, tasks: set[str], suffix: str = "rescored", environment_checked: str | None = None
) -> list[Trial]:
    trials = [load_trial(p.parent, suffix, environment_checked) for p in sorted(job_dir.glob("*/result.json"))]
    return [t for t in trials if not tasks or t.task in tasks]


def copy_trial(trial: Trial, dest: Path) -> Path:
    """Copy the trial to dest with an empty final verifier dir; returns the final step's dir under dest."""
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(trial.dir, dest, symlinks=True)
    final_dest = dest / trial.final_rel
    shutil.rmtree(final_dest / "verifier", ignore_errors=True)
    (final_dest / "verifier").mkdir(parents=True)
    (final_dest / "agent").mkdir(exist_ok=True)
    return final_dest


def verify(trial: Trial, scaffold: Path, final_dest: Path, rejudge: bool = False) -> tuple[list[str], list[str]]:
    """(flags that stop the trial being scored, notes on checks the rebuild may not reproduce)."""
    with tempfile.TemporaryDirectory(prefix="consult-rescore-") as tmp:
        workspace = Path(tmp) / "app"
        flags = rebuild(trial, scaffold, workspace, rejudge)
        if flags:
            return flags, []
        notes = dependency_notes(workspace)
        flags = run_container(trial, workspace, final_dest, rejudge)
    return flags or verifier_flags(trial, final_dest / "verifier", rejudge), notes


def rescored_result(result: dict, record: dict) -> dict:
    """result.json with the merged rewards, or a RescoreError when the trial was not scored."""
    verifier = {"rewards": record["new"]} if record["new"] is not None else None
    out = {**result, "verifier_result": verifier, "rescore": record}
    if verifier is None:
        out["exception_info"] = {"exception_type": "RescoreError", "exception_message": "; ".join(record["flags"])}
    elif VERIFIER_EXCEPTION_RE.search((result.get("exception_info") or {}).get("exception_type") or ""):
        # A rejudge scored a trial whose original verifier failed; that failure no longer stands.
        out["exception_info"] = None
    if result.get("step_results"):
        steps = result["step_results"]
        out["step_results"] = [*steps[:-1], {**steps[-1], "verifier_result": verifier}]
    return out


RUBRIC_DROPPED = "the rubric judges failed: the reward excludes the rubric (judge-items.json has the details)"


def rescore_trial(trial: Trial, scaffold: Path, rejudge: bool = False) -> dict:
    dest = trial.out_dir / trial.name
    final_dest = copy_trial(trial, dest)
    flags, notes = verify(trial, scaffold, final_dest, rejudge)
    notes = [*environment_notes(trial), *notes]
    if flags:
        new = None
    elif rejudge:
        # The verifier's own rewards: the rubric score is the new judges', and no original model score is kept.
        new = json.loads((final_dest / "verifier" / "reward.json").read_text())
        notes = notes if "rubric" in new else [*notes, RUBRIC_DROPPED]
    else:
        new = merge_final(trial, final_dest / "verifier")
    record = {"old": trial.old_rewards, "new": new, "flags": flags, "notes": notes}
    (dest / "result.json").write_text(json.dumps(rescored_result(trial.result, record), indent=4))
    print(f"{trial.job.name}/{trial.name}: {row_text(record)}", flush=True)
    return record


def dry_run_trial(trial: Trial, scaffold: Path, rejudge: bool = False) -> list[str]:
    with tempfile.TemporaryDirectory(prefix="consult-rescore-") as tmp:
        workspace = Path(tmp) / "app"
        flags = rebuild(trial, scaffold, workspace, rejudge)
        notes = [] if flags else [*environment_notes(trial), *dependency_notes(workspace)]
    print(f"{trial.job.name}/{trial.name}: {'; '.join(flags + notes) or 'rebuilds cleanly'}", flush=True)
    return flags


# ------------------------------------------------------------------- summary


def value_pair(record: dict, key: str) -> str:
    old, new = record["old"].get(key), (record["new"] or {}).get(key)
    return " -> ".join("-" if v is None else f"{float(v):.3f}" for v in (old, new))


def row_text(record: dict) -> str:
    return "; ".join(record["flags"]) or "; ".join([f"reward {value_pair(record, 'reward')}", *record["notes"]])


def summary_rows(out_dir: Path) -> list[dict]:
    """Every rescored trial under out_dir, including ones an earlier --tasks run wrote."""
    rows = []
    for path in sorted(out_dir.glob("*/result.json")):
        result = json.loads(path.read_text())
        rows.append({"trial": path.parent.name, "task": result.get("task_name"), **result["rescore"]})
    return rows


def summary_line(row: dict, keys: tuple[str, ...] = SUMMARY_KEYS) -> str:
    values = " | ".join(value_pair(row, k) for k in keys)
    return f"| {row['trial']} | {values} | {'; '.join(row['flags'])} | {'; '.join(row.get('notes') or [])} |"


def render_summary(summary: dict) -> str:
    rows = summary["trials"]
    rejudge = summary.get("rejudge", False)
    keys = REJUDGE_SUMMARY_KEYS if rejudge else SUMMARY_KEYS
    about = (
        "Deterministic dimensions rerun with the current task tests; the rubric judges ran again."
        if rejudge
        else "Deterministic dimensions rerun with the current task tests; judge scores are the originals."
    )
    lines = [
        f"# {'Rejudge' if rejudge else 'Rescore'}: {Path(summary['job']).name}",
        "",
        about,
        "",
        f"| trial | {' | '.join(keys)} | flags | notes |",
        f"| --- |{' ---: |' * len(keys)} --- | --- |",
        *(summary_line(row, keys) for row in rows),
    ]
    scored = [r for r in rows if r["new"] is not None]
    changed = [r for r in scored if abs(float(r["new"]["reward"]) - float(r["old"].get("reward") or 0.0)) > 0.001]
    lines += ["", f"Scored {len(scored)} of {len(rows)} trials; {len(changed)} changed reward by more than 0.001."]
    return "\n".join(lines) + "\n"


def write_summary(out_dir: Path, job: Path, rejudge: bool = False) -> str:
    summary = {"job": str(job), "rescored": str(out_dir), "rejudge": rejudge, "trials": summary_rows(out_dir)}
    markdown = render_summary(summary)
    (out_dir / "rescore.json").write_text(json.dumps(summary, indent=2))
    (out_dir / "rescore.md").write_text(markdown)
    return markdown


# ------------------------------------------------------------------- main


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("jobs", nargs="+", type=Path, help="Harbor job dirs")
    parser.add_argument("--tasks", default="", help="comma-separated task names (default: all)")
    parser.add_argument("--concurrency", type=int, default=None, help="trials at once (default 4; 1 with --rejudge)")
    parser.add_argument(
        "--dry-run", action="store_true", help="rebuild the workspaces and print flags; run no verifier"
    )
    parser.add_argument("--rejudge", action="store_true", help="run the rubric judges again (bills the subscription)")
    parser.add_argument("--yes", action="store_true", help="with --rejudge: make the judge calls")
    parser.add_argument("--suffix", default=None, help="output dir suffix (default rescored, or rejudged)")
    parser.add_argument(
        "--environment-checked",
        metavar="REASON",
        help="in jobs with no recorded digest, score trials whose environment/ changed since they ran, noting "
        "REASON: how you checked it matches",
    )
    args = parser.parse_args(argv)
    if args.rejudge and args.concurrency not in (None, 1):
        parser.error("--rejudge runs one trial at a time: the runner already makes two judge calls at once")
    if args.yes and not args.rejudge:
        parser.error("--yes only applies to --rejudge")
    args.concurrency = args.concurrency or (1 if args.rejudge else 4)
    args.suffix = args.suffix or ("rejudged" if args.rejudge else "rescored")
    return args


def select_trials(args: argparse.Namespace) -> list[Trial]:
    tasks = {t.strip() for t in args.tasks.split(",") if t.strip()}
    unknown = sorted(t for t in tasks if not (TASKS_DIR / t / "tests").is_dir())
    if unknown:
        raise SystemExit(f"--tasks names no task under {TASKS_DIR}: {', '.join(unknown)}")
    trials = list(
        chain.from_iterable(
            load_job(job, tasks, args.suffix, args.environment_checked) for job in dict.fromkeys(args.jobs)
        )
    )
    if args.rejudge:
        # A task without a rubric would reach lift.py as an unscored trial and count as 0 in both arms.
        skipped = sorted({t.task for t in trials if not rubric_path(t.task).is_file()})
        if skipped:
            print(f"skipped tasks without a rubric: {', '.join(skipped)}", flush=True)
        trials = [t for t in trials if rubric_path(t.task).is_file()]
    if not trials:
        raise SystemExit("no trials to rescore")
    return trials


def rescore(trials: list[Trial], scaffolds: dict[str, Path], concurrency: int, rejudge: bool = False) -> int:
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        records = list(pool.map(lambda t: rescore_trial(t, scaffolds[t.task], rejudge), trials))
    for out_dir, job in {t.out_dir: t.job for t in trials}.items():
        print(f"\n{write_summary(out_dir, job, rejudge)}{out_dir}", flush=True)
    return 1 if any(r["flags"] for r in records) else 0


def judge_plan(trials: list[Trial]) -> tuple[int, str]:
    """(planned judge calls, the line that states them) for a rejudge of these trials."""
    calls = sum(rubric_calls(t.task) for t in trials)
    return calls, f"{len(trials)} trials, {calls} judge calls (up to {2 * calls} with retries)"


def main(argv: list[str]) -> int:
    args = parse_args(argv[1:])
    # consult_lib's host-side git calls (the rejudge's changes check) must ignore the user's git config too.
    os.environ.update(GIT_ENV)
    trials = select_trials(args)
    if args.rejudge:
        _, line = judge_plan(trials)
        print(line, flush=True)
        if not (args.dry_run or args.yes):
            print("Nothing run. Pass --dry-run to check the rebuilds, or --yes to run the judges.")
            return 0
        if args.yes and not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
            print("CLAUDE_CODE_OAUTH_TOKEN is not set; the judges bill the subscription through it.", file=sys.stderr)
            return 2
    with tempfile.TemporaryDirectory(prefix="consult-rescore-") as tmp:
        scaffolds = build_scaffolds(sorted({t.task for t in trials}), Path(tmp))
        if args.dry_run:
            flagged = [t for t in trials if dry_run_trial(t, scaffolds[t.task], args.rejudge)]
            return 1 if flagged else 0
        return rescore(trials, scaffolds, args.concurrency, args.rejudge)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
