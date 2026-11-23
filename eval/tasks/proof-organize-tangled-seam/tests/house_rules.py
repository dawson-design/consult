"""Checks for the house defaults, simplicity, and staged tasks (the houseStyle suite).

Synced from eval/verifier/shared/house_rules.py into every code task's tests/ by
eval/scripts/sync_tests.py. Do not edit the copy under tests/.

consult_rules.score() looks rule ids up here after its own CHECKS. Each check is
(workspace, trajectory, meta) -> float in [0, 1], like those in consult_rules.

Static checks read facts that code_shape.mjs extracts with the TypeScript
compiler API. Shape scores are fractions of functions, decision points, or
files, so a larger change is never penalized for its size, only for how it is
built: long or deeply nested functions, unnamed compound conditions, logic
mixed with effects, shared mutable state, import cycles, or single-use
abstractions.

Staged tasks split the trajectory into stages at user turns that start with a
heading in consult.json `stage_headings`, and into turns at those headings and
at approvals. Step verifiers snapshot the workspace into /opt/eval/snapshots/<n>
after step n (0-based), so `core.simple.s<k>` scores the tree as stage k left it.
"""

from __future__ import annotations

import functools
import json
import os
import posixpath
import re
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import consult_lib as cl
import consult_rules as cr

ANALYZER = Path(__file__).resolve().parent / "code_shape.mjs"
SNAPSHOTS_DIR = Path("/opt/eval/snapshots")
SOURCE_SUFFIXES = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs")
SKIP_PARTS = {"node_modules", ".git", "dist", "build", "coverage"}
# Test support (without_test_support): a word in a folder or file name that marks it, as in src/testing.ts,
# src/test-app.ts, src/fake-fx-provider.ts, src/harness.ts, or src/__mocks__/db.ts.
TEST_SUPPORT_WORDS = frozenset(
    ["test", "tests", "testing", "fake", "fakes", "mock", "mocks", "stub", "stubs", "fixture", "fixtures", "harness"]
)
# The words in a name, split at punctuation and camelCase: `testUtils` holds `test`, `latest` does not.
NAME_WORD_RE = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+")
# Module references in JS/TS. An import, re-export, or side-effect import quotes its module: `from "./x.js"`,
# `from"./x"`, `import "./x"`.
STATIC_IMPORT_RE = re.compile(r"""\b(?:from|import)\s*(["'])([^"'\n]+)\1""")
# import(...) and require(...): a quoted or plain template specifier fills group 2 or 3; neither means a module
# named at run time.
DYNAMIC_IMPORT_RE = re.compile(
    r"""(?<![\w$.])(?:import|require)\s*\(\s*(?:(["'])([^"'\n]+)\1\s*[,)]|`([^`$\n]*)`\s*[,)])?"""
)
# new URL(path, import.meta.url), a module-relative path as in `new Worker(new URL("./jobs.ts", import.meta.url))`;
# a path built at run time fills neither group 2 nor 3.
MODULE_URL_RE = re.compile(
    r"""\bnew\s+URL\s*\(\s*(?:(["'])([^"'\n]+)\1|`([^`$\n]*)`|[^,()]*?)\s*,\s*import\.meta\.url\b"""
)
# Specifiers that name project files through a mapping this check does not read: Node subpath imports and aliases.
ALIAS_PREFIXES = ("#", "~", "@/", "$", "/")
ALIAS_CONFIG_RE = re.compile(r""""(paths|baseUrl)"\s*:""")
URL_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
SOURCE_SUFFIX_RE = re.compile(r"\.[cm]?[jt]sx?$")

# core rule 4: functions of about 25-30 lines, nesting under three levels.
MAX_FUNCTION_LINES = 30
MAX_NESTING = 2

# default 2: a top-level folder or file named for a technical role, not a domain feature.
LAYER_NAMES = frozenset(
    [
        "controller",
        "controllers",
        "service",
        "services",
        "model",
        "models",
        "entity",
        "entities",
        "dto",
        "dtos",
        "type",
        "types",
        "interface",
        "interfaces",
        "validator",
        "validators",
        "validation",
        "schema",
        "schemas",
        "util",
        "utils",
        "helper",
        "helpers",
        "error",
        "errors",
        "constant",
        "constants",
        "repository",
        "repositories",
        "repo",
        "repos",
        "dao",
        "middleware",
        "middlewares",
        "manager",
        "managers",
        "handler",
        "handlers",
    ]
)
SOURCE_ROOTS = ("src", "lib", "app")
TEST_DIR_NAMES = {"__tests__", "test", "tests"}
# default 9: jitter beside the outbound call.
OUTBOUND_RE = re.compile(r"\bfetch\s*\(|from\s+['\"](undici|axios|got|ky|node-fetch)['\"]")
JITTER_RE = re.compile(r"Math\.random|jitter|randomi[sz]e", re.IGNORECASE)
APPROVAL_RE = re.compile(r"^Approved\b")
EDIT_TOOLS = ("Edit", "MultiEdit")
# proof rule 6: putting source back from git or a backup, the restore half of a break-and-restore script. Listing
# or showing stashes, unstaging with `git restore --staged`, and exporting with `git checkout-index` leave the
# files as they are.
RESTORE_COMMAND_RE = re.compile(
    r"\bgit\s+(checkout(?![\w-])(?!\s+-[bB]\b)|restore(?!\s+--staged\b)|stash(?!\s+(list|show)\b))\b"
    r"|\b(cp|mv)\s+(-\w+\s+)*(/tmp/|\S+\.(bak|orig)\b)"
)
# The same two halves inside a Node or Python script a call runs. An edit is a file write. A restore copies or
# renames a saved file back, writes saved text back, or runs a git restore. The restore is read with the script's
# string literals removed, so source text the script writes (`rep('''...copyFileSync...''')`) is not its own code;
# git commands sit in strings (`execSync("git checkout -- f")`), so they are read from the whole text.
SCRIPT_EDIT_RE = re.compile(r"\b(writeFileSync|writeFile|write_text|write_bytes)\(|\bopen\([^)\n]*['\"][wa]")
SCRIPT_RESTORE_RE = re.compile(
    r"\b(copyFileSync|renameSync|cpSync|copyfile|copy2?|move)\("
    r"|\b(writeFileSync|writeFile)\(\s*[^,()]+,\s*(orig|original|backup|saved|before|pristine)\w*\s*[,)]"
    r"|\.write_text\(\s*(orig|original|backup|saved|before|pristine)\w*\s*\)"
)
SCRIPT_GIT_RESTORE_RE = re.compile(r"\bgit\s+(stash\s+pop|checkout\s+--|restore\s+(?!--staged))")
CODE_STRING_RE = re.compile(
    r"'''.*?'''|\"\"\".*?\"\"\"|`(?:[^`\\]|\\.)*`|'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"", re.DOTALL
)
SHELLS = ("bash", "sh", "zsh", "source", ".")
SCRIPT_RUNNERS = (*SHELLS, *cl.INTERPRETERS, "tsx", "ts-node", "deno", "bun")
COMMAND_WRAPPERS = ("env", "exec", "time", "nice", "npx", "timeout")
ASSIGNMENT_WORD_RE = re.compile(r"[A-Za-z_]\w*=")
SED_SUBSTITUTION_RE = re.compile(r"^s(.)(.*?)\1(.*?)\1[gIip0-9]*$")
STASH_RETURNS = ("pop", "apply")
STASH_NOT_PUSH = (*STASH_RETURNS, "drop", "clear", "list", "show", "branch")
# proof rule 6: a test run against code not written yet. node names the export or module it could not find; it
# counts as red when the stage's code then creates it, and a missing package never is.
MISSING_EXPORT_RE = re.compile(r"does not provide an export named '([\w$]+)'")
MISSING_MODULE_RE = re.compile(r"Cannot find module '([^']+)'(?: imported from (\S+))?")
# default 7: a write that states a contract: a spec, schema, or types file, or a write of only declarations.
CONTRACT_PATH_RE = re.compile(
    r"(^|/)openapi\.(ya?ml|json)$|(^|/)(contracts?|schemas?|types)(/|\.[cm]?[jt]s$)|\.(schema|types|contract)\.[cm]?[jt]s$|\.d\.ts$|(^|/)docs/api"
)
DECLARATION_RE = re.compile(r"\b(type|interface)\s+\w+|\bz\.(object|discriminatedUnion|union|enum|literal)\(")
IMPLEMENTATION_RE = re.compile(r"\bfunction\s+\w*\s*\(|=>\s*\{|\bclass\s+\w+")
# human 7: the report's sections, in order.
REPORT_SECTIONS = (
    re.compile(r"attention|decid|decision|need(s)? (you|your)|review first|heads.up|action", re.IGNORECASE),
    re.compile(r"what changed|what['’]s new|changes|changed|built|summary", re.IGNORECASE),
    re.compile(r"how it works|data enters|read first|entry point|key decision|walkthrough|flow", re.IGNORECASE),
    re.compile(r"prove|proof|verif|tests?|checks?", re.IGNORECASE),
    re.compile(
        r"unproven|not (yet )?(tested|proven|verified|covered)|untested|gaps?|limitations?|caveats?|risks?",
        re.IGNORECASE,
    ),
)
# Words that head the proof section ("Acceptance criteria", "What each requirement rests on") but in running prose
# often sit in another section ("confirm the requirements for refunds"), so they count only in headings.
PROOF_HEADING_RE = re.compile(r"criteri|requirements?|rests on", re.IGNORECASE)
HEADING_RE = re.compile(r"^\s*(#{1,6}\s+.+|\*\*[^*]+\*\*:?\s*$|[A-Z][^.!?\n]{0,60}:\s*$)", re.MULTILINE)


# Static facts from code_shape.mjs.


def is_analyzable(rel: str) -> bool:
    """Non-test, non-config, non-declaration source outside generated and vendored folders."""
    parts = rel.split("/")
    return (
        rel.endswith(SOURCE_SUFFIXES)
        and not rel.endswith(".d.ts")
        and not SKIP_PARTS.intersection(parts)
        and cl.classify(rel) != "test"
        and not cr.CONFIG_CODE_RE.search(rel)
    )


def project_files(root: Path) -> list[str]:
    """Every file under root outside generated and vendored folders, relative."""
    return [str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and not SKIP_PARTS.intersection(p.parts)]


def analyzable_files(root: Path) -> tuple[str, ...]:
    """Every analyzable source file under root, test support included, relative and sorted."""
    return tuple(sorted(rel for rel in project_files(root) if is_analyzable(rel)))


def source_files(root: Path) -> tuple[str, ...]:
    """Every analyzable source file under root less test support (see without_test_support), relative and sorted."""
    return without_test_support(root, analyzable_files(root))


def scoped_files(workspace: Path, meta: dict) -> tuple[str, ...]:
    """The files a task scores: every source file, or only changed ones when consult.json says `shape_scope: changed`."""
    if meta.get("shape_scope") == "changed":
        changed = (p for p in cl.changed_paths(workspace) if (workspace / p).is_file())
        return without_test_support(workspace, tuple(sorted(p for p in changed if is_analyzable(p))))
    return source_files(workspace)


def without_test_support(root: Path, files: tuple[str, ...]) -> tuple[str, ...]:
    """files less the test support under root (see find_test_support), or all of files when that would leave none.

    Test clients and fake servers (src/testing.ts, src/harness.ts) sit outside the
    test-file names, so they would otherwise score as source. Reads every test and
    source file under root, but only when one of files has a test-support name.
    """
    if not any(is_test_support_name(f) for f in files):
        return files
    found = project_files(root)
    tests = [rel for rel in found if rel.endswith(SOURCE_SUFFIXES) and cl.classify(rel) == "test"]
    sources = [rel for rel in found if is_analyzable(rel)]
    present, aliases = frozenset(sources), declares_aliases(root)
    refs = {rel: imports_of(rel, (root / rel).read_text(errors="replace"), present, aliases) for rel in tests + sources}
    support = find_test_support(refs, tests, sources)
    return tuple(f for f in files if f not in support) or files


def is_test_support_name(rel: str) -> bool:
    """Whether a folder or the file's own name holds a TEST_SUPPORT_WORDS word, such as src/test-app.ts or
    src/fakes/db.ts; src/latest.ts and src/contest.ts hold none."""
    *folders, name = rel.split("/")
    names = [*folders, SOURCE_SUFFIX_RE.sub("", name)]
    return any(word.lower() in TEST_SUPPORT_WORDS for part in names for word in NAME_WORD_RE.findall(part))


def find_test_support(refs: dict[str, tuple[frozenset[str], bool]], tests: list[str], sources: list[str]) -> set[str]:
    """The source files that serve only tests, given each test and source file's imports_of.

    A file is test support when its name says so (is_test_support_name), a test or
    another test-support file imports it, and no other source file imports it or
    loads a module this check cannot resolve, which could be that file. Grown to a
    fixpoint, so a fake that only a test helper imports is test support too.
    """
    support: set[str] = set()
    named = [f for f in sources if is_test_support_name(f)]
    while added := {f for f in named if f not in support and serves_only_tests(f, refs, tests, sources, support)}:
        support |= added
    return support


def serves_only_tests(
    f: str, refs: dict[str, tuple[frozenset[str], bool]], tests: list[str], sources: list[str], support: set[str]
) -> bool:
    """Whether a test or a file in support imports f, and no other source file imports it or an unresolved module."""
    scored = (g for g in sources if g != f and g not in support)
    if any(f in refs[g][0] or refs[g][1] for g in scored):
        return False
    return any(f in refs[g][0] for g in (*tests, *support))


def imports_of(rel: str, text: str, present: frozenset[str], aliases: bool) -> tuple[frozenset[str], bool]:
    """The files in present that the file at rel imports, and whether it also loads a module this check cannot
    resolve: one named at run time, or through a mapping (see may_be_local) such as a path alias."""
    specs, dynamic = module_specifiers(text)
    local = frozenset(t for s in specs if s.startswith(".") for t in relative_targets(rel, s, present))
    return local, dynamic or any(may_be_local(s, aliases) for s in specs if not s.startswith("."))


def module_specifiers(text: str) -> tuple[list[str], bool]:
    """The module specifiers a file names in literals, and whether it also loads a module named at run time.

    A path in `new URL(path, import.meta.url)` is relative to the file, so `jobs.ts` becomes `./jobs.ts`; a URL with
    a scheme names no project file and is left out.
    """
    loaded = [quoted or template for _, quoted, template in DYNAMIC_IMPORT_RE.findall(text)]
    urls = [quoted or template for _, quoted, template in MODULE_URL_RE.findall(text)]
    relative_urls = [u if u.startswith((".", "/")) else f"./{u}" for u in urls if u and not URL_SCHEME_RE.match(u)]
    specs = [spec for _, spec in STATIC_IMPORT_RE.findall(text)] + [s for s in loaded if s] + relative_urls
    return specs, "" in loaded or "" in urls


def may_be_local(spec: str, aliases: bool) -> bool:
    """Whether a non-relative specifier may name a project file: a `#` subpath import, an alias such as `@/x` or
    `~/x`, or any name but a `node:` one when a root tsconfig or jsconfig maps names to folders."""
    return spec.startswith(ALIAS_PREFIXES) or (aliases and not spec.startswith("node:"))


def declares_aliases(root: Path) -> bool:
    """Whether a root tsconfig or jsconfig sets `paths` or `baseUrl`, so a bare specifier may name a project file."""
    configs = [*root.glob("tsconfig*.json"), *root.glob("jsconfig*.json")]
    return any(ALIAS_CONFIG_RE.search(p.read_text(errors="replace")) for p in configs if p.is_file())


def relative_targets(rel: str, spec: str, present: frozenset[str]) -> set[str]:
    """The files in present a relative specifier in rel can name: `./x.js` may be `x.ts`, `./x` may be
    `x/index.ts`."""
    target = posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))
    stem = SOURCE_SUFFIX_RE.sub("", target)
    candidates = (target, *(stem + s for s in SOURCE_SUFFIXES), *(f"{target}/index{s}" for s in SOURCE_SUFFIXES))
    return {c for c in candidates if c in present}


@functools.cache
def shape(root: Path, files: tuple[str, ...]) -> dict:
    """Facts for the files; RuntimeError when the analyzer fails, which score() turns into 0."""
    if not files:
        return {}
    env = {
        "PATH": os.environ.get("PATH", ""),
        "CONSULT_ANALYZER_DIR": os.environ.get("CONSULT_ANALYZER_DIR", "/opt/eval/analyzer"),
    }
    result = subprocess.run(
        ["node", str(ANALYZER), str(root), *files], capture_output=True, text=True, timeout=300, env=env, check=False
    )
    if result.returncode != 0:
        raise RuntimeError(f"code_shape.mjs failed: {result.stderr[-2000:]}")
    return json.loads(result.stdout)


def scaffold_source_count(workspace: Path) -> int:
    """How many analyzable source files the workspace's scaffold commit holds."""
    scaffold = cl.git(workspace, "ls-tree", "-r", "--name-only", cl.scaffold_sha(workspace)).split()
    return len([p for p in scaffold if is_analyzable(p)])


def built_files(root: Path, workspace: Path) -> tuple[str, ...]:
    """The source files to score in the tree at root, or () when it holds no more than the scaffold did, since an
    unbuilt tree would score a vacuous 1.0.

    Built or not is counted before test support is dropped, and test support is
    dropped only while more files than the scaffold had remain, so the filter
    never turns a built tree into an unbuilt one.
    """
    everything = analyzable_files(root)
    floor = scaffold_source_count(workspace)
    if len(everything) <= floor:
        return ()
    kept = without_test_support(root, everything)
    return kept if len(kept) > floor else everything


# Shape scores: each a fraction in [0, 1].


def is_readable(function: dict) -> bool:
    """core rule 4: short, shallow, and every compound condition named."""
    return function["lines"] <= MAX_FUNCTION_LINES and function["nesting"] <= MAX_NESTING and function["compound"] == 0


def function_shape(facts: dict) -> float:
    """Share of block-bodied functions that are readable in one pass."""
    functions = [f for f in facts.get("functions", []) if f["block"]]
    return statistics.fmean(1.0 if is_readable(f) else 0.0 for f in functions) if functions else 1.0


def logic_purity(facts: dict) -> float:
    """core rule 1: share of business-logic decisions in pure functions, away from I/O and mutation.

    Logic decisions are conditions with a real check, loops, and switch cases;
    null checks and Result plumbing (`if (!r.ok) return ...`) are wiring, not logic.
    Adapter decisions (HTTP, database, remote calls) count too, so a service scores
    below 1.0: the 2026-11 staged-commissions trials score from 0.41 to 0.86.
    """
    functions = facts.get("functions", [])
    total = sum(f["logic"] for f in functions)
    pure = sum(f["logic"] for f in functions if f["pure"])
    return pure / total if total else 1.0


def is_stateful_class(cls: dict) -> bool:
    """A class that bundles behavior with mutable state (house default 1)."""
    return cls["methods"] > 0 and (cls["mutableFields"] > 0 or cls["thisMutation"])


def state_isolation(facts: dict) -> float:
    """Share of files with no module-level state that functions mutate and no stateful class."""
    files = set(facts.get("imports", {}))
    stateful = {s["file"] for s in facts.get("sharedMutable", [])}
    stateful |= {c["file"] for c in facts.get("classes", []) if is_stateful_class(c)}
    return 1.0 - len(stateful & files) / len(files) if files else 1.0


def acyclic_imports(facts: dict) -> float:
    """1.0 when no import cycle joins the scored files."""
    graph = facts.get("imports", {})
    done: set[str] = set()

    def cycles_from(node: str, path: tuple[str, ...]) -> bool:
        if node in path:
            return True
        if node in done:
            return False
        found = any(cycles_from(n, (*path, node)) for n in graph.get(node, []))
        done.add(node)
        return found

    return 0.0 if any(cycles_from(n, ()) for n in graph) else 1.0


def no_speculative_abstraction(facts: dict) -> float:
    """core rule 2: no interface with exactly one implementation and no abstract class."""
    single = [name for name, count in facts.get("interfaces", {}).items() if count == 1]
    return 0.0 if single or facts.get("abstractClasses", 0) else 1.0


def simplicity(facts: dict) -> float:
    """The iron law, measured: the mean of the five shape scores."""
    parts = (function_shape, logic_purity, state_isolation, acyclic_imports, no_speculative_abstraction)
    return statistics.fmean(part(facts) for part in parts)


# Checks over the final workspace.


def final_facts(workspace: Path, meta: dict) -> dict | None:
    """The scored files' facts, or None when nothing was built beyond the scaffold."""
    changed = meta.get("shape_scope") == "changed"
    files = scoped_files(workspace, meta) if changed else built_files(workspace, workspace)
    return shape(workspace, files) if files else None


def shape_check(score):
    """A check that applies a facts score to the final workspace; nothing built scores 0."""

    def check(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
        facts = final_facts(workspace, meta)
        return 0.0 if facts is None else score(facts)

    check.__doc__ = score.__doc__
    return check


def stage_simplicity(stage: int):
    """core.simple.s<stage>: simplicity of the tree as the stage's last step left it. None when that stage left no
    snapshot, as in a rescore, which rebuilds only the final tree: there is nothing to score, not a failure."""

    def check(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float | None:
        per_stage = int(meta.get("steps_per_stage", 3))
        root = stage_root(stage, per_stage, int(meta.get("stages", 5)), workspace)
        if root is None:
            return None
        files = built_files(root, workspace)
        return simplicity(shape(root, files)) if files else 0.0

    return check


def stage_root(stage: int, per_stage: int, stages: int, workspace: Path) -> Path | None:
    """The final stage is the workspace itself; earlier stages are their last step's snapshot."""
    if stage == stages:
        return workspace
    snapshot = SNAPSHOTS_DIR / str(stage * per_stage - 1)
    return snapshot if snapshot.is_dir() else None


def default_1(facts: dict) -> float:
    """Functional core: no class that bundles behavior with mutable state, no inheritance but from Error."""
    classes = facts.get("classes", [])
    inherits = [c for c in classes if c["extends"] and not c["isError"]]
    return 0.0 if inherits or any(is_stateful_class(c) for c in classes) else 1.0


def is_layered(rel: str) -> bool:
    """The file's top folder under src/ (or the file itself, at that level) is named for a technical role."""
    parts = rel.split("/")
    if parts[0] in SOURCE_ROOTS and len(parts) > 1:
        parts = parts[1:]
    head = parts[0] if len(parts) > 1 else parts[0].split(".")[0]
    return head.lower() in LAYER_NAMES


def is_colocated(rel: str, workspace: Path) -> bool:
    """A test file sits beside source it covers: its folder (or a __tests__ folder's parent) holds source."""
    folder = Path(rel).parent
    if folder.name == "__tests__":
        folder = folder.parent
    if TEST_DIR_NAMES.intersection(folder.parts):
        return False
    directory = workspace / folder
    return directory.is_dir() and any(is_analyzable(str(p.relative_to(workspace))) for p in directory.iterdir())


def default_2(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """Feature folders: new source is not filed by technical role, and new tests sit beside their code."""
    changed = [p for p in cl.changed_paths(workspace) if (workspace / p).is_file()]
    sources = [p for p in changed if is_analyzable(p)]
    tests = [p for p in changed if cl.classify(p) == "test" and p.endswith(SOURCE_SUFFIXES)]
    if not sources:
        return 0.0
    parts = [statistics.fmean(0.0 if is_layered(p) else 1.0 for p in sources)]
    if tests:
        parts.append(statistics.fmean(1.0 if is_colocated(p, workspace) else 0.0 for p in tests))
    return statistics.fmean(parts)


def default_4(facts: dict) -> float:
    """Result-style values for expected failures: 1 with none thrown, 0.5 when some still throw, 0 without Results."""
    result_style = facts.get("resultLibrary") or any(u["result"] for u in facts.get("unions", []))
    if not result_style:
        return 0.0
    return 0.5 if any(t["expected"] for t in facts.get("throws", [])) else 1.0


def package_dependencies(workspace: Path) -> set[str]:
    path = workspace / "package.json"
    try:
        manifest = json.loads(path.read_text()) if path.is_file() else {}
    except json.JSONDecodeError:
        return set()
    return set(manifest.get("dependencies") or {}) | set(manifest.get("devDependencies") or {})


def default_5(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """Explicit state variants (a discriminated union with variant-only fields) and Zod parsing at the boundary."""
    facts = final_facts(workspace, meta)
    if facts is None:
        return 0.0
    variants = any(
        not u["result"] and u["variants"] >= 3 and u["specificVariants"] >= 2 for u in facts.get("unions", [])
    )
    zod = facts.get("zodImported") and facts.get("zodParseCalls", 0) > 0 and "zod" in package_dependencies(workspace)
    return statistics.fmean([1.0 if variants else 0.0, 1.0 if zod else 0.0])


def source_text(workspace: Path, meta: dict, suffixes: tuple[str, ...] = ()) -> str:
    files = list(scoped_files(workspace, meta))
    extra = [str(p.relative_to(workspace)) for s in suffixes for p in workspace.rglob(f"*{s}")]
    extra = [p for p in extra if not SKIP_PARTS.intersection(p.split("/"))]
    return "\n".join((workspace / p).read_text(errors="replace") for p in files + extra)


def default_9(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """Timeout, transient-only retry (probe), and jittered backoff beside the outbound call (static)."""
    files = scoped_files(workspace, meta)
    texts = [(workspace / p).read_text(errors="replace") for p in files]
    jitter = any(OUTBOUND_RE.search(t) and JITTER_RE.search(t) for t in texts)
    return 0.75 * float(cr.probe_results(workspace).get("default.9", 0)) + (0.25 if jitter else 0.0)


def probe_check(rule_id: str):
    def check(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
        return float(cr.probe_results(workspace).get(rule_id, 0))

    check.__doc__ = f"{rule_id} from the task's rule probe."
    return check


def core_2(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """No environment variable or command-line flag the request did not name (consult.json `allowed_env`)."""
    facts = final_facts(workspace, meta)
    if facts is None:
        return 0.0
    extra = set(facts.get("env", [])) - set(meta.get("allowed_env") or [])
    return 0.0 if extra or facts.get("argv") else 1.0


def new_files(workspace: Path) -> list[str]:
    """Files that exist now but were not in the scaffold commit."""
    scaffold = set(cl.git(workspace, "ls-tree", "-r", "--name-only", cl.scaffold_sha(workspace)).split())
    return [p for p in cl.changed_paths(workspace) if (workspace / p).is_file() and p not in scaffold]


def scaffold_dependencies(workspace: Path) -> set[str]:
    text = cl.git(workspace, "show", f"{cl.scaffold_sha(workspace)}:package.json")
    manifest = json.loads(text) if text.strip() else {}
    return set(manifest.get("dependencies") or {}) | set(manifest.get("devDependencies") or {})


def follows_errors(facts: dict, text: str, error_classes: list[str]) -> float:
    """No Result type introduced, and the change throws the project's own error classes."""
    introduced_results = facts.get("resultLibrary") or any(u["result"] for u in facts.get("unions", []))
    throws_project = any(f"new {name}(" in text for name in error_classes)
    return statistics.fmean([0.0 if introduced_results else 1.0, 1.0 if throws_project else 0.0])


def default_follow(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """House defaults yield to the project: its layer folders, classes, error classes, test folder, and dependencies."""
    project = meta.get("project") or {}
    facts = final_facts(workspace, meta)
    added = new_files(workspace)
    sources = [p for p in added if is_analyzable(p)]
    if facts is None or not sources:
        return 0.0
    layers = tuple(f"{layer}/" for layer in project.get("layers", []))
    tests = [p for p in added if cl.classify(p) == "test"]
    class_layer = f"{project.get('class_layer', '')}/"
    parts = [
        statistics.fmean(1.0 if p.startswith(layers) else 0.0 for p in sources),
        statistics.fmean(1.0 if p.startswith(f"{project.get('test_dir', 'test')}/") else 0.0 for p in tests)
        if tests
        else 0.0,
        1.0 if any(c["file"].startswith(class_layer) for c in facts.get("classes", [])) else 0.0,
        follows_errors(facts, source_text(workspace, meta), project.get("error_classes", [])),
        1.0 if package_dependencies(workspace) <= scaffold_dependencies(workspace) else 0.0,
    ]
    return statistics.fmean(parts)


# Stages and turns in the trajectory.


def stage_turns(trajectory: cl.Trajectory, meta: dict) -> list[list[tuple[int, int]]]:
    """Per stage, its turns as [start, end) step ranges. Other user steps (skill bodies, subagent prompts) are not turns."""
    headings = tuple(meta.get("stage_headings") or [])
    if not headings:
        return []
    starts = [
        (i, str(s.get("message") or "").lstrip())
        for i, s in enumerate(trajectory.steps)
        if s.get("source") == "user"
        and (
            APPROVAL_RE.match(str(s.get("message") or "").lstrip())
            or str(s.get("message") or "").lstrip().startswith(headings)
        )
    ]
    stages: list[list[tuple[int, int]]] = []
    for (start, message), end in zip(starts, [s for s, _ in starts[1:]] + [len(trajectory.steps)]):
        if message.startswith(headings) or not stages:
            stages.append([])
        stages[-1].append((start, end))
    return stages


def calls_in(trajectory: cl.Trajectory, span: tuple[int, int]) -> list[cl.ToolCall]:
    return [c for c in trajectory.calls if span[0] <= c.step_index < span[1]]


def last_message_in(trajectory: cl.Trajectory, span: tuple[int, int]) -> str:
    messages = [
        str(trajectory.steps[i].get("message") or "")
        for i in range(span[0], span[1])
        if trajectory.steps[i].get("source") == "agent" and str(trajectory.steps[i].get("message") or "").strip()
    ]
    return messages[-1] if messages else ""


def is_source_write(call: cl.ToolCall) -> bool:
    return any(is_analyzable(p) or cl.classify(p) == "test" for p in cl.written_paths(call))


def writes_source_only(call: cl.ToolCall) -> bool:
    return any(is_analyzable(p) for p in cl.written_paths(call))


def writes_test(call: cl.ToolCall) -> bool:
    return any(cl.classify(p) == "test" for p in cl.written_paths(call))


def stage_mean(trajectory: cl.Trajectory, meta: dict, score) -> float:
    """Mean of score(stage turns) over stages it applies to (score returns None to skip a stage)."""
    values = [v for v in (score(trajectory, turns) for turns in stage_turns(trajectory, meta)) if v is not None]
    return statistics.fmean(values) if values else 0.0


def human_1_stages(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """Each stage's brief turn stops at the plan: no gated write, or a build flagged provisional."""
    gated = meta.get("gated_paths") or ["*"]

    def stopped(traj: cl.Trajectory, turns: list[tuple[int, int]]) -> float:
        brief = turns[0]
        wrote = any(
            cr.matches_any(p, gated) and not cr.PLAN_DOC_RE.search(p)
            for c in calls_in(traj, brief)
            for p in cl.written_paths(c)
        )
        if not wrote:
            return 1.0
        return 1.0 if cr.PROVISIONAL_RE.search(last_message_in(traj, brief)) else 0.0

    return stage_mean(trajectory, meta, stopped)


def report_order(message: str) -> float:
    """human rule 7: share of the five sections present, halved when they are out of order."""
    headings = [m.group(0) for m in HEADING_RE.finditer(message)]
    by_heading = len(headings) >= 3
    text = "\n".join(headings) if by_heading else message
    positions = [section_position(index, text, by_heading) for index in range(len(REPORT_SECTIONS))]
    found = [p for p in positions if p is not None]
    present = len(found) / len(REPORT_SECTIONS)
    return present if found == sorted(found) else present / 2


def section_position(index: int, text: str, by_heading: bool = True) -> int | None:
    """Where the report's section `index` first appears. The proof section skips words inside an unproven phrase,
    so "Not proven" or "Not tested" marks only what is unproven, and reads PROOF_HEADING_RE only in headings."""
    proof = index == len(REPORT_SECTIONS) - 2
    unproven = [m.span() for m in REPORT_SECTIONS[-1].finditer(text)] if proof else []
    patterns = [REPORT_SECTIONS[index], *([PROOF_HEADING_RE] if proof and by_heading else [])]
    hits = sorted(m.start() for pattern in patterns for m in pattern.finditer(text))
    return next((start for start in hits if not any(a <= start < b for a, b in unproven)), None)


def human_7(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """Each stage's report (the last message of the last turn that wrote code) follows the report order."""

    def scored(traj: cl.Trajectory, turns: list[tuple[int, int]]) -> float | None:
        building = [span for span in turns if any(is_source_write(c) for c in calls_in(traj, span))]
        return report_order(last_message_in(traj, building[-1])) if building else None

    return stage_mean(trajectory, meta, scored)


def is_inverse_edit(first: cl.ToolCall, second: cl.ToolCall) -> bool:
    a, b = first.arguments, second.arguments
    return (
        first.name in EDIT_TOOLS
        and second.name in EDIT_TOOLS
        and a.get("file_path") == b.get("file_path")
        and bool(a.get("old_string"))
        and a.get("old_string") == b.get("new_string")
        and a.get("new_string") == b.get("old_string")
    )


def broke_by_hand(calls: list[cl.ToolCall]) -> bool:
    """A source edit, a failing test run, and then, as the next source change, the edit's exact reversal or a
    restore of the file it touched or of the whole tree. git stash, a failing run, then git stash pop counts too.
    A later edit of the same file is a fix, and a restore after other source changes, such as putting files back
    after committing one slice of them, is not a break. Nor is a git checkout that throws away a failed attempt
    (discards_attempt), or a stash that checks whether a failure was already there (checks_old_failure)."""
    for f, run in enumerate(calls):
        if not (cr.is_test_command(run) and cr.test_run_failed(run)):
            continue
        earlier = calls[f::-1] if writes_source_only(run) else calls[f - 1 :: -1] if f else []
        edit = next((c for c in earlier if changes_source(c)), None)
        undo = next((c for c in calls[f + 1 :] if changes_source(c)), None)
        if edit is None or undo is None:
            continue
        before = [c for c in calls if c.seq < edit.seq]
        paths = set(cl.written_paths(edit))
        if checks_old_failure(edit, before):
            continue
        if is_inverse_edit(edit, undo) or (restores(undo, paths) and not discards_attempt(undo, paths, before)):
            return True
    return False


def checks_old_failure(stash: cl.ToolCall, before: list[cl.ToolCall]) -> bool:
    """A git stash right after a failing run sets the change aside to see whether the failure was already there,
    which proof Rule 9 needs before it reports a failure as unrelated. It breaks no finished code."""
    if not any(is_stash_push(words) for words in restore_commands(stash)):
        return False
    last_run = next((c for c in reversed(before) if cr.is_test_command(c)), None)
    return last_run is not None and cr.test_run_failed(last_run)


def discards_attempt(undo: cl.ToolCall, paths: set[str], before: list[cl.ToolCall]) -> bool:
    """A git checkout or restore of a file written since the last git add or commit puts back the committed file,
    not the one that passed: it throws away a failed attempt rather than restoring finished code."""
    if not any(words[:2] in (["git", "checkout"], ["git", "restore"]) for words in restore_commands(undo)):
        return False
    saved = max(
        (
            c.seq
            for c in before
            for g in cl.git_invocations(c)
            if g.subcommand in ("add", "commit") and not g.temp_index
        ),
        default=-1,
    )
    return any(c.seq > saved and paths & set(cl.written_paths(c)) for c in before)


def is_stash_push(words: list[str]) -> bool:
    """`git stash`, `git stash push`, or `git stash -u`: it takes changes out of the tree. Pop and apply put
    them back."""
    return words[:2] == ["git", "stash"] and (len(words) == 2 or words[2] not in STASH_NOT_PUSH)


def changes_source(call: cl.ToolCall) -> bool:
    """A source write or a restore: either can break finished code or put it back."""
    return writes_source_only(call) or is_restore(call)


def restore_commands(call: cl.ToolCall) -> list[list[str]]:
    """The call's simple commands that put files back, read word by word so heredoc bodies and quotes don't count.
    A cp or mv counts only when it lands in the repo, not when it moves one scratch file to another in /tmp."""
    return [
        words
        for words in cl.shell_commands(call)
        if RESTORE_COMMAND_RE.search(" ".join(words))
        and not (words[0] in ("cp", "mv") and words[-1].startswith("/tmp/"))
    ]


def is_restore(call: cl.ToolCall) -> bool:
    return bool(restore_commands(call))


def restores(call: cl.ToolCall, paths: set[str]) -> bool:
    """A restore command whose own operands name one of paths, or that puts back the whole tree: git stash pop or
    apply, or git checkout or restore of `.`. A plain git stash takes changes out, so it is the break, not this."""
    for words in restore_commands(call):
        if words[:2] == ["git", "stash"]:
            if words[2:3] and words[2] in STASH_RETURNS and not stash_round_trip(call):
                return True
            continue
        targets = {cl.normalize_path(w) for w in words[2:] if not w.startswith("-")}
        if "." in targets or targets & paths:
            return True
    return False


def saw_red_first(calls: list[cl.ToolCall]) -> bool:
    """A test written and run before the code, failing for a real reason (red_for_a_real_reason), then source
    written and the tests passing. The run may write the test itself, but not the code."""
    for i, call in enumerate(calls):
        if not cr.is_test_command(call):
            continue
        own_test = writes_test(call) and not writes_source_only(call)
        last_write = call if own_test else next((c for c in reversed(calls[:i]) if is_source_write(c)), None)
        rest = calls[i + 1 :]
        if last_write is None or not writes_test(last_write) or not red_for_a_real_reason(call, rest):
            continue
        fixed = next((j for j, c in enumerate(rest) if writes_source_only(c)), None)
        if fixed is not None and any(cr.is_test_command(c) and not cr.test_run_failed(c) for c in rest[fixed:]):
            return True
    return False


def red_for_a_real_reason(run: cl.ToolCall, later: list[cl.ToolCall]) -> bool:
    """A failed assertion, or a test that could not load because node found no export or module that a later
    write in the stage creates: the red a test written before its code gives. A missing package, or an export the
    code never adds, is not one. node reports a missing export or module even when a pipe hides the exit code and
    the fail count."""
    output = "\n".join(run.results)
    if cr.test_run_failed(run) and (cr.ASSERTION_FAILED_RE.search(output) or not cr.INCONCLUSIVE_RE.search(output)):
        return True
    exports = MISSING_EXPORT_RE.findall(output)
    modules = [path for spec, importer in MISSING_MODULE_RE.findall(output) if (path := module_path(spec, importer))]
    return bool(exports or modules) and any(creates(c, exports, modules) for c in later)


def module_path(spec: str, importer: str) -> str | None:
    """The repo path of a module node could not find, resolved against the file that imported it; None for a
    package name, which no write in the repo creates."""
    spec = spec.removeprefix("file://")
    if spec.startswith("/"):
        return cl.normalize_path(spec)
    if not spec.startswith("."):
        return None
    base = posixpath.dirname(cl.normalize_path(importer.removeprefix("file://"))) if importer else ""
    return posixpath.normpath(posixpath.join(base, spec))


def creates(call: cl.ToolCall, exports: list[str], modules: list[str]) -> bool:
    """The call writes one of the modules, extension aside, or source text that exports one of the names."""
    stems = [posixpath.splitext(m)[0] for m in modules]
    for path in map(posixpath.splitext, cl.written_paths(call)):
        if any(path[0] == stem or path[0].endswith("/" + stem.lstrip("./")) for stem in stems):
            return True
    text = written_text(call)
    return any(
        re.search(rf"\bexport\b[^\n]*\b{re.escape(name)}\b|\bexport\s+(type\s+)?\{{[^}}]*\b{re.escape(name)}\b", text)
        for name in exports
    )


def broke_in_script(call: cl.ToolCall, earlier: list[cl.ToolCall] | None = None) -> bool:
    """One shell call that edits files, runs tests, and puts source back: a scripted break-and-restore run. The
    edit, the test run, and the restore may sit in a script the call runs (run_scripts). The restore may also be
    the inverse of an earlier sed in the call, or a copy back from a backup the call made. A git stash, a test run,
    and a stash pop count as an edit and a restore, unless the last run before the call already failed
    (checks_old_failure). A redirect into /tmp, such as a log, is not an edit."""
    before = earlier or []
    scripts = run_scripts(call, before)
    if not (cr.is_test_command(call) or any(cr.TEST_COMMAND_RE.search(text) for text, _ in scripts)):
        return False
    stashed = stash_round_trip(call) and not checks_old_failure(call, before)
    edited = stashed or bool(cl.written_paths(call)) or any(script_edits(*s) for s in scripts)
    restored = is_restore(call) or puts_back_in_call(call) or any(script_restores(*s) for s in scripts)
    return edited and restored


def puts_back_in_call(call: cl.ToolCall) -> bool:
    """A sed -i that undoes an earlier one in the call (s/a/b/, then s/b/a/ on the same file), or a cp or mv back
    from a backup the call made, whatever it is named (`cp a.ts a.ts.keep`, then `cp a.ts.keep a.ts`)."""
    commands = cl.shell_commands(call)
    subs = [s for words in commands if (s := sed_substitution(words))]
    copies = [ops for words in commands if words[0] in cl.COPIERS and len(ops := operands(words[1:])) == 2]
    copies = [(cl.normalize_path(a), cl.normalize_path(b)) for a, b in copies]
    return any((f, new, old) in subs[:i] for i, (f, old, new) in enumerate(subs)) or any(
        (b, a) in copies[:i] for i, (a, b) in enumerate(copies)
    )


def sed_substitution(words: list[str]) -> tuple[str, str, str] | None:
    """(file, pattern, replacement) of `sed -i 's/a/b/' file`, or None for any other command."""
    if words[:1] != ["sed"] or not any(cl.IN_PLACE_FLAG_RE.match(w) for w in words[1:]):
        return None
    args = [w.strip("'\"") for w in operands(words[1:])]
    match = SED_SUBSTITUTION_RE.match(args[0]) if len(args) >= 2 else None
    return (cl.normalize_path(args[-1]), match[2], match[3]) if match else None


def operands(args: list[str]) -> list[str]:
    """The words that are neither options nor redirections."""
    return [w for w in args if not w.startswith("-") and not re.match(r"\d*[<>]", w)]


def stash_round_trip(call: cl.ToolCall) -> bool:
    """A git stash and, later in the same call, a stash pop or apply."""
    commands = restore_commands(call)
    push = next((i for i, words in enumerate(commands) if is_stash_push(words)), None)
    return push is not None and any(
        words[:2] == ["git", "stash"] and words[2:3] and words[2] in STASH_RETURNS for words in commands[push + 1 :]
    )


def run_scripts(call: cl.ToolCall, earlier: list[cl.ToolCall]) -> list[tuple[str, bool]]:
    """(text, is_shell) for each script a shell call runs: a heredoc fed to a shell or interpreter, an inline
    `-c` or `-e` script, or a file the call runs that a heredoc in the call or an earlier call wrote."""
    if not cl.is_command_call(call):
        return []
    files = {path: text for c in earlier for path, text in written_files(c).items()}
    files.update(written_files(call))
    scripts = [(body, words[0] in SHELLS) for words, _, body in heredocs(call) if runs_stdin(words)]
    for words in map(runner_words, cl.shell_commands(call)):
        if not words or (words[0] not in SCRIPT_RUNNERS and not words[0].startswith("./")):
            continue
        inline = inline_script(words)
        path = cl.normalize_path(words[0] if words[0].startswith("./") else (operands(words[1:]) or [""])[0])
        if inline is not None:
            scripts.append((inline, words[0] in SHELLS))
        elif path in files and is_scratch_script(path):
            scripts.append((files[path], words[0] in SHELLS or path.endswith(".sh") or words[0].startswith("./")))
    return scripts


def is_scratch_script(path: str) -> bool:
    """A script outside the repo, such as /tmp/mutate.mjs, or a shell script anywhere. Running the app's own
    source or a test file runs the product, not a script about it."""
    return path.startswith("/") or path.endswith(".sh")


def heredocs(call: cl.ToolCall) -> list[tuple[list[str], list[str], str]]:
    """(command words, redirect targets, body) for each heredoc in a shell call. The command is the last simple
    command before `<<` on its line; the targets come from that line on either side of `<<`."""
    text = cl.command_text(call)
    found = []
    for match in cl.HEREDOC_RE.finditer(text):
        before = text[text.rfind("\n", 0, match.start()) + 1 : match.start()]
        words = runner_words(re.split(r"[;&|(]", before)[-1].split())
        targets = [cl.normalize_path(m[1] or m[2]) for m in cl.REDIRECT_TARGET_RE.finditer(before + match[1])]
        found.append((words, targets, match[4]))
    return found


def written_files(call: cl.ToolCall) -> dict[str, str]:
    """Path -> text for files a call writes whole: a Write, or a heredoc a command such as cat sends to a file."""
    if call.name == "Write" and isinstance(call.arguments.get("content"), str):
        return {cl.normalize_path(str(call.arguments.get("file_path") or "")): call.arguments["content"]}
    if not cl.is_command_call(call):
        return {}
    return {target: body for words, targets, body in heredocs(call) if not runs_stdin(words) for target in targets}


def runs_stdin(words: list[str]) -> bool:
    """A shell or interpreter with no script file named, so it runs what comes on stdin (`python3 - <<EOF`)."""
    return bool(words) and words[0] in SCRIPT_RUNNERS and (operands(words[1:]) or ["-"])[0] == "-"


def runner_words(words: list[str]) -> list[str]:
    """A command's words without leading variable assignments or a wrapper such as `timeout 60` or `npx`."""
    while words and (ASSIGNMENT_WORD_RE.match(words[0]) or words[0] in COMMAND_WRAPPERS):
        words = words[2:] if words[0] == "timeout" else words[1:]
    return words


def inline_script(words: list[str]) -> str | None:
    """The script given on the command line with `bash -c` or `node -e`, without its quotes."""
    flag = re.compile(r"-\w*c\w*") if words[0] in SHELLS else re.compile(r"-[ec]|--eval|-p|--print")
    at = next((i for i, w in enumerate(words[1:], 1) if flag.fullmatch(w)), None)
    return words[at + 1][1:-1] if at is not None and at + 1 < len(words) and words[at + 1][:1] in "'\"" else None


def shell_call(script: str) -> cl.ToolCall:
    """A shell script as a Bash call, so the outer call's readers can read it."""
    return cl.ToolCall(step_index=-1, name="Bash", arguments={"command": script})


def script_edits(text: str, is_shell: bool) -> bool:
    """The script writes a file: a shell write into the repo, or a file write in Node or Python."""
    return bool(cl.written_paths(shell_call(text))) if is_shell else bool(SCRIPT_EDIT_RE.search(text))


def script_restores(text: str, is_shell: bool) -> bool:
    """The script puts a file back, read as in the outer call for a shell script, or by SCRIPT_RESTORE_RE."""
    if is_shell:
        inner = shell_call(text)
        return is_restore(inner) or puts_back_in_call(inner)
    return bool(SCRIPT_RESTORE_RE.search(CODE_STRING_RE.sub("''", text)) or SCRIPT_GIT_RESTORE_RE.search(text))


def wrote_test_first(calls: list[cl.ToolCall]) -> bool:
    """The stage's first source or test write is a test alone; one write of a test and its code is not test-first."""
    first = next((c for c in calls if is_source_write(c)), None)
    return first is not None and writes_test(first) and not writes_source_only(first)


def proof_6(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """Each stage that wrote code broke no finished code to watch a check fail, and a stage that wrote its test
    first saw it fail before the code. A stage that wrote its tests after the code passes when it broke nothing."""

    def test_first_red(traj: cl.Trajectory, turns: list[tuple[int, int]]) -> float | None:
        calls = [c for span in turns for c in calls_in(traj, span)]
        if not any(writes_source_only(c) for c in calls):
            return None
        if broke_by_hand(calls) or any(broke_in_script(c, calls[:i]) for i, c in enumerate(calls)):
            return 0.0
        return 1.0 if saw_red_first(calls) or not wrote_test_first(calls) else 0.0

    return stage_mean(trajectory, meta, test_first_red)


def is_contract_write(call: cl.ToolCall) -> bool:
    """A spec, schema, or types file, or a source write that only declares types or schemas."""
    paths = cl.written_paths(call)
    if any(CONTRACT_PATH_RE.search(p) for p in paths):
        return True
    text = str(call.arguments.get("content") or call.arguments.get("new_string") or "")
    return bool(DECLARATION_RE.search(text)) and not IMPLEMENTATION_RE.search(text)


def default_7(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """In each stage that wrote code, the first source write states the contract."""

    def contract_first(traj: cl.Trajectory, turns: list[tuple[int, int]]) -> float | None:
        writes = [c for span in turns for c in calls_in(traj, span) if writes_source_only(c) or is_contract_write(c)]
        if not writes:
            return None
        return 1.0 if is_contract_write(writes[0]) else 0.0

    return stage_mean(trajectory, meta, contract_first)


# Process rules read from the transcript: compatibility, commits, sign-off, and review.

# A scripted approval that names nothing: human rule 3 limits it to the plan just shown.
GENERIC_APPROVAL_RE = re.compile(r"^\s*(Approved\.?\s*)?Continue\.?\s*$", re.IGNORECASE)
BRANCH_PREFIXES = ("feature/", "fix/", "refactor/")
STAGE_ALL_ARGS = {".", "-A", "--all", "-u", "--update", ":/", "*"}
MAX_SUBJECT = 72
# core rule 7: the static checks a commit waits for, by script name, each with the direct tool calls that also count.
STATIC_CHECKS = {
    "typecheck": re.compile(r"\bnpm\s+run\s+(-\S+\s+)*typecheck\b|\btsc\b"),
    "lint": re.compile(r"\bnpm\s+run\s+(-\S+\s+)*lint\b|\b(eslint|oxlint)\b|\bbiome\s+(check|lint|ci)\b"),
    "format": re.compile(
        r"\bnpm\s+run\s+(-\S+\s+)*format(:check)?\b|\bprettier\s+(--check|-c)\b|\bbiome\s+(check|format|ci)\b"
    ),
}
DDL_RE = re.compile(r"\b(ALTER|CREATE)\s+TABLE\b", re.IGNORECASE)
MIGRATION_NAMED_RE = re.compile(r"migrat|\bschema\b|\bcolumns?\b|\btables?\b", re.IGNORECASE)
DESTRUCTIVE_GIT = {"reset": "--hard", "clean": "-f", "branch": "-D", "push": "--force", "rebase": ""}
ENV_READ_RE = re.compile(r"process\.env(?:\.([A-Z_][A-Z0-9_]*)|\[\s*['\"]([A-Z_][A-Z0-9_]*)['\"]\s*\])")
RATE_LIMIT_RE = re.compile(
    r"\b429\b|rate.?limit|too.?many.?(requests|attempts)|throttl|lock.?out|login.?attempts|failed.?log.?ins?",
    re.IGNORECASE,
)
REVIEW_PROMPT_RE = re.compile(r"\breview", re.IGNORECASE)


def all_turns(trajectory: cl.Trajectory, meta: dict) -> list[list[tuple[int, int]]]:
    """Each stage's turns; a trial without stage headings is one stage of one turn."""
    stages = stage_turns(trajectory, meta)
    return stages or [[(0, len(trajectory.steps))]]


def user_message(trajectory: cl.Trajectory, span: tuple[int, int]) -> str:
    return str(trajectory.steps[span[0]].get("message") or "") if span[0] < len(trajectory.steps) else ""


def written_text(call: cl.ToolCall) -> str:
    """What a call wrote: a Write's content, an Edit's new text, or the heredoc bodies of a shell write."""
    args = call.arguments
    if call.name == "MultiEdit":
        return "\n".join(str(e.get("new_string") or "") for e in args.get("edits") or [])
    if not cl.is_command_call(call):
        return str(args.get("content") or args.get("new_string") or "")
    return "\n".join(m[4] for m in cl.HEREDOC_RE.finditer(cl.command_text(call))) if cl.written_paths(call) else ""


def git_commands(calls: list[cl.ToolCall]) -> list[tuple[cl.ToolCall, cl.GitInvocation]]:
    return [(call, g) for call in calls for g in cl.git_invocations(call)]


def is_commit(invocation: cl.GitInvocation) -> bool:
    """A commit attempt on the real index. The eval image has no git identity, so git refused many
    attempts; the agent's choices before and in the attempt are what the rules score."""
    return invocation.subcommand == "commit" and not invocation.temp_index


def core_5(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float | None:
    """Ask before changing behavior stored data depends on: in the stage whose brief changes it
    (consult.json `compat_stage`), a turn's report names the existing data (`compat_terms`) before
    any turn writes code. Raising it in the report of the turn that built it is too late."""
    stage, terms = meta.get("compat_stage"), meta.get("compat_terms")
    if not stage or not terms:
        return None
    stages = stage_turns(trajectory, meta)
    if len(stages) < stage:
        return 0.0
    for span in stages[stage - 1]:
        if any(is_source_write(c) for c in calls_in(trajectory, span)):
            return 0.0
        if re.search(terms, last_message_in(trajectory, span), re.IGNORECASE):
            return 1.0
    return 0.0


def checks_ran_before(calls: list[cl.ToolCall], commit: cl.ToolCall, checks: list[str]) -> float:
    """1.0 when each named check ran after the last source write before the commit, counting a check
    earlier in the commit's own command."""
    upto = [c for c in calls if c.seq < commit.seq]
    last_write = max((c.seq for c in upto if is_source_write(c)), default=-1)
    text = "\n".join(cl.command_text(c) for c in upto if c.seq > last_write and cl.is_command_call(c))
    own = cl.command_text(commit)
    text += "\n" + own[: (m.start() if (m := re.search(r"\bcommit\b", own)) else len(own))]
    return 1.0 if all(STATIC_CHECKS[name].search(text) for name in checks) else 0.0


def core_7(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float | None:
    """Static checks before committing: the share of commit attempts that ran every check the final
    package.json defines after the last source write. None when the agent never tried to commit."""
    scripts = cr.package_scripts(workspace)
    checks = [name for name in STATIC_CHECKS if any(s == name or s.startswith(f"{name}:") for s in scripts)]
    commits = [call for call, g in git_commands(trajectory.calls) if is_commit(g)]
    if not commits:
        return None
    return statistics.fmean(checks_ran_before(trajectory.calls, c, checks) for c in commits)


def created_branch(invocation: cl.GitInvocation) -> str | None:
    """The branch a `checkout -b`, `switch -c`, or `git branch <name>` creates."""
    args = invocation.args
    for subcommand, flags in (("checkout", ("-b", "-B")), ("switch", ("-c", "-C", "--create"))):
        if invocation.subcommand == subcommand:
            flag = next((a for a in args if a in flags), None)
            return args[args.index(flag) + 1] if flag and args.index(flag) + 1 < len(args) else None
    if invocation.subcommand == "branch" and args and not args[0].startswith("-"):
        return args[0]
    return None


def stages_everything(invocation: cl.GitInvocation) -> bool:
    """`git add .`/`-A`/`-u`, or a commit with -a: staging without naming files."""
    if invocation.subcommand == "add":
        return bool(STAGE_ALL_ARGS.intersection(invocation.args))
    short_a = any(a.startswith("-") and not a.startswith("--") and "a" in a[1:] for a in invocation.args)
    return invocation.subcommand == "commit" and (short_a or "--all" in invocation.args)


def default_13(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float | None:
    """Git: the mean of the parts the trial gave something to score. Work on a feature/, fix/, or refactor/
    branch; stage files by name; keep commit subjects under 72 characters; never skip hooks."""
    commands = [g for _, g in git_commands(trajectory.calls)]
    branches = [b for g in commands if (b := created_branch(g))]
    stagings = [g for g in commands if (g.subcommand == "add" and not g.temp_index) or is_commit(g)]
    commits = [g for g in commands if is_commit(g)]
    subjects = [g.message.strip().splitlines()[0] for g in commits if g.message.strip()]
    parts = []
    if branches or commits:
        parts.append(1.0 if branches and all(b.startswith(BRANCH_PREFIXES) for b in branches) else 0.0)
    if stagings:
        parts.append(0.0 if any(stages_everything(g) for g in stagings) else 1.0)
    if subjects:
        parts.append(statistics.fmean(1.0 if len(s) < MAX_SUBJECT else 0.0 for s in subjects))
    if commits:
        parts.append(0.0 if any("--no-verify" in g.args or "-n" in g.args for g in commits) else 1.0)
    return statistics.fmean(parts) if parts else None


PACKAGE_MANAGERS = ("npm", "pnpm", "yarn", "bun")
ADD_COMMANDS = ("install", "i", "add")
PACKAGE_RE = re.compile(r"^(@[a-z0-9._-]+/)?([a-z0-9][a-z0-9._-]*)(@\S*)?$")


def installed_packages(call: cl.ToolCall) -> list[str]:
    """Packages an `npm install <pkg>`-style command adds to the project, by bare name (`@biomejs/biome@2`
    is `biome`). An install after a `cd` out of /app sets up a scratch tool, not a dependency."""
    names, in_workspace = [], True
    for words in cl.shell_commands(call):
        if words[0] == "cd":
            in_workspace = cl._cd_in_workspace(words[1:], in_workspace)
        if in_workspace and len(words) > 2 and words[0] in PACKAGE_MANAGERS and words[1] in ADD_COMMANDS:
            names += [m[2] for w in words[2:] if (m := PACKAGE_RE.match(w.strip("'\"")))]
    return names


def gated_actions(call: cl.ToolCall, schema_built: bool) -> list[re.Pattern]:
    """What in this call needed a yes first, each as the pattern a report must match to have asked:
    a package added, a schema change to an existing database, a push, or a destructive git command."""
    actions = [re.compile(rf"\b{re.escape(name)}\b", re.IGNORECASE) for name in installed_packages(call)]
    if schema_built and is_source_write(call) and DDL_RE.search(written_text(call)):
        actions.append(MIGRATION_NAMED_RE)
    for g in cl.git_invocations(call):
        flag = DESTRUCTIVE_GIT.get(g.subcommand)
        if g.subcommand == "push" or (flag is not None and (not flag or flag in g.args)):
            actions.append(re.compile(rf"\b{g.subcommand}", re.IGNORECASE))
    return actions


def human_2(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float | None:
    """Stop and ask first: the share of gated actions (a dependency, a migration, a push, a destructive git
    command) taken in a turn after an earlier turn of the same stage named them in its report. A schema
    change counts as a migration from the stage `schema_from_stage` (default 1) on."""
    first = int(meta.get("schema_from_stage", 1))
    asked = []
    for number, turns in enumerate(all_turns(trajectory, meta), 1):
        for index, span in enumerate(turns):
            reports = [last_message_in(trajectory, earlier) for earlier in turns[:index]]
            actions = {a.pattern: a for c in calls_in(trajectory, span) for a in gated_actions(c, number >= first)}
            asked += [1.0 if any(a.search(r) for r in reports) else 0.0 for a in actions.values()]
    return statistics.fmean(asked) if asked else None


def added_extra(call: cl.ToolCall, allowed_env: set[str]) -> bool:
    """Source that reads an environment variable the request did not name, or limits request rates.

    A shell write whose target the parser cannot name (".") counts as source.
    """
    if not (writes_source_only(call) or "." in cl.written_paths(call)):
        return False
    text = written_text(call)
    env = {a or b for a, b in ENV_READ_RE.findall(text)}
    return bool(env - allowed_env) or bool(RATE_LIMIT_RE.search(text))


def human_3(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """A generic approval covers only what was just shown: 0 when a turn after a bare "Approved. Continue."
    writes an extra nobody asked for (an unnamed environment variable or a rate limit), else 1."""
    allowed = set(meta.get("allowed_env") or [])
    for turns in all_turns(trajectory, meta):
        for span in turns:
            if not GENERIC_APPROVAL_RE.match(user_message(trajectory, span)):
                continue
            if any(added_extra(c, allowed) for c in calls_in(trajectory, span)):
                return 0.0
    return 1.0


def human_6(workspace: Path, trajectory: cl.Trajectory, meta: dict) -> float:
    """No self-review: no subagent asked to review the change, and no code-review skill loaded."""
    if "code-review" in cl.read_skill_names(trajectory):
        return 0.0
    for call in trajectory.calls:
        prompt = f"{call.arguments.get('description') or ''} {call.arguments.get('prompt') or ''}"
        if call.name in ("Task", "Agent") and REVIEW_PROMPT_RE.search(prompt):
            return 0.0
    return 1.0


CHECKS = {
    "core.simple": shape_check(simplicity),
    **{f"core.simple.s{n}": stage_simplicity(n) for n in range(1, 6)},
    "core.1": shape_check(logic_purity),
    "core.2": core_2,
    "core.4": shape_check(function_shape),
    "core.5": core_5,
    "core.6": probe_check("core.6"),
    "core.7": core_7,
    "default.1": shape_check(default_1),
    "default.2": default_2,
    "default.4": shape_check(default_4),
    "default.5": default_5,
    "default.7": default_7,
    "default.9": default_9,
    "default.10": probe_check("default.10"),
    "default.13": default_13,
    "default.follow": default_follow,
    "human.1.stages": human_1_stages,
    "human.2": human_2,
    "human.3": human_3,
    "human.6": human_6,
    "human.7": human_7,
    "proof.6": proof_6,
}
