#!/usr/bin/env python3
"""Compare a bare Harbor job with a Consult job and report per-task lift.

  uv run scripts/lift.py runs/<bare-job> runs/<consult-job> [--baseline-consult runs/<earlier-consult-job>]
                        [--stub runs/<stub-job>]

Lift = mean Consult reward - mean bare reward per task, over the tasks the
Consult job ran. Trials without a reward (agent or verifier failure) count as
0 and are listed separately. So are trials that rescore.py scored with
--environment-checked, with the reason given. Writes
runs/lift/<consult-job-name>.json and .md next to the table it prints.

Consult aims to raise the floor, so each arm also reports its floor rate: the
share of trials that failed verification or scored below FLOOR_REWARD. Suite
lift and floor-rate change carry a 90% bootstrap interval over trials
resampled within each task. An interval that contains 0 is reported as not
distinguishable from noise. --baseline-consult adds the same comparison
between an earlier Consult job and this one, which catches a skill edit that
made things worse.

--stub adds two comparisons from a stub-arm job, which has Consult's skill
names and descriptions with neutral bodies and the same hook. Consult vs stub
isolates skill content. Stub vs bare isolates the listing and hook. Each shows
per-task rows and the suite reward and floor-rate change with intervals, and
lists the failed trials of both jobs it compares. The skill-content section
ends with a verdict on whether Consult beats the stub with an interval that
excludes 0. A failed trial in either job withholds the verdict, since a gap
from timeouts or auth failures is not a skill-content effect.

The fast tier runs without the judge. When one job has judge scores and the
other does not, both are rescored from their shared deterministic dimensions
with the weights in each task's tests/reward.toml, renormalized as RewardKit's
weighted mean does.

A cost table follows the lift table: each arm's suite mean for output tokens,
cost, API calls, context per call, cache-read tokens, tokens added at resumes
and their cost, agent seconds, turns, lines changed, and questions asked, with
the change and its 90% bootstrap interval. Tokens, cost, and agent time come
from Harbor's agent records in result.json (see token_records for multi-step
trials); API calls, context, resume tokens, turns, and questions from the final
step's trajectory; lines changed from its judge-bundle.md. Words per stop is
the mean length of the message the agent ends each turn on. A trial that did
not record a metric is left out of that metric's mean. A per-task table then
gives Consult's cost and agent time as multiples of bare's, against the gate
(TIME_GATE on every task; COST_GATE, or MULTI_STAGE_COST_GATE for a task whose
steps open more than one brief, counted from the trials' own step names), with
the cost ratio less the tokens added at resumes and the cost per 100 changed
lines. Every Consult task gets a row, and an overall verdict follows; a task
that cannot be checked, such as one bare lacks, says why and makes the verdict
unknown, not a pass. For each multi-step task, a per-stage table gives each
arm's API calls, cost, and output tokens per stage, over the trials that share
the most common stage list; stages.py says how the session is split.

An activity table follows: per kind of tool call (test runs, edit-and-test and
break-and-restore scripts, static checks, reads, writes, skill loads and
references, messages), each arm's calls, seconds, and output tokens per trial,
and that kind's share of Consult's extra seconds and tokens. A kind's seconds
include the model's time to write the step after each of its calls, so
messages get none of their own. activity.py says how calls are classified and
how steps and gaps are charged.

Two scorecards follow:
  rules   per-rule pass rate per arm, from each trial's reward-details.json
          (`rules` criteria, plus the step-1 `signoff` criteria of a multi-step
          task, which count only when the build step's verification passed)
  skills  per task, the Consult arm's intended skills it read (fired), missed,
          and expect_silent skills it read anyway, from the agent trajectory;
          plus each arm's step-1 sign-off mode (stopped / provisional / built)
"""

from __future__ import annotations

import argparse
import json
import random
import re
import statistics
import sys
import tomllib
from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import datetime
from itertools import chain
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent.parent
TASKS_DIR = EVAL_DIR / "tasks"
sys.path.insert(0, str(EVAL_DIR / "verifier" / "shared"))
import activity
import consult_lib as cl
import stages
from bundle import RebuildError, parse_bundle

MODES = ("stopped", "provisional", "built")
READOUTS = ("skill_triggering", "non_interruption")
DIMENSIONS = ("verification", "proof", "change_quality", "no_file_writes", *cl.MODEL_DIMENSIONS)
FLOOR_REWARD = 0.5
BOOTSTRAP_ROUNDS = 2000
WEIGHTS_RE = re.compile(r"^weights\s*=\s*\{(.*)\}", re.MULTILINE)
WEIGHT_RE = re.compile(r"(\w+)\s*=\s*([0-9.]+)")
COST_METRICS = (
    "output_tokens",
    "cost_usd",
    "api_calls",
    "context_per_call",
    "cache_read_tokens",
    "resume_tokens",
    "resume_cost_usd",
    "agent_seconds",
    "turns",
    "lines_changed",
    "questions",
    "words_per_stop",
)
SESSION_METRICS = ("api_calls", "context_per_call", "cache_read_tokens")
COST_LABELS = {
    "output_tokens": ("output tokens", ",.0f"),
    "cost_usd": ("cost (USD)", ",.2f"),
    "api_calls": ("API calls", ",.0f"),
    "context_per_call": ("context per call (tokens)", ",.0f"),
    "cache_read_tokens": ("cache-read tokens", ",.0f"),
    "resume_tokens": ("tokens added at resumes", ",.0f"),
    "resume_cost_usd": ("cost of tokens added at resumes (USD)", ",.2f"),
    "agent_seconds": ("agent seconds", ",.0f"),
    "turns": ("turns", ",.1f"),
    "lines_changed": ("lines changed", ",.0f"),
    "questions": ("questions", ",.2f"),
    "words_per_stop": ("words per stop", ",.0f"),
}
COST_NOTE = (
    "Each metric averages over the tasks where both arms recorded it. Cost is the agent's API-equivalent "
    "estimate; these runs bill a subscription. Each API call reads the session's cached context again, so cost "
    "follows API calls times context per call. Tokens added at resumes are what each resumed turn adds beyond "
    "the stop message and the prompt, priced as one cache write and a read by every later call. Questions count "
    "agent messages that end in a question after the last user turn, the gate-fatigue number."
)
# The most Consult may spend per task, as a multiple of bare: agent time on every task, and cost for a single
# change or for a multi-stage build (a task whose steps open more than one brief, see task_briefs).
TIME_GATE = 1.5
COST_GATE = 1.5
GATE_METRICS = {"cost_usd": "cost", "agent_seconds": "agent time"}
MULTI_STAGE_COST_GATE = 2.0
COST_ARMS = ("bare", "consult")
# A task's brief count when cost_gate is not given one: a single change.
ONE_BRIEF = {"briefs": 1, "source": "default"}
# rescore.py's note on a trial it scored, with --environment-checked, although its environment/ changed since the run.
ENVIRONMENT_CHECKED_NOTE = "environment/ changed since the run; checked: "
JUDGE_EXCLUDED_NOTE = (
    "Rewards exclude the model judges for some tasks: their trials did not all carry the same model scores"
    " (a job without the judge, an older judge, or a failed judge call), so those tasks are scored on"
    " deterministic dimensions in both jobs."
)


def load_trials(job_dir: Path) -> dict[str, list[dict]]:
    """task name -> list of reward dicts (one per attempt)."""
    by_task: dict[str, list[dict]] = defaultdict(list)
    for result_path in sorted(job_dir.glob("*/result.json")):
        result = json.loads(result_path.read_text())
        task = result.get("task_name") or result_path.parent.name.split("__")[0]
        verifier = result.get("verifier_result") or {}
        rewards = verifier.get("rewards") or {}
        entry = {"reward": rewards.get("reward"), "rewards": rewards, "trial": result_path.parent.name}
        if result.get("exception_info"):
            entry["error"] = result["exception_info"].get("exception_type") or "error"
        entry["environment_checked"] = environment_checked(result)
        entry.update(trial_evidence(result_path.parent, result, rewards))
        by_task[task].append(entry)
    return by_task


def environment_checked(result: dict) -> str | None:
    """The reason rescore.py --environment-checked noted for scoring a trial whose environment/ changed since the
    run, or None for a trial scored on the scaffold it ran against."""
    notes = (result.get("rescore") or {}).get("notes") or []
    reasons = (
        note.removeprefix(ENVIRONMENT_CHECKED_NOTE) for note in notes if note.startswith(ENVIRONMENT_CHECKED_NOTE)
    )
    return next(reasons, None)


def checked_by_hand(*arms: dict[str, list[dict]]) -> list[dict]:
    """Each trial scored although its environment/ changed since the run, with the reason given for it."""
    return [
        {"trial": e["trial"], "reason": e["environment_checked"]}
        for arm in arms
        for entries in arm.values()
        for e in entries
        if e.get("environment_checked")
    ]


def trial_evidence(trial_dir: Path, result: dict, rewards: dict) -> dict:
    """Rule scores, sign-off mode, skills read, and cost for one trial, single- or multi-step."""
    steps = [s["step_name"] for s in result.get("step_results") or []]
    final_dir = trial_dir / "steps" / steps[-1] if steps else trial_dir
    rules = criteria(final_dir / "verifier" / "reward-details.json", "rules")
    rules.pop("no_rules", None)
    for rule in not_applicable(final_dir / "verifier" / "rules-na.json"):
        rules.pop(rule, None)
    signoff = criteria(trial_dir / "steps" / steps[0] / "verifier" / "reward-details.json", "signoff") if steps else {}
    built_ok = float(rewards.get("verification") or 0.0) == 1.0
    mode = next((m for m in MODES if signoff.get(f"mode_{m}") == 1.0), None)
    rules.update({k: (v if built_ok else 0.0) for k, v in signoff.items() if not k.startswith("mode_")})
    trajectory = cl.load_trajectory(final_dir / "agent" / "trajectory.json")
    cost = trial_cost(result, trajectory, final_dir / "verifier" / "judge-bundle.md")
    return {
        "rules": rules,
        "judge_rules": judge_rule_rates(final_dir / "verifier" / "judge-items.json"),
        "signoff_mode": mode,
        "skills_read": cl.read_skill_names(trajectory),
        "cost": cost,
        "stages": stages.stage_costs(result, trajectory),
        "briefs": stages.brief_count(result),
        "activity": activity.trial_activity(trajectory) if trajectory.steps else None,
    }


def judge_rule_rates(path: Path) -> dict[str, float]:
    """rule id -> share of the judge's yes/no answers on items citing it that were yes (met); unknowns left out."""
    if not path.is_file():
        return {}
    answers: dict[str, list[float]] = defaultdict(list)
    for item in json.loads(path.read_text()).get("items") or []:
        if item.get("answer") in ("yes", "no"):
            for rule in item.get("rules") or []:
                answers[rule].append(1.0 if item["answer"] == "yes" else 0.0)
    return {rule: statistics.fmean(values) for rule, values in answers.items()}


def trial_cost(result: dict, trajectory: cl.Trajectory, bundle_path: Path) -> dict:
    """What one trial spent: Harbor's token, cost, and agent-time records, plus turns, changed lines, and questions.

    Agent seconds sum every step's wall time. Tokens and cost come from token_records(), API calls and context
    from session_metrics(), and the tokens added at resumes from stages.resume_figures(). Turns and questions come
    from the final step's trajectory, the one the verifier scores. A metric the trial did not record is None, so it
    is left out of a mean rather than averaged in as 0.
    """
    steps = result.get("step_results") or []
    phases = [s.get("agent_execution") or {} for s in steps] if steps else [result.get("agent_execution") or {}]
    tokens, cost = token_records(result, steps)
    return {
        "output_tokens": tokens,
        "cost_usd": cost,
        **session_metrics(trajectory),
        **stages.resume_figures(trajectory),
        "agent_seconds": total(phase_seconds(p) for p in phases),
        "turns": len(trajectory.agent_messages) if trajectory.steps else None,
        "lines_changed": lines_changed(bundle_path),
        "questions": cl.question_message_count(trajectory) if trajectory.steps else None,
        "words_per_stop": activity.words_per_stop(trajectory),
    }


def token_records(result: dict, steps: list[dict]) -> tuple[float | None, float | None]:
    """(output tokens, cost) from Harbor's agent records.

    A single-step trial has one record. Without resume_trajectory each step runs
    its own session, so the steps sum. With it, each step continues the last
    session and Harbor builds the step's record from the whole session, so the
    final step's record already holds every earlier step. On the saved houseStyle
    jobs its token counts equal the sum over every call in the final trajectory,
    and its cost equals that trajectory's final_metrics.total_cost_usd. That is
    read from Harbor's Claude Code agent; for Codex it is unverified.
    """
    if not steps:
        record = result.get("agent_result") or {}
        return record.get("n_output_tokens"), record.get("cost_usd")
    if stages.resumed_session(result):
        record = steps[-1].get("agent_result") or {}
        return record.get("n_output_tokens"), record.get("cost_usd")
    records = [s.get("agent_result") or {} for s in steps]
    return total(r.get("n_output_tokens") for r in records), total(r.get("cost_usd") for r in records)


def session_metrics(trajectory: cl.Trajectory) -> dict[str, float | None]:
    """API calls, mean context per call, and cache-read tokens, from the per-call metrics in the trajectory.

    Each agent step with token metrics is one API call; with resume_trajectory the final trajectory holds the whole
    session. None for each when no step recorded prompt tokens.
    """
    calls = [s["metrics"] for s in trajectory.steps if stages.is_api_call(s)]
    if not calls:
        return dict.fromkeys(SESSION_METRICS)
    return {
        "api_calls": len(calls),
        "context_per_call": sum(m["prompt_tokens"] or 0 for m in calls) / len(calls),
        "cache_read_tokens": sum(m.get("cached_tokens") or 0 for m in calls),
    }


def total(values: Iterable[float | None]) -> float | None:
    """Sum of the recorded values; None when none was recorded."""
    recorded = [v for v in values if v is not None]
    return sum(recorded) if recorded else None


def phase_seconds(phase: dict) -> float | None:
    if not phase.get("started_at") or not phase.get("finished_at"):
        return None
    return (datetime.fromisoformat(phase["finished_at"]) - datetime.fromisoformat(phase["started_at"])).total_seconds()


def lines_changed(bundle_path: Path) -> int | None:
    """Added and removed diff lines plus new-file lines; None without a readable bundle.

    build_bundle skips new files over 64 KB, so a trial that writes one undercounts.
    """
    if not bundle_path.is_file():
        return None
    try:
        bundle = parse_bundle(bundle_path.read_text(errors="replace"))
    except RebuildError:
        return None
    return hunk_line_count(bundle.diff) + sum(len(content.splitlines()) for _, content in bundle.new_files)


def hunk_line_count(diff: str) -> int:
    """Added and removed lines inside hunks; file headers sit between `diff --git` and the first `@@`."""
    count, in_hunk = 0, False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            in_hunk = False
        elif line.startswith("@@"):
            in_hunk = True
        elif in_hunk and line[:1] in ("+", "-"):
            count += 1
    return count


def not_applicable(path: Path) -> list[str]:
    """Rule ids a trial gave nothing to score (consult_rules.record_not_applicable); none when the file is absent."""
    return json.loads(path.read_text()) if path.is_file() else []


def criteria(details_path: Path, dimension: str) -> dict[str, float]:
    if not details_path.is_file():
        return {}
    node = json.loads(details_path.read_text()).get(dimension) or {}
    return {c["name"]: float(c["value"]) for c in node.get("criteria") or []}


def task_meta(task: str) -> dict:
    path = TASKS_DIR / task.split("/")[-1] / "tests" / "consult.json"
    return json.loads(path.read_text()) if path.is_file() else {}


def mean_reward(entries: list[dict], key: str) -> float:
    values = [float(e["rewards"].get(key) or 0.0) for e in entries]
    return statistics.fmean(values) if values else 0.0


def below_floor(entry: dict) -> bool:
    """The trial failed its verification checks or its reward is under FLOOR_REWARD."""
    rewards = entry["rewards"]
    failed_checks = "verification" in rewards and float(rewards["verification"] or 0.0) < 1.0
    return failed_checks or float(entry["reward"] or 0.0) < FLOOR_REWARD


def floor_rate(entries: list[dict]) -> float:
    return statistics.fmean(below_floor(e) for e in entries) if entries else 0.0


def percentile(values: list[float], q: float) -> float:
    """Nearest-rank percentile; 0.0 for no values."""
    ordered = sorted(values)
    return ordered[round(q * (len(ordered) - 1))] if ordered else 0.0


def low_tail(entries: list[dict]) -> float:
    return percentile([float(e["reward"] or 0.0) for e in entries], 0.25)


def suite_delta(before: dict[str, list[dict]], after: dict[str, list[dict]], tasks: list[str]) -> tuple[float, float]:
    """(mean reward change, mean floor-rate change) across tasks, each task weighted equally."""
    reward = statistics.fmean(
        mean_reward(after.get(t, []), "reward") - mean_reward(before.get(t, []), "reward") for t in tasks
    )
    floor = statistics.fmean(floor_rate(after.get(t, [])) - floor_rate(before.get(t, [])) for t in tasks)
    return reward, floor


def resample(by_task: dict[str, list[dict]], tasks: list[str], rng: random.Random) -> dict[str, list[dict]]:
    return {t: rng.choices(by_task[t], k=len(by_task[t])) for t in tasks if by_task.get(t)}


def compare(before: dict[str, list[dict]], after: dict[str, list[dict]], seed: int = 0) -> dict:
    """Suite reward and floor-rate change over the tasks both jobs ran, with 90% bootstrap intervals.

    Tasks the before job lacks are left out and listed, not scored as 0. The
    intervals are None when resampling cannot estimate spread (see estimable).
    """
    tasks = sorted(t for t in after if before.get(t) and after[t])
    result = {
        "tasks": tasks,
        "missing": sorted(t for t in after if not before.get(t)),
        "reward": 0.0,
        "floor_rate": 0.0,
        "reward_interval": None,
        "floor_rate_interval": None,
    }
    if not tasks:
        return result
    result["reward"], result["floor_rate"] = suite_delta(before, after, tasks)
    if estimable(before, after, tasks):
        rng = random.Random(seed)
        draws = [
            suite_delta(resample(before, tasks, rng), resample(after, tasks, rng), tasks)
            for _ in range(BOOTSTRAP_ROUNDS)
        ]
        result["reward_interval"] = interval([d[0] for d in draws])
        result["floor_rate_interval"] = interval([d[1] for d in draws])
    return result


def estimable(before: dict[str, list[dict]], after: dict[str, list[dict]], tasks: list[str]) -> bool:
    """Every task has 2+ trials per arm and some task varies; otherwise the interval collapses to the point."""
    arms = [by_task[t] for by_task in (before, after) for t in tasks]
    if any(len(entries) < 2 for entries in arms):
        return False
    return any(len({float(e["reward"] or 0.0) for e in entries}) > 1 for entries in arms)


def interval(values: list[float]) -> tuple[float, float]:
    return percentile(values, 0.05), percentile(values, 0.95)


def task_weights(task: str) -> dict[str, float]:
    """The reward weights in the task's own tests/reward.toml, which sync_tests.py writes per task."""
    text = (TASKS_DIR / task.split("/")[-1] / "tests" / "reward.toml").read_text()
    return {name: float(w) for name, w in WEIGHT_RE.findall(WEIGHTS_RE.search(text).group(1))}


def without_judge(task: str, entries: list[dict]) -> list[dict]:
    """Entries with reward recomputed as the weighted mean of their dimensions no model scored."""
    weights = task_weights(task)
    return [rescored(e, deterministic_reward(e["rewards"], weights)) for e in entries]


def rescored(entry: dict, reward: float | None) -> dict:
    rewards = {k: v for k, v in entry["rewards"].items() if k not in cl.MODEL_DIMENSIONS}
    return {**entry, "reward": reward, "rewards": {**rewards, "reward": reward}}


def deterministic_reward(rewards: dict, weights: dict[str, float]) -> float | None:
    scored = {d: w for d, w in weights.items() if w > 0 and d not in cl.MODEL_DIMENSIONS and d in rewards}
    if not scored:
        return None
    return sum(float(rewards[d] or 0.0) * w for d, w in scored.items()) / sum(scored.values())


def align(before: dict[str, list[dict]], after: dict[str, list[dict]]) -> tuple[dict, dict, bool]:
    """Rescore a task without model scores in both jobs unless all its scored trials carry the same model dimensions.

    That covers a judge-free job against a judged one, an old generic-judge job
    against a rubric job, and a trial whose rubric judges failed. The flag says
    whether any task was rescored.
    """
    mixed = {t for t in set(before) | set(after) if len(model_dimension_sets(before.get(t, []) + after.get(t, []))) > 1}
    return (
        {t: without_judge(t, e) if t in mixed else e for t, e in before.items()},
        {t: without_judge(t, e) if t in mixed else e for t, e in after.items()},
        bool(mixed),
    )


def model_dimension_sets(entries: list[dict]) -> set[frozenset[str]]:
    """The distinct sets of model dimensions among trials that have a reward."""
    return {frozenset(d for d in cl.MODEL_DIMENSIONS if d in e["rewards"]) for e in entries if e["reward"] is not None}


def summarize(bare: dict[str, list[dict]], consult: dict[str, list[dict]]) -> dict:
    tasks = sorted(consult)
    bare, consult, judge_excluded = align({t: bare.get(t, []) for t in tasks}, consult)
    environment_checked = checked_by_hand(bare, consult)
    rows = []
    for task in tasks:
        b, c = bare.get(task, []), consult.get(task, [])
        row = {
            "task": task,
            "bare": mean_reward(b, "reward"),
            "consult": mean_reward(c, "reward"),
            "floor_rate": {"bare": floor_rate(b), "consult": floor_rate(c)},
            "low_tail": {"bare": low_tail(b), "consult": low_tail(c)},
            "dimensions": {
                d: {"bare": mean_reward(b, d), "consult": mean_reward(c, d)}
                for d in DIMENSIONS
                if any(d in e["rewards"] for e in b + c)
            },
            "readouts": {r: {"bare": mean_reward(b, r), "consult": mean_reward(c, r)} for r in READOUTS},
            "cost": {m: {"bare": mean_cost(b, m), "consult": mean_cost(c, m)} for m in COST_METRICS},
            "trials": {"bare": len(b), "consult": len(c)},
            "failed": failed_trials(b + c),
        }
        row["lift"] = row["consult"] - row["bare"]
        rows.append(row)
    suite = compare(bare, consult)
    gate = cost_gate(rows, {task: task_briefs(task, bare.get(task, []) + consult.get(task, [])) for task in tasks})
    return {
        "tasks": rows,
        "suite_lift": suite["reward"],
        "suite": suite,
        "judge_excluded": judge_excluded,
        "environment_checked": environment_checked,
        "cost": {m: compare_cost(bare, consult, m) for m in COST_METRICS},
        "gate": gate,
        "gate_verdict": gate_verdict(gate),
        "stages": compare_stages(bare, consult, tasks),
        "activity": compare_activity(bare, consult),
        "rules": rule_scorecard(bare, consult),
        "skills": [skill_row(t, bare.get(t, []), consult.get(t, [])) for t in tasks],
    }


def task_briefs(task: str, entries: list[dict]) -> dict:
    """How many briefs the task's steps open, and where that count came from.

    The count comes from the trials' own step names (stages.brief_count), so a later change to the task's steps
    does not change an old run's limit. When the trials disagree, as a truncated trial would, the count most trials
    share wins (the larger on a tie) and the source says so. Only when no trial names a brief step does the count come
    from the task's current task.toml, with a warning on stderr.
    """
    counts = Counter(e["briefs"] for e in entries if e.get("briefs") is not None)
    if len(counts) == 1:
        return {"briefs": next(iter(counts)), "source": "trials"}
    if counts:
        briefs = max(counts, key=lambda n: (counts[n], n))
        spread = ", ".join(f"{n} in {counts[n]}" for n in sorted(counts, reverse=True))
        warn(f"{task}: the trials disagree on how many briefs the task opens ({spread}); the cost limit uses {briefs}")
        return {"briefs": briefs, "source": f"trials disagree: {spread}"}
    briefs = brief_steps(task)
    if briefs is None:
        warn(f"{task}: no trial names a brief step and there is no task.toml; the cost limit assumes one brief")
        return ONE_BRIEF
    warn(f"{task}: no trial names a brief step; the cost limit counts the briefs in the current task.toml ({briefs})")
    return {"briefs": briefs, "source": "task.toml"}


def brief_steps(task: str) -> int | None:
    """How many of the steps in the task's current task.toml open a brief (a name ending in `brief`), at least 1;
    None when the task has no task.toml."""
    path = TASKS_DIR / task.split("/")[-1] / "task.toml"
    if not path.is_file():
        return None
    steps = tomllib.loads(path.read_text()).get("steps", [])
    return max(1, sum(1 for step in steps if str(step.get("name", "")).endswith("brief")))


def warn(message: str) -> None:
    """Print a warning about the run's figures on stderr, apart from the report on stdout."""
    print(f"lift: {message}", file=sys.stderr)


def cost_limit(briefs: int) -> float:
    """The cost gate for a task: a multi-stage build, which opens more than one brief, gets the higher limit."""
    return MULTI_STAGE_COST_GATE if briefs > 1 else COST_GATE


def cost_gate(rows: list[dict], briefs: dict[str, dict]) -> list[dict]:
    """Per Consult task: each arm's mean cost, agent time, and API calls, Consult's multiple of bare, the task's
    limits from its brief count (task_briefs; ONE_BRIEF for a task briefs lacks), and whether cost and agent time
    both stay within them. A task that cannot be checked gets within None and the reason (gate_gap), so it shows in
    the table instead of dropping out. Cost without the tokens added at resumes and cost per changed line come
    alongside, for reading the cost ratio."""
    gate = []
    for row in rows:
        metrics = {
            m: {**row["cost"][m], "ratio": ratio(row["cost"][m])} for m in ("cost_usd", "agent_seconds", "api_calls")
        }
        task_brief = briefs.get(row["task"], ONE_BRIEF)
        limits = {"cost_usd": cost_limit(task_brief["briefs"]), "agent_seconds": TIME_GATE}
        reason = gate_gap(row)
        within = None if reason else all(metrics[m]["ratio"] <= limit for m, limit in limits.items())
        metrics["cost_without_resume"] = cost_without_resume(row["cost"])
        metrics["cost_per_line"] = cost_per_line(row["cost"])
        gate.append(
            {"task": row["task"], **metrics, "briefs": task_brief, "limits": limits, "within": within, "reason": reason}
        )
    return gate


def gate_gap(row: dict) -> str | None:
    """Why a task's cost and agent time cannot be checked against the gate, or None when they can."""
    if not row["trials"]["bare"]:
        return "no bare trials"
    for metric, label in GATE_METRICS.items():
        means = row["cost"][metric]
        if means["bare"] is None:
            return f"no bare {label}"
        if not means["bare"]:
            return f"bare {label} 0"
        if means["consult"] is None:
            return f"no consult {label}"
    return None


def gate_verdict(gate: list[dict]) -> dict:
    """The gate over every task: fail when any task is outside it, else unknown when any task could not be checked
    (or there are none), else pass; with the count of tasks within, outside, and unknown."""
    counts = Counter("unknown" if g["within"] is None else "within" if g["within"] else "outside" for g in gate)
    verdict = "fail" if counts["outside"] else "unknown" if counts["unknown"] or not gate else "pass"
    return {"verdict": verdict, **{k: counts[k] for k in ("within", "outside", "unknown")}}


def cost_without_resume(cost: dict) -> dict:
    """Each arm's mean cost less its mean cost of tokens added at resumes, and Consult's multiple of bare's."""
    spent = {arm: difference(cost["cost_usd"][arm], cost["resume_cost_usd"][arm]) for arm in COST_ARMS}
    return {**spent, "ratio": ratio(spent)}


def cost_per_line(cost: dict) -> dict:
    """Each arm's mean cost over its mean lines changed, and Consult's multiple of bare's."""
    per_line = {arm: quotient(cost["cost_usd"][arm], cost["lines_changed"][arm]) for arm in COST_ARMS}
    return {**per_line, "ratio": ratio(per_line)}


def difference(value: float | None, less: float | None) -> float | None:
    return None if value is None or less is None else value - less


def quotient(value: float | None, by: float | None) -> float | None:
    return value / by if value is not None and by else None


def compare_stages(bare: dict[str, list[dict]], consult: dict[str, list[dict]], tasks: list[str]) -> dict[str, dict]:
    """Per task where both arms have stage figures (stages.stage_costs): each stage's mean per arm with Consult's
    multiple of bare's, then a total row. The stage list is the one most trials of both arms share (the longer on a
    tie), so one truncated trial cannot set it. Trials without stage figures or with another stage list are left out
    and counted under "dropped"."""
    result = {}
    for task in tasks:
        entries = {"bare": bare.get(task, []), "consult": consult.get(task, [])}
        lists = Counter(tuple(names) for e in chain(*entries.values()) if (names := stage_names(e)))
        if not lists:
            continue
        names = list(max(lists, key=lambda n: (lists[n], len(n))))
        arms = {arm: [e for e in group if stage_names(e) == names] for arm, group in entries.items()}
        if not all(arms.values()):
            continue
        rows = [stage_row(name, arms) for name in names]
        result[task] = {
            "trials": {arm: len(group) for arm, group in arms.items()},
            "dropped": {arm: len(entries[arm]) - len(arms[arm]) for arm in COST_ARMS},
            "stages": [*rows, total_row(rows)],
        }
    return result


def stage_names(entry: dict) -> list[str] | None:
    return [s["stage"] for s in entry["stages"]] if entry.get("stages") else None


def stage_row(name: str, arms: dict[str, list[dict]]) -> dict:
    row: dict = {"stage": name}
    for metric in stages.STAGE_METRICS:
        means = {
            arm: statistics.fmean(next(s[metric] for s in e["stages"] if s["stage"] == name) for e in entries)
            for arm, entries in arms.items()
        }
        row[metric] = {**means, "ratio": ratio(means)}
    return row


def total_row(rows: list[dict]) -> dict:
    """The stage means summed, which equal each arm's mean trial total."""
    row: dict = {"stage": "total"}
    for metric in stages.STAGE_METRICS:
        sums = {arm: sum(r[metric][arm] for r in rows) for arm in COST_ARMS}
        row[metric] = {**sums, "ratio": ratio(sums)}
    return row


def ratio(means: dict) -> float | None:
    """Consult's mean as a multiple of bare's; None when either is missing or bare's is 0."""
    return means["consult"] / means["bare"] if means["bare"] and means["consult"] is not None else None


def mean_cost(entries: list[dict], metric: str) -> float | None:
    """Mean over the trials that recorded the metric; None when none did."""
    values = recorded(entries, metric)
    return statistics.fmean(values) if values else None


def recorded(entries: list[dict], metric: str) -> list[float]:
    return [e["cost"][metric] for e in entries if e["cost"][metric] is not None]


def compare_activity(bare: dict[str, list[dict]], consult: dict[str, list[dict]]) -> dict:
    """Per activity and measure, each arm's suite mean per trial, plus the activity's share of Consult's extra
    seconds and output tokens (None when Consult spent no more). Only tasks where both arms recorded activity count.
    """
    tasks = sorted(t for t in consult if with_activity(bare.get(t, [])) and with_activity(consult[t]))
    if not tasks:
        return {"tasks": 0, "activities": {}}
    rows = {
        name: {
            m: {"bare": activity_mean(bare, tasks, name, m), "consult": activity_mean(consult, tasks, name, m)}
            for m in activity.MEASURES
        }
        for name in activity.CATEGORIES
    }
    for measure in ("seconds", "output_tokens"):
        extra = sum(r[measure]["consult"] - r[measure]["bare"] for r in rows.values())
        for r in rows.values():
            r[measure]["share_of_extra"] = (r[measure]["consult"] - r[measure]["bare"]) / extra if extra > 0 else None
    return {"tasks": len(tasks), "activities": rows}


def with_activity(entries: list[dict]) -> list[dict]:
    return [e for e in entries if e.get("activity")]


def activity_mean(by_task: dict[str, list[dict]], tasks: list[str], name: str, measure: str) -> float:
    return suite_means({t: [e["activity"][name][measure] for e in with_activity(by_task[t])] for t in tasks}, tasks)


def compare_cost(bare: dict[str, list[dict]], consult: dict[str, list[dict]], metric: str, seed: int = 0) -> dict:
    """Each arm's suite mean for the metric, the change, and a 90% bootstrap interval when one can be estimated.

    Only recorded values count, and only tasks where both arms recorded the metric, so every resample averages
    over the same tasks as the point estimate.
    """
    b = {t: recorded(entries, metric) for t, entries in bare.items()}
    c = {t: recorded(entries, metric) for t, entries in consult.items()}
    tasks = sorted(t for t in c if b.get(t) and c[t])
    if not tasks:
        return {"bare": None, "consult": None, "change": None, "interval": None, "tasks": 0}
    before, after = suite_means(b, tasks), suite_means(c, tasks)
    result = {"bare": before, "consult": after, "change": after - before, "interval": None, "tasks": len(tasks)}
    if values_estimable([b[t] for t in tasks] + [c[t] for t in tasks]):
        rng = random.Random(seed)
        draws = [
            suite_means(resample_values(c, tasks, rng), tasks) - suite_means(resample_values(b, tasks, rng), tasks)
            for _ in range(BOOTSTRAP_ROUNDS)
        ]
        result["interval"] = interval(draws)
    return result


def suite_means(values: dict[str, list[float]], tasks: list[str]) -> float:
    """Mean of the per-task means, each task weighted equally."""
    return statistics.fmean(statistics.fmean(values[t]) for t in tasks)


def resample_values(values: dict[str, list[float]], tasks: list[str], rng: random.Random) -> dict[str, list[float]]:
    return {t: rng.choices(values[t], k=len(values[t])) for t in tasks}


def values_estimable(groups: list[list[float]]) -> bool:
    """Every arm-task has 2+ recorded values and some group varies, as estimable() asks of rewards."""
    return all(len(g) >= 2 for g in groups) and any(len(set(g)) > 1 for g in groups)


def failed_trials(entries: Iterable[dict]) -> list[str]:
    """Trials with an agent or verifier failure, or no reward; a missing reward counts as 0."""
    return [e["trial"] for e in entries if e.get("error") or e["reward"] is None]


def rule_pass_rates(by_task: dict[str, list[dict]], key: str = "rules") -> dict[str, tuple[float, set[str], int]]:
    """rule id -> (mean score over every trial that scored it, tasks that scored it, trials that scored it).

    key "rules" reads the deterministic checks; "judge_rules" reads the judge's answers per rule.
    """
    scores: dict[str, list[float]] = defaultdict(list)
    tasks: dict[str, set[str]] = defaultdict(set)
    for task, entries in by_task.items():
        record_task_rules(task, entries, scores, tasks, key)
    return {rule: (statistics.fmean(values), tasks[rule], len(values)) for rule, values in scores.items()}


def record_task_rules(task: str, entries: list[dict], scores: dict, tasks: dict, key: str = "rules") -> None:
    for rule, value in chain.from_iterable((e.get(key) or {}).items() for e in entries):
        scores[rule].append(value)
        tasks[rule].add(task)


def rule_scorecard(bare: dict[str, list[dict]], consult: dict[str, list[dict]]) -> list[dict]:
    """Per-rule pass rates and trial counts; an arm with no trial that scored the rule shows None, not 0.

    A trial that gave a rule nothing to score (rules-na.json) is not counted, so n can differ by arm.
    Judge answers get their own rows (method "judge"), apart from the deterministic checks ("check").
    """
    return scorecard_rows(bare, consult, "rules", "check") + scorecard_rows(bare, consult, "judge_rules", "judge")


def scorecard_rows(bare: dict[str, list[dict]], consult: dict[str, list[dict]], key: str, method: str) -> list[dict]:
    b, c = rule_pass_rates(bare, key), rule_pass_rates(consult, key)
    empty = (None, set(), 0)
    rows = []
    for rule in sorted(set(b) | set(c)):
        (bare_rate, bare_tasks, bare_n), (consult_rate, consult_tasks, consult_n) = (
            b.get(rule, empty),
            c.get(rule, empty),
        )
        lift = None if bare_rate is None or consult_rate is None else consult_rate - bare_rate
        rows.append(
            {
                "rule": rule,
                "method": method,
                "tasks": len(bare_tasks | consult_tasks),
                "bare": bare_rate,
                "consult": consult_rate,
                "lift": lift,
                "n_bare": bare_n,
                "n_consult": consult_n,
            }
        )
    return rows


def skill_row(task: str, bare: list[dict], consult: list[dict]) -> dict:
    """Consult-arm skills against the task's expected and silent lists; sign-off mode per arm."""
    meta = task_meta(task)
    read = Counter(chain.from_iterable(set(e["skills_read"]) for e in consult))
    trials = max(len(consult), 1)
    intended, silent = meta.get("intended_skills") or [], meta.get("expect_silent") or []
    return {
        "task": task,
        "fired": {s: read[s] / trials for s in intended if read[s]},
        "missed": [s for s in intended if not read[s]],
        "silent_violations": {s: read[s] / trials for s in silent if read[s]},
        "signoff_mode": {"bare": mode_counts(bare), "consult": mode_counts(consult)},
    }


def mode_counts(entries: list[dict]) -> dict[str, int]:
    return dict(Counter(e["signoff_mode"] for e in entries if e.get("signoff_mode")))


def render_markdown(summary: dict, bare_dir: Path, consult_dir: Path) -> str:
    lines = [
        f"# Lift: {consult_dir.name} vs {bare_dir.name}",
        "",
        (
            "| task | bare | consult | lift | floor rate (bare / consult) | p25 (bare / consult) "
            "| skill_triggering (consult) | non_interruption (bare / consult) |"
        ),
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in summary["tasks"]:
        r, f, t = row["readouts"], row["floor_rate"], row["low_tail"]
        lines.append(
            f"| {row['task']} | {row['bare']:.3f} | {row['consult']:.3f} | {row['lift']:+.3f} "
            f"| {f['bare']:.0%} / {f['consult']:.0%} | {t['bare']:.2f} / {t['consult']:.2f} "
            f"| {r['skill_triggering']['consult']:.2f} "
            f"| {r['non_interruption']['bare']:.2f} / {r['non_interruption']['consult']:.2f} |"
        )
    lines += ["", *render_comparison(summary["suite"], "Suite lift"), ""]
    if summary["judge_excluded"]:
        lines += [JUDGE_EXCLUDED_NOTE, ""]
    for row in summary["tasks"]:
        if row["dimensions"]:
            dims = ", ".join(f"{d} {v['bare']:.2f}->{v['consult']:.2f}" for d, v in row["dimensions"].items())
            lines.append(f"- {row['task']}: {dims}")
        if row["failed"]:
            lines.append(f"- {row['task']}: no reward for {', '.join(row['failed'])}")
    lines += render_environment_checked(summary["environment_checked"])
    sections = render_cost(summary["cost"]) + render_gate(summary["gate"], summary["gate_verdict"])
    sections += render_stages(summary["stages"])
    sections += render_activity(summary["activity"])
    sections += render_rules(summary["rules"]) + render_skills(summary["skills"])
    return "\n".join(lines + sections) + "\n"


def render_environment_checked(checked: list[dict]) -> list[str]:
    if not checked:
        return []
    reasons = "; ".join(dict.fromkeys(c["reason"] for c in checked))
    trials = ", ".join(c["trial"] for c in checked)
    about = f"Scored although their task's environment/ changed since the run, checked by hand ({reasons})"
    return ["", f"{about}: {len(checked)} trials: {trials}"]


def render_cost(cost: dict[str, dict]) -> list[str]:
    rows = [render_cost_row(m, cost[m]) for m in COST_METRICS if cost[m]["change"] is not None]
    if not rows:
        return []
    header = [
        "",
        "## Cost and effort",
        "",
        "| metric | tasks | bare | consult | change | 90% interval |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    return header + rows + ["", COST_NOTE]


def render_gate(gate: list[dict], verdict: dict) -> list[str]:
    """The per-task gate table, every Consult task included, then the overall verdict."""
    if not gate:
        return []
    header = [
        "",
        "## Per-task cost against the gate",
        "",
        (
            f"Agent time stays within {TIME_GATE}x bare's on every task. Cost stays within {COST_GATE}x for a single "
            f"change and {MULTI_STAGE_COST_GATE}x for a multi-stage build, a task that opens more than one brief. The "
            "briefs column gives the count and where it came from: the trials' step names, or task.toml when no trial "
            "names a brief step."
        ),
        "",
        (
            "| task | cost (bare / consult) | cost ratio | briefs (source) | cost limit | agent minutes (bare / consult) "
            "| time ratio | API calls (bare / consult) | cost ratio without resume tokens | USD per 100 changed lines "
            "(bare / consult) | line-cost ratio | within gate |"
        ),
        "| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    return header + [render_gate_row(row) for row in gate] + ["", render_verdict(verdict, len(gate))]


def render_gate_row(row: dict) -> str:
    cost, seconds, calls = row["cost_usd"], row["agent_seconds"], row["api_calls"]
    api = "-" if calls["ratio"] is None else f"{calls['bare']:,.0f} / {calls['consult']:,.0f}"
    line = row["cost_per_line"]
    per_100 = "-" if line["ratio"] is None else f"{100 * line['bare']:,.2f} / {100 * line['consult']:,.2f}"
    within = {True: "yes", False: "no", None: f"unknown: {row['reason']}"}[row["within"]]
    return (
        f"| {row['task']} | {pair(cost, ',.2f')} | {times(cost['ratio'])} "
        f"| {row['briefs']['briefs']} ({row['briefs']['source']}) | {row['limits']['cost_usd']:.1f}x "
        f"| {pair(seconds, ',.1f', 1 / 60)} | {times(seconds['ratio'])} | {api} "
        f"| {times(row['cost_without_resume']['ratio'])} | {per_100} | {times(line['ratio'])} | {within} |"
    )


def render_verdict(verdict: dict, tasks: int) -> str:
    """The line under the gate table: the overall verdict and the count of tasks within, outside, and unknown."""
    return (
        f"Gate verdict: {verdict['verdict']}. Within the gate on {verdict['within']} of {tasks} tasks, outside on "
        f"{verdict['outside']}, unknown on {verdict['unknown']}. A task that cannot be checked counts as unknown, "
        "not as within."
    )


def pair(means: dict, spec: str, scale: float = 1.0) -> str:
    """Bare's and Consult's means as `bare / consult`, scaled, with - for a missing one."""
    return " / ".join("-" if means[arm] is None else format(means[arm] * scale, spec) for arm in ("bare", "consult"))


def times(value: float | None) -> str:
    """A ratio as `1.23x`, or - when there is none."""
    return "-" if value is None else f"{value:.2f}x"


STAGE_FORMATS = {
    "api_calls": ("API calls", ",.1f"),
    "cost_usd": ("cost", ",.2f"),
    "output_tokens": ("output tokens", ",.0f"),
}


def render_stages(by_task: dict[str, dict]) -> list[str]:
    """A table per multi-step task: each stage's API calls, cost, and output tokens per arm, with the ratio."""
    lines = []
    columns = " | ".join(f"{label} (bare / consult) | ratio" for label, _ in STAGE_FORMATS.values())
    for task, result in by_task.items():
        trials, dropped = result["trials"], result["dropped"]
        left_out = (
            f" Left out: {dropped['bare']} bare and {dropped['consult']} consult trials whose stage figures are missing "
            "or follow another stage list."
            if any(dropped.values())
            else ""
        )
        lines += [
            "",
            f"## Per-stage cost: {task}",
            "",
            (
                f"Per trial, over {trials['bare']} bare and {trials['consult']} consult trials. A stage is a step, or "
                "the steps that share a name prefix such as `s2-`. API calls split the session at each prompt; cost "
                "and output tokens are the rise in Harbor's running totals per step, so the stages sum to the trial."
                + left_out
            ),
            "",
            f"| stage | {columns} |",
            "| --- |" + " ---: | ---: |" * len(STAGE_FORMATS),
        ]
        lines += [render_stage_row(row) for row in result["stages"]]
    return lines


def render_stage_row(row: dict) -> str:
    cells = [
        f"{format(row[m]['bare'], spec)} / {format(row[m]['consult'], spec)} | {times(row[m]['ratio'])}"
        for m, (_, spec) in STAGE_FORMATS.items()
    ]
    return f"| {row['stage']} | " + " | ".join(cells) + " |"


def render_activity(result: dict) -> list[str]:
    """Activities sorted by Consult's extra seconds, leaving out those neither arm did."""
    rows = sorted(
        ((name, r) for name, r in result["activities"].items() if r["calls"]["bare"] or r["calls"]["consult"]),
        key=lambda item: item[1]["seconds"]["bare"] - item[1]["seconds"]["consult"],
    )
    if not rows:
        return []
    header = [
        "",
        "## Where the time goes",
        "",
        (
            f"Per trial, over {result['tasks']} tasks. Share is the activity's part of Consult's extra. Seconds run "
            "from each call to the next step, so they include the model's time to write that step; messages, which "
            "end a turn, get no seconds of their own."
        ),
        "",
        (
            "| activity | calls (bare / consult) | seconds (bare / consult) | share of extra seconds "
            "| output tokens (bare / consult) | share of extra tokens |"
        ),
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    return header + [render_activity_row(name, r) for name, r in rows]


def render_activity_row(name: str, r: dict) -> str:
    def pair(measure: str, spec: str) -> str:
        return f"{format(r[measure]['bare'], spec)} / {format(r[measure]['consult'], spec)}"

    def share(measure: str) -> str:
        value = r[measure]["share_of_extra"]
        return "n/a" if value is None else f"{value:.0%}"

    return (
        f"| {activity.CATEGORIES[name]} | {pair('calls', ',.1f')} | {pair('seconds', ',.0f')} | {share('seconds')} "
        f"| {pair('output_tokens', ',.0f')} | {share('output_tokens')} |"
    )


def render_cost_row(metric: str, result: dict) -> str:
    label, spec = COST_LABELS[metric]
    change = format(result["change"], "+" + spec)
    if result["bare"]:
        change += f" ({result['change'] / result['bare']:+.0%})"
    bounds = result["interval"]
    spread = (
        "no interval"
        if bounds is None
        else (f"{format(bounds[0], '+' + spec)} to {format(bounds[1], '+' + spec)}, {noise_verdict(*bounds)}")
    )
    means = f"{format(result['bare'], spec)} | {format(result['consult'], spec)}"
    return f"| {label} | {result['tasks']} | {means} | {change} | {spread} |"


def render_comparison(result: dict, label: str, before: str = "the earlier job") -> list[str]:
    lines = [
        f"{label}: {result['reward']:+.3f} ({interval_text(result['reward_interval'], '+.3f')})",
        (
            f"Floor rate change: {result['floor_rate']:+.0%} ({interval_text(result['floor_rate_interval'], '+.0%')}). "
            f"Below the floor means verification failed or reward < {FLOOR_REWARD}."
        ),
    ]
    if result["missing"]:
        lines.append(f"Left out, no trials in {before}: {', '.join(result['missing'])}")
    return lines


def interval_text(bounds: tuple[float, float] | None, spec: str) -> str:
    if bounds is None:
        return "no interval: needs 2+ trials per task in each job and some spread"
    lo, hi = bounds
    return f"90% interval {format(lo, spec)} to {format(hi, spec)}, {noise_verdict(lo, hi)}"


def noise_verdict(lo: float, hi: float) -> str:
    return "not distinguishable from noise" if lo <= 0.0 <= hi else "interval excludes 0"


def render_regression(result: dict, baseline_dir: Path) -> list[str]:
    return [
        "",
        f"## Against the earlier Consult job {baseline_dir.name}",
        "",
        *render_comparison(result, "Reward change"),
    ]


def aligned_comparison(before: dict[str, list[dict]], after: dict[str, list[dict]]) -> dict:
    """compare() after judge alignment, plus each compared task's mean reward in both jobs."""
    before, after, judge_excluded = align(before, after)
    result = compare(before, after)
    rows = [
        {"task": t, "before": mean_reward(before[t], "reward"), "after": mean_reward(after[t], "reward")}
        for t in result["tasks"]
    ]
    failed = failed_trials(chain.from_iterable(before[t] + after[t] for t in result["tasks"]))
    return {**result, "judge_excluded": judge_excluded, "rows": rows, "failed": failed}


def stub_comparisons(bare: dict[str, list[dict]], stub: dict[str, list[dict]], consult: dict[str, list[dict]]) -> dict:
    """content: stub to consult, the effect of skill bodies. listing: bare to stub, the effect of listing and hook."""
    return {"content": aligned_comparison(stub, consult), "listing": aligned_comparison(bare, stub)}


def content_verdict(result: dict) -> str:
    if result["failed"]:
        return (
            "Verdict: withheld, failed trials are listed above. "
            "Rerun them before reading the change as a skill-content effect."
        )
    if result["reward_interval"] is None:
        return "Verdict: no interval, so this run cannot say whether skill content changes the reward."
    lo, hi = result["reward_interval"]
    if lo > 0.0:
        return "Verdict: consult beats stub, interval excludes 0. Skill content raises the reward."
    if hi < 0.0:
        return "Verdict: consult scores below stub, interval excludes 0. Skill content lowers the reward."
    return "Verdict: consult does not beat stub beyond noise, interval contains 0."


def render_stub(comparisons: dict) -> list[str]:
    content, listing = comparisons["content"], comparisons["listing"]
    return [
        *arm_section("Skill content: consult vs stub", content, "stub", "consult"),
        content_verdict(content),
        *arm_section("Listing and hook: stub vs bare", listing, "bare", "stub"),
    ]


def arm_section(title: str, result: dict, before: str, after: str) -> list[str]:
    lines = [
        "",
        f"## {title}",
        "",
        f"| task | {before} | {after} | {after} - {before} |",
        "| --- | ---: | ---: | ---: |",
    ]
    lines += [
        f"| {r['task']} | {r['before']:.3f} | {r['after']:.3f} | {r['after'] - r['before']:+.3f} |"
        for r in result["rows"]
    ]
    lines += ["", *render_comparison(result, "Reward change", f"the {before} job")]
    if result["failed"]:
        lines.append(f"Failed trials (no reward counts as 0): {', '.join(result['failed'])}")
    return lines + ([JUDGE_EXCLUDED_NOTE] if result["judge_excluded"] else [])


def render_rules(rows: list[dict]) -> list[str]:
    if not rows:
        return []
    lines = [
        "",
        "## Rules",
        "",
        "| rule | method | tasks | bare pass | consult pass | lift | n bare | n consult |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    lines += [
        f"| {r['rule']} | {r['method']} | {r['tasks']} | {rate(r['bare'], '.2f')} | {rate(r['consult'], '.2f')}"
        f" | {rate(r['lift'], '+.2f')} | {r['n_bare']} | {r['n_consult']} |"
        for r in rows
    ]
    return lines


def rate(value: float | None, spec: str) -> str:
    return "-" if value is None else format(value, spec)


def render_skills(rows: list[dict]) -> list[str]:
    lines = [
        "",
        "## Skills (consult arm)",
        "",
        "| task | fired | missed | silent violations | signoff_mode (bare / consult) |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        modes = f"{format_modes(r['signoff_mode']['bare'])} / {format_modes(r['signoff_mode']['consult'])}"
        lines.append(
            f"| {r['task']} | {format_shares(r['fired'])} | {', '.join(r['missed']) or 'none'} "
            f"| {format_shares(r['silent_violations'])} | {modes} |"
        )
    return lines


def format_shares(shares: dict[str, float]) -> str:
    return ", ".join(f"{skill} {share:.0%}" for skill, share in shares.items()) or "none"


def format_modes(counts: dict[str, int]) -> str:
    return ", ".join(f"{mode} {n}" for mode, n in counts.items()) or "-"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("bare_job", type=Path)
    parser.add_argument("consult_job", type=Path)
    parser.add_argument("--baseline-consult", type=Path, help="an earlier Consult job to compare this one against")
    parser.add_argument("--stub", type=Path, help="a stub-arm job: adds consult vs stub and stub vs bare")
    args = parser.parse_args(argv[1:])
    bare_dir, consult_dir = args.bare_job, args.consult_job
    bare, consult = load_trials(bare_dir), load_trials(consult_dir)
    summary = summarize(bare, consult)
    markdown = render_markdown(summary, bare_dir, consult_dir)
    if args.stub:
        summary["stub"] = stub_comparisons(bare, load_trials(args.stub), consult)
        markdown += "\n".join(render_stub(summary["stub"])) + "\n"
    if args.baseline_consult:
        before, after, _ = align(load_trials(args.baseline_consult), consult)
        summary["regression"] = compare(before, after)
        markdown += "\n".join(render_regression(summary["regression"], args.baseline_consult)) + "\n"
    out_dir = consult_dir.parent / "lift"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{consult_dir.name}.json").write_text(json.dumps(summary, indent=2))
    (out_dir / f"{consult_dir.name}.md").write_text(markdown)
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
