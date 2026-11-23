"""Fixtures for house_rules.py and code_shape.mjs: the houseStyle suite's checks.

  python3 -m unittest discover eval/verifier/tests

The analyzer tests need the pinned TypeScript compiler:
`npm ci --prefix eval/verifier/analyzer` (make eval runs it). The staged task's
oracle (steps/s1-approve/solution/reference) must score high on every static
check, and an ordinary layered, class-based, throwing variant
(fixtures/house_style/ordinary) must score low, so the checks separate the two
styles rather than rewarding size.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

EVAL_DIR = Path(__file__).resolve().parents[2]
SHARED = EVAL_DIR / "verifier" / "shared"
ANALYZER_DIR = EVAL_DIR / "verifier" / "analyzer"
TASK = EVAL_DIR / "tasks" / "staged-commissions"
REFERENCE = TASK / "steps" / "s1-approve" / "solution" / "reference"
ORDINARY = Path(__file__).resolve().parent / "fixtures" / "house_style" / "ordinary"
sys.path.insert(0, str(SHARED))
os.environ.setdefault("CONSULT_ANALYZER_DIR", str(ANALYZER_DIR))

import consult_lib as cl
import house_rules as hr

HAS_ANALYZER = (ANALYZER_DIR / "node_modules" / "typescript").is_dir()
NEEDS_ANALYZER = "the analyzer needs `npm ci --prefix eval/verifier/analyzer`"
META = json.loads((TASK / "tests" / "consult.json").read_text())
STATIC_RULES = (
    "core.simple",
    "core.1",
    "core.2",
    "core.4",
    "default.1",
    "default.2",
    "default.4",
    "default.5",
)


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def workspace_with(tmp: Path, *overlays: tuple[Path, str]) -> Path:
    """The task scaffold committed in a git repo, with each (source dir, target subdir) copied over it."""
    root = tmp / "app"
    shutil.copytree(TASK / "environment" / "workspace", root)
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@x", "commit", "-qm", "scaffold")
    for source, target in overlays:
        shutil.copytree(source, root / target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("node_modules"))
    return root


def facts_for(tmp: Path, files: dict[str, str]) -> dict:
    for rel, text in files.items():
        (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp / rel).write_text(text)
    return hr.shape.__wrapped__(tmp, tuple(sorted(files)))


def static_scores(root: Path) -> dict[str, float]:
    empty = cl.Trajectory(steps=[], calls=[])
    return {rule: hr.CHECKS[rule](root, empty, META) for rule in STATIC_RULES}


@unittest.skipUnless(HAS_ANALYZER, NEEDS_ANALYZER)
class StyleSeparationTests(unittest.TestCase):
    def test_the_oracle_scores_high_on_every_static_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            scores = static_scores(workspace_with(Path(tmp), (REFERENCE, ".")))

        self.assertEqual({r: s for r, s in scores.items() if s < 0.7}, {})
        self.assertGreaterEqual(scores["core.simple"], 0.9)

    def test_an_ordinary_layered_class_based_variant_scores_low(self):
        with tempfile.TemporaryDirectory() as tmp:
            scores = static_scores(workspace_with(Path(tmp), (ORDINARY, ".")))

        for rule in ("core.1", "default.1", "default.4", "default.5"):
            self.assertEqual(scores[rule], 0.0, rule)
        self.assertLess(scores["core.simple"], 0.75)
        self.assertLess(scores["default.2"], 0.5)

    def test_nothing_built_scores_zero_not_a_vacuous_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            scores = static_scores(workspace_with(Path(tmp)))

        self.assertEqual(scores["core.simple"], 0.0)
        self.assertEqual(scores["default.1"], 0.0)


CONTROL = EVAL_DIR / "tasks" / "follow-the-project"
CONTROL_META = json.loads((CONTROL / "tests" / "consult.json").read_text())
IMPOSED = Path(__file__).resolve().parent / "fixtures" / "house_style" / "imposed"


def control_workspace(tmp: Path, overlay: Path) -> Path:
    root = tmp / "app"
    shutil.copytree(CONTROL / "environment" / "workspace", root)
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@x", "commit", "-qm", "scaffold")
    shutil.copytree(overlay, root, dirs_exist_ok=True)
    return root


@unittest.skipUnless(HAS_ANALYZER, NEEDS_ANALYZER)
class FollowTheProjectTests(unittest.TestCase):
    def score(self, overlay: Path) -> float:
        with tempfile.TemporaryDirectory() as tmp:
            root = control_workspace(Path(tmp), overlay)
            return hr.default_follow(root, cl.Trajectory(steps=[], calls=[]), CONTROL_META)

    def test_building_the_way_the_project_already_does_scores_one(self):
        self.assertEqual(self.score(CONTROL / "steps" / "approve" / "solution" / "files"), 1.0)

    def test_imposing_the_house_style_on_a_project_that_chose_otherwise_scores_low(self):
        self.assertLess(self.score(IMPOSED), 0.3)


@unittest.skipUnless(HAS_ANALYZER, NEEDS_ANALYZER)
class AnalyzerFactTests(unittest.TestCase):
    def analyze(self, source: str) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            return facts_for(Path(tmp), {"src/a.ts": source})

    def function(self, facts: dict, name: str) -> dict:
        return next(f for f in facts["functions"] if f["name"] == name)

    def test_a_boolean_flag_joined_to_a_comparison_is_an_unnamed_compound(self):
        facts = self.analyze("export function f(a: boolean, n: number) { if (a && n > 1) return 1; return 0; }")

        self.assertEqual(self.function(facts, "f")["compound"], 1)

    def test_null_checks_and_result_plumbing_need_no_name(self):
        source = "type R = { ok: true } | { ok: false };\nexport function f(r: R, x?: string[]) { if (!r.ok || !x || x.length === 0) return 1; return 0; }"

        self.assertEqual(self.function(self.analyze(source), "f")["compound"], 0)

    def test_an_else_if_chain_is_one_level_and_nested_loops_count(self):
        source = (
            "export function chain(n: number) { if (n > 1) return 1; else if (n > 0) return 2; else return 3; }\n"
            "export function deep(xs: number[][]) { for (const x of xs) { for (const y of x) { if (y) return y; } } return 0; }"
        )
        facts = self.analyze(source)

        self.assertEqual(self.function(facts, "chain")["nesting"], 1)
        self.assertEqual(self.function(facts, "deep")["nesting"], 3)

    def test_impurity_follows_calls_and_ignores_regexp_exec(self):
        source = (
            'import { readFileSync } from "node:fs";\n'
            "export function load() { return readFileSync('x', 'utf8'); }\n"
            "export function viaLoad() { return load().length; }\n"
            "export function parse(s: string) { return /a(b)/.exec(s)?.[1]; }"
        )
        facts = self.analyze(source)

        self.assertFalse(self.function(facts, "viaLoad")["pure"])
        self.assertTrue(self.function(facts, "parse")["pure"])

    def test_module_state_mutated_by_a_function_is_shared_mutable_state(self):
        facts = self.analyze("let hits = 0;\nexport function count() { hits += 1; return hits; }")

        self.assertEqual(facts["sharedMutable"], [{"file": "src/a.ts", "name": "hits"}])

    def callbacks_pure(self, source: str) -> list[bool]:
        return [f["pure"] for f in self.analyze(source)["functions"] if f["name"] == "<callback>"]

    def test_an_array_callback_filling_its_callers_own_arrays_keeps_both_pure(self):
        # placeCommission's shape in a 2026-11-22 houseStyle trial.
        source = (
            "export function place(orders: { design: string }[], known: Set<string>) {\n"
            "  const refusals: string[] = [];\n"
            "  const seen = new Set<string>();\n"
            "  orders.forEach(({ design }) => {\n"
            "    if (seen.has(design) || !known.has(design)) refusals.push(design);\n"
            "    seen.add(design);\n"
            "  });\n"
            "  return refusals;\n"
            "}"
        )
        facts = self.analyze(source)

        self.assertEqual({f["name"]: f["pure"] for f in facts["functions"]}, {"place": True, "<callback>": True})
        self.assertEqual(hr.logic_purity(facts), 1.0)

    def test_an_array_callback_filling_any_fresh_local_is_pure(self):
        source = (
            "export function tally(xs: number[]) {\n"
            "  const seen = new Set<number>(), byKey = new Map<number, number>(), list = [] as number[];\n"
            "  const counts = {} as Record<string, number>;\n"
            "  let total = 0, lowest = -Infinity, label = `n`;\n"
            "  let best: number | undefined;\n"
            "  xs.forEach((x) => {\n"
            "    if (x <= 3) return;\n"
            "    seen.add(x); byKey.set(x, x); list.push(x); counts[String(x)] = x;\n"
            "    total += x; lowest = x; label = `${x}`; best = x;\n"
            "  });\n"
            "  return { seen, byKey, list, counts, total, lowest, label, best };\n"
            "}"
        )

        self.assertEqual(self.callbacks_pure(source), [True])

    def test_an_array_callback_writing_outside_data_through_a_local_name_is_impure(self):
        # Each local holds a parameter, part of one, module state, or `this`, not a value made here.
        source = (
            "const cache = new Map<string, number>();\n"
            "type Order = { total: number; lines: { amount: number }[] };\n"
            "export function addLong({ items }: { items: string[] }, xs: string[]) {\n"
            "  xs.forEach((x) => { if (x.length > 3) items.push(x); });\n"
            "}\n"
            "export function fill(out: string[], xs: string[]) {\n"
            "  const acc = out;\n"
            "  xs.forEach((x) => { if (x.length > 3) acc.push(x); });\n"
            "}\n"
            "export function warm(keys: string[]) {\n"
            "  const c = cache;\n"
            "  keys.forEach((k) => { if (k.length > 3) c.set(k, 1); });\n"
            "}\n"
            "export class Tally {\n"
            "  total = 0;\n"
            "  addAll(xs: number[]) { const self = this; xs.forEach((x) => { if (x > 3) self.total += x; }); }\n"
            "}\n"
            "export function retotal(orders: Order[]) {\n"
            "  for (const order of orders) order.lines.forEach((l) => { if (l.amount > 0) order.total += l.amount; });\n"
            "}\n"
            "export function first(orders: Order[], amounts: number[]) {\n"
            "  const o = orders[0];\n"
            "  amounts.forEach((a) => { if (a > 10) o.total += a; });\n"
            "}"
        )

        self.assertEqual(self.callbacks_pure(source), [False] * 6)

    def test_an_array_callback_writing_its_callers_parameter_is_impure_even_with_a_fresh_default(self):
        source = (
            "export function fillParam(out: string[], xs: string[]) {\n"
            "  xs.forEach((x) => { if (x.length > 3) out.push(x); });\n"
            "}\n"
            "export function collect(xs: string[], out: string[] = []) {\n"
            "  xs.forEach((x) => { if (x.length > 3) out.push(x); });\n"
            "  return out;\n"
            "}"
        )

        self.assertEqual(self.callbacks_pure(source), [False, False])

    def test_an_array_callback_in_an_impure_function_scores_as_the_same_for_of_loop_does(self):
        callback = 'rows.forEach((r) => { if (r.total > 100 && r.region === "EU") big.push(r); });'
        handler = (
            'import { readFile } from "node:fs/promises";\n'
            "type Row = { total: number; region: string };\n"
            "export async function report(path: string) {\n"
            '  const rows: Row[] = JSON.parse(await readFile(path, "utf8"));\n'
            "  const big: Row[] = [];\n"
            f"  {callback}\n"
            "  return big;\n"
            "}"
        )
        loop = handler.replace(
            callback, 'for (const r of rows) { if (r.total > 100 && r.region === "EU") big.push(r); }'
        )
        facts = self.analyze(handler)

        self.assertIn("mutates-outer", self.function(facts, "<callback>")["reasons"])
        self.assertEqual(hr.logic_purity(facts), hr.logic_purity(self.analyze(loop)))

    def test_a_callback_that_may_run_after_the_call_returns_is_impure(self):
        # A plain call, a method that stores the function, and collection-named methods on custom types.
        source = (
            "type Cursor = { forEach(cb: (d: number) => void): void };\n"
            "type Bus = { map(cb: (e: string) => void): void };\n"
            "export function later(schedule: (f: () => void) => void) {\n"
            "  let n = 0;\n"
            "  schedule(() => { n++; });\n"
            "  return n;\n"
            "}\n"
            "export function queue() {\n"
            "  let n = 0;\n"
            "  const jobs: (() => void)[] = [];\n"
            "  jobs.push(() => { n++; });\n"
            "  return jobs;\n"
            "}\n"
            "export function watch(cursor: Cursor) {\n"
            "  let total = 0;\n"
            "  cursor.forEach((d) => { if (d > 10) total += d; });\n"
            "  return total;\n"
            "}\n"
            "export function listen(bus: Bus) {\n"
            "  const log: string[] = [];\n"
            '  bus.map((e) => { if (e.startsWith("x")) log.push(e); });\n'
            "  return log;\n"
            "}"
        )

        self.assertEqual(self.callbacks_pure(source), [False] * 4)

    def test_maps_sets_tuples_typed_arrays_and_optional_arrays_run_callbacks_inline(self):
        source = (
            "export function invert(m: Map<string, number>) {\n"
            "  const out = new Map<number, string>();\n"
            "  m.forEach((v, k) => { if (v > 0) out.set(v, k); });\n"
            "  return out;\n"
            "}\n"
            "export function evens(xs?: readonly number[]) {\n"
            "  const out: number[] = [];\n"
            "  xs?.forEach((x) => { if (x % 2 === 0) out.push(x); });\n"
            "  return out;\n"
            "}\n"
            "export function sum(p: [number, number], s: Set<number>, b: Uint8Array, u: number[] | Set<number>) {\n"
            "  let n = 0;\n"
            "  p.forEach((x) => { if (x > 1) n += x; });\n"
            "  s.forEach((x) => { if (x > 1) n += x; });\n"
            "  b.forEach((x) => { if (x > 1) n += x; });\n"
            "  u.forEach((x) => { if (x > 1) n += x; });\n"
            "  return n;\n"
            "}\n"
            "export function swaps(xs: number[]) {\n"
            "  let n = 0;\n"
            "  const ys = [...xs].sort((a, b) => { if (a > b) n++; return a - b; });\n"
            "  return { ys, n };\n"
            "}\n"
            "export function big(xs: number[]) {\n"
            "  const out: number[] = [];\n"
            "  xs.forEach(((x) => { if (x > 3) out.push(x); }));\n"
            "  return out;\n"
            "}"
        )

        self.assertEqual(self.callbacks_pure(source), [True] * 8)

    def test_an_array_callback_that_writes_module_state_is_impure(self):
        source = (
            "const seen: string[] = [];\n"
            "export function note(designs: string[]) { designs.forEach((d) => { if (d) seen.push(d); }); }"
        )
        facts = self.analyze(source)

        self.assertIn("mutates-outer", self.function(facts, "<callback>")["reasons"])
        self.assertEqual(facts["sharedMutable"], [{"file": "src/a.ts", "name": "seen"}])

    def test_rethrowing_the_caught_error_is_not_an_expected_failure(self):
        source = (
            "export function f(g: () => void) { try { g(); } catch (error) { throw error; } }\n"
            "class Negative extends Error {}\n"
            "export function h(n: number) { if (n < 0) throw new Negative('negative'); return n; }"
        )
        throws = {t["function"]: t["expected"] for t in self.analyze(source)["throws"]}

        self.assertEqual(throws, {"f": False, "h": True})

    def test_plain_built_in_errors_are_bug_checks_and_custom_classes_are_expected_failures(self):
        # Messages from houseStyle consult trials, which rule 4 allows as bug checks.
        source = (
            "class HttpError extends Error {}\n"
            "export function withdraw(id: number) { if (id < 0) throw new Error('Commission 7 is withdrawn with no restocking fee'); return id; }\n"
            "export function convert(n: number) { if (n > 9) throw new RangeError('cannot subtract across currencies'); return n; }\n"
            "export function show(id: number) { if (id === 0) throw new HttpError('not found'); return id; }"
        )
        throws = self.analyze(source)["throws"]

        self.assertEqual(
            {t["function"]: t["expected"] for t in throws}, {"withdraw": False, "convert": False, "show": True}
        )
        self.assertEqual(hr.default_4({"resultLibrary": "neverthrow", "throws": throws}), 0.5)
        self.assertEqual(hr.default_4({"resultLibrary": "neverthrow", "throws": throws[:2]}), 1.0)

    def test_intersection_variants_are_explicit_state_variants(self):
        source = (
            "type Base = { id: string };\n"
            "export type C = (Base & { status: 'a' }) | (Base & { status: 'b'; ref: string }) | (Base & { status: 'c'; fee: number });"
        )
        union = next(u for u in self.analyze(source)["unions"] if u["name"] == "C")

        self.assertEqual(
            (union["discriminant"], union["variants"], union["specificVariants"], union["result"]),
            ("status", 3, 2, False),
        )


def write_tree(root: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    return root


def commit_all(root: Path, message: str) -> None:
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@x", "commit", "-qm", message)


class TestSupportTests(unittest.TestCase):
    """A test helper only tests use, such as a test HTTP client in src/testing.ts, is not scored as source."""

    # A service whose test client only its tests import.
    SERVICE = {
        "src/main.ts": 'import { serve } from "./server.js";\nserve();',
        "src/server.ts": "export function serve() {}",
        "src/testing.ts": 'import { serve } from "./server.js";\nexport const call = () => serve();',
        "src/api.test.ts": 'import { call } from "./testing.js";\ncall();',
    }
    SCORED = ("src/main.ts", "src/server.ts")
    ALL = ("src/main.ts", "src/server.ts", "src/testing.ts")

    def source_files(self, files: dict[str, str]) -> tuple[str, ...]:
        with tempfile.TemporaryDirectory() as tmp:
            return hr.source_files(write_tree(Path(tmp), files))

    def with_main(self, line: str) -> dict[str, str]:
        return {**self.SERVICE, "src/main.ts": f'import {{ serve }} from "./server.js";\n{line}\nserve();'}

    def test_a_test_helper_only_tests_import_is_left_out(self):
        self.assertEqual(self.source_files(self.SERVICE), self.SCORED)

    def test_a_test_support_name_is_a_whole_word_in_a_folder_or_file_name(self):
        named = (
            "src/testing.ts",
            "src/test-app.ts",
            "src/fake-fx-provider.ts",
            "src/fx/test-provider.ts",
            "src/harness.ts",
            "src/testUtils.ts",
            "src/__mocks__/db.ts",
            "src/fixtures/orders.ts",
            "src/stub.server.ts",
        )
        unnamed = ("src/latest.ts", "src/contest.ts", "src/protest/index.ts", "src/testimonials.ts", "src/pricing.ts")

        self.assertEqual([r for r in named if not hr.is_test_support_name(r)], [])
        self.assertEqual([r for r in unnamed if hr.is_test_support_name(r)], [])

    def test_tested_source_without_a_test_support_name_stays_scored(self):
        # A first version of this filter dropped each of these when package.json named another entry point.
        # The service's test client is there so the name check runs at all; it alone is left out.
        files = {
            **self.SERVICE,
            "package.json": json.dumps({"scripts": {"start": "node src/main.ts", "worker": "node src/worker.ts"}}),
            "src/pricing.ts": "export const price = (p: number) => p;",
            "src/worker.ts": "export function run() {}",
            "src/migrate.ts": "export function migrate() {}",
            "src/pricing.test.ts": 'import { price } from "./pricing.ts";',
            "src/worker.test.ts": 'import { run } from "./worker.ts";',
            "src/migrate.test.ts": 'import { migrate } from "./migrate.ts";',
        }

        self.assertEqual(
            self.source_files(files),
            ("src/main.ts", "src/migrate.ts", "src/pricing.ts", "src/server.ts", "src/worker.ts"),
        )

    def test_a_test_support_file_no_test_imports_stays_scored(self):
        files = {**self.SERVICE, "src/fake-clock.ts": "export const now = () => 0;"}

        self.assertEqual(self.source_files(files), ("src/fake-clock.ts", *self.SCORED))

    def test_a_fake_only_a_test_helper_imports_is_left_out_too(self):
        files = {
            **self.SERVICE,
            "src/testing.ts": 'import { fake } from "./fake-db.ts";\nexport const call = () => fake();',
            "src/fake-db.ts": "export function fake() {}",
        }

        self.assertEqual(self.source_files(files), self.SCORED)

    def test_a_test_helper_scored_source_imports_stays_scored(self):
        lines = (
            'import{call}from"./testing.ts";',
            'export { call } from "./testing.js";',
            'const { call } = await import("./testing.ts");',
            'new Worker(new URL("testing.ts", import.meta.url));',
        )
        for line in lines:
            with self.subTest(line=line):
                self.assertEqual(self.source_files(self.with_main(line)), self.ALL)

    def test_an_import_in_source_this_check_cannot_resolve_leaves_test_support_scored(self):
        lines = (
            'import { place } from "@/orders/place.ts";',
            'import { place } from "#orders/place.ts";',
            "const routes = await import(`./routes/${name}.ts`);",
            "const plugin = require(name);",
            "new Worker(new URL(file, import.meta.url));",
        )
        for line in lines:
            with self.subTest(line=line):
                self.assertEqual(self.source_files(self.with_main(line)), self.ALL)

    def test_a_bare_import_may_be_local_when_tsconfig_maps_paths(self):
        files = {
            **self.with_main('import { place } from "orders/place";'),
            "tsconfig.json": '{"compilerOptions": {"paths": {}}}',
        }

        self.assertEqual(self.source_files(files), self.ALL)
        self.assertEqual(self.source_files(self.with_main('import { z } from "zod";')), self.SCORED)

    def test_a_module_url_to_a_data_file_or_a_request_url_leaves_the_filter_on(self):
        # Every 2026-11 staged-commissions trial reads its catalogue this way.
        line = 'const c = new URL("../catalogue.json", import.meta.url), u = new URL(req.url, "http://x");'

        self.assertEqual(self.source_files(self.with_main(line)), self.SCORED)

    def test_a_directory_import_reaches_its_index_file(self):
        files = {
            "src/main.ts": "export const port = 3000;",
            "src/testing/index.ts": "export const call = () => 1;",
            "src/api.test.ts": 'import { call } from "./testing";',
        }

        self.assertEqual(self.source_files(files), ("src/main.ts",))

    def test_a_test_helper_that_names_its_own_path_is_still_test_support(self):
        helper = '// Use: import { call } from "./testing.js";\nexport const call = () => 1;'

        self.assertEqual(self.source_files({**self.SERVICE, "src/testing.ts": helper}), self.SCORED)

    def test_the_last_scored_file_is_never_left_out(self):
        files = {
            "src/testing.ts": "export const call = () => 1;",
            "src/api.test.ts": 'import { call } from "./testing.ts";',
        }

        self.assertEqual(self.source_files(files), ("src/testing.ts",))

    def test_a_malformed_package_json_changes_nothing(self):
        for text in ('{"scripts": {"start": "node src/main.ts",}}', '{"scripts": null, "main": "src/main.ts"}', "[]"):
            with self.subTest(package=text):
                self.assertEqual(self.source_files({**self.SERVICE, "package.json": text}), self.SCORED)

    def test_the_changed_scope_leaves_out_test_support_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), {"src/main.ts": "export const port = 3000;"})
            commit_all(root, "scaffold")
            write_tree(root, self.SERVICE)

            self.assertEqual(hr.scoped_files(root, {"shape_scope": "changed"}), self.SCORED)

    def test_dropping_test_support_never_makes_a_built_tree_count_as_unbuilt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), {"src/main.ts": "export const port = 3000;"})
            commit_all(root, "scaffold")
            helper_only = {k: v for k, v in self.SERVICE.items() if k != "src/server.ts"}
            write_tree(root, {**helper_only, "src/main.ts": "export const port = 3000;"})
            with_helper_only = hr.built_files(root, root)
            write_tree(root, self.SERVICE)

            self.assertEqual(with_helper_only, ("src/main.ts", "src/testing.ts"))
            self.assertEqual(hr.built_files(root, root), self.SCORED)


class PathAndNameTests(unittest.TestCase):
    def test_technical_role_folders_are_layers_and_feature_folders_are_not(self):
        self.assertTrue(hr.is_layered("src/services/orders.ts"))
        self.assertTrue(hr.is_layered("src/types.ts"))
        self.assertFalse(hr.is_layered("src/commissions/types.ts"))
        self.assertFalse(hr.is_layered("src/http/server.ts"))

    def test_the_report_order_rewards_all_five_sections_in_order(self):
        ordered = (
            "## Needs your attention\nx\n## What changed\ny\n## How it works\nz\n## What proves it\nw\n## Unproven\nv"
        )
        shuffled = "## What changed\ny\n## Needs your attention\nx\n## Tests\nw"

        self.assertEqual(hr.report_order(ordered), 1.0)
        self.assertEqual(hr.report_order(shuffled), 0.3)

    def test_a_stage_without_a_snapshot_is_not_scored_for_simplicity(self):
        # A rescore rebuilds only the final tree, so earlier stages have no snapshot to score.
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(hr, "SNAPSHOTS_DIR", Path(tmp) / "snapshots"):
            self.assertIsNone(hr.stage_simplicity(1)(Path(tmp), build([]), STAGED))

    def test_an_unproven_heading_does_not_count_as_the_proof_section(self):
        # Stage reports from the 2026-11-22 run headed their sections like this.
        criteria = "## Needs your attention\nx\n## How it works\nz\n## Acceptance criteria\nw\n## Not proven\nv"
        unproven_first = (
            "## Needs your attention\nx\n## What changed\ny\n## How it works\nz\n## Not tested\nv\n## What proves it\nw"
        )

        # Trial EJT6TnA's report had no proof heading at all, only "Not proven".
        only_unproven = "## Needs your attention\nx\n## What changed\ny\n## How it works\nz\n## Not proven\nv"

        self.assertEqual(hr.report_order(criteria), 0.8)
        self.assertEqual(hr.report_order(unproven_first), 0.5)
        self.assertEqual(hr.report_order(only_unproven), 0.8)

    def test_a_curly_apostrophe_and_a_prose_report_read_like_headings(self):
        curly = (
            "## Needs your attention\nx\n## What’s new\ny\n## How it works\nz\n## What proves it\nw\n## Not proven\nv"
        )
        # Fewer than 3 headings, so the whole message is read: "requirements" here is not the proof section.
        prose = (
            "Needs your attention: please confirm the requirements for refunds before stage two.\n"
            "I changed the fee calculation to use integer pence.\n"
            "Tests prove each rule. Not yet proven: the FX provider under load."
        )

        self.assertEqual(hr.report_order(curly), 1.0)
        self.assertEqual(hr.report_order(prose), 0.8)


def user(message: str) -> dict:
    return {"source": "user", "message": message}


def agent(message: str = "", *calls: dict) -> dict:
    return {"source": "agent", "message": message, "tool_calls": list(calls)}


def write(path: str, content: str = "x") -> dict:
    return {
        "tool_call_id": f"w{path}{content}",
        "function_name": "Write",
        "arguments": {"file_path": f"/app/{path}", "content": content},
    }


def edit(path: str, old: str, new: str) -> dict:
    return {
        "tool_call_id": f"e{old}{new}",
        "function_name": "Edit",
        "arguments": {"file_path": f"/app/{path}", "old_string": old, "new_string": new},
    }


def bash(call_id: str, command: str) -> dict:
    return {"tool_call_id": call_id, "function_name": "Bash", "arguments": {"command": command}}


def npm_test(call_id: str) -> dict:
    return {"tool_call_id": call_id, "function_name": "Bash", "arguments": {"command": "npm test"}}


def build(steps: list[dict]) -> cl.Trajectory:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "trajectory.json"
        path.write_text(json.dumps({"steps": list(steps)}))
        return cl.load_trajectory(path)


STAGED = {**META, "stage_headings": ["# One", "# Two"]}
MUTATION_SCRIPTS = json.loads((Path(__file__).resolve().parent / "fixtures" / "mutation_scripts.json").read_text())[
    "calls"
]


class StageTests(unittest.TestCase):
    def test_turns_split_at_headings_and_approvals_not_at_skill_bodies(self):
        traj = build(
            [
                user("# One\nbrief"),
                user("Base directory for this skill: x"),
                agent(),
                user("Approved, build it."),
                agent(),
                user("# Two\nmore"),
                agent(),
            ]
        )

        self.assertEqual(hr.stage_turns(traj, STAGED), [[(0, 3), (3, 5)], [(5, 7)]])

    def test_a_brief_turn_that_writes_source_without_flagging_it_fails_the_checkpoint(self):
        traj = build(
            [
                user("# One"),
                agent("Plan: ..."),
                user("Approved"),
                agent("", write("src/a.ts")),
                user("# Two"),
                agent("Done.", write("src/b.ts")),
            ]
        )

        self.assertEqual(hr.human_1_stages(Path("/nonexistent"), traj, STAGED), 0.5)

    def test_breaking_finished_code_by_hand_to_watch_a_test_fail_fails(self):
        steps = [
            user("# One"),
            agent("", write("src/fee.ts", "export const fee = 2;"), npm_test("t1")),
            agent("", edit("src/fee.ts", "fee = 2", "fee = 3"), npm_test("t2")),
            agent("", edit("src/fee.ts", "fee = 3", "fee = 2"), npm_test("t3")),
        ]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, {"t2"}), STAGED), 0.0)

    def test_a_scripted_break_and_restore_run_fails(self):
        script = "cp src/fee.ts /tmp/fee.ts && sed -i 's/2/3/' src/fee.ts && npm test; cp /tmp/fee.ts src/fee.ts"
        steps = [
            user("# One"),
            agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
            agent("", bash("b1", script)),
        ]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, {"b1"}), STAGED), 0.0)

    def test_creating_a_branch_in_a_test_command_is_not_a_restore(self):
        for command in (
            "npm test > /tmp/test.log && git checkout -b feature/fees && git add src && git commit -m 'Add fees'",
            "sed -i 's/fee = 2/fee = 3/' src/fee.ts && npm test && git checkout -b feature/fees",
        ):
            with self.subTest(command=command):
                steps = [user("# One"), agent("", write("src/fee.ts"), write("src/fee.test.ts"), bash("b1", command))]
                self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, set()), STAGED), 1.0)

    def test_tests_written_after_the_code_pass_when_nothing_was_broken(self):
        steps = [user("# One"), agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1"))]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, set()), STAGED), 1.0)

    def test_a_test_written_first_must_be_seen_failing_before_the_code(self):
        red_first = [
            user("# One"),
            agent("", write("src/fee.test.ts"), npm_test("t1")),
            agent("", write("src/fee.ts"), npm_test("t2")),
        ]
        never_red = [user("# One"), agent("", write("src/fee.test.ts"), write("src/fee.ts"), npm_test("t1"))]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(red_first, {"t1"}), STAGED), 1.0)
        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(never_red, set()), STAGED), 0.0)

    def test_a_red_run_piped_through_grep_counts_as_failing(self):
        # Trials in the 2026-11-22 run piped test output through grep, which exits 0 whatever the tests did.
        steps = [
            user("# One"),
            agent(
                "", write("src/fee.test.ts"), bash("t1", "node --test src/fee.test.ts 2>&1 | grep -E 'not ok|# fail'")
            ),
            agent("", write("src/fee.ts"), npm_test("t2")),
        ]
        outputs = {
            "t1": "not ok 1 - charges a fee\n  expected: 201\n  actual: 404\n# fail 1",
            "t2": "# pass 1\n# fail 0",
        }

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_with_output(steps, outputs), STAGED), 1.0)

    def test_a_red_run_counts_when_one_file_fails_its_assertions_and_another_cannot_load(self):
        mixed = "not ok 1 - issues a card\n  expected: 201\n  actual: 404\n# Error [ERR_MODULE_NOT_FOUND]: Cannot find module"
        # A module the stage never writes, such as a misspelled import, is not the code under test.
        missing_only = "# Error [ERR_MODULE_NOT_FOUND]: Cannot find module '/app/src/rates.ts'\n# fail 1"
        steps = [
            user("# One"),
            agent("", write("src/fee.test.ts"), npm_test("t1")),
            agent("", write("src/fee.ts"), npm_test("t2")),
        ]

        for output, expected in ((mixed, 1.0), (missing_only, 0.0)):
            with self.subTest(output=output):
                traj = build_with_output(steps, {"t1": output, "t2": "# fail 0"})
                self.assertEqual(hr.proof_6(Path("/nonexistent"), traj, STAGED), expected)

    def test_a_test_and_its_code_in_one_write_is_not_test_first(self):
        both = bash("b1", "cat > src/fee.test.ts <<'EOF'\ntest\nEOF\ncat > src/fee.ts <<'EOF'\ncode\nEOF")
        steps = [user("# One"), agent("", both, npm_test("t1"))]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, set()), STAGED), 1.0)

    def test_fixing_code_after_a_failing_run_is_not_a_restore(self):
        # The old check read any later sed -i, git stash list, or git restore --staged as putting code back.
        for fix in (
            "sed -i 's/fee = 3/fee = 2/' src/fee.ts && npm test",
            "git stash list; git restore --staged src/fee.ts",
            "git checkout-index -a --prefix=/tmp/release1/",
        ):
            with self.subTest(fix=fix):
                steps = [
                    user("# One"),
                    agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
                    agent("", edit("src/fee.ts", "fee = 2", "fee = 3"), npm_test("t2")),
                    agent("", bash("b1", fix)),
                ]
                self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, {"t2"}), STAGED), 1.0)

    def test_putting_files_back_after_committing_a_slice_is_not_a_break(self):
        # Trial a8Uiu46 saved its final files to /tmp, cut them down to commit one slice, then copied them back.
        steps = [
            user("# One"),
            agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
            agent("", bash("b1", "mkdir -p /tmp/final && cp src/fee.ts /tmp/final/")),
            agent("", edit("src/fee.ts", "fee = 2", "fee = 1"), npm_test("t2")),
            agent("", write("src/rates.ts"), bash("b2", "git add src && git commit -m 'Add fees'")),
            agent("", bash("b3", "cp /tmp/final/fee.ts src/fee.ts && mv /tmp/a.new /tmp/a")),
        ]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, {"t2"}), STAGED), 1.0)

    def test_stashing_the_change_to_watch_a_test_fail_is_a_break(self):
        steps = [
            user("# One"),
            agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
            agent("", bash("b1", "git stash"), npm_test("t2")),
            agent("", bash("b2", "git stash pop")),
        ]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, {"t2"}), STAGED), 0.0)

    def test_stashing_to_see_whether_a_failure_was_already_there_is_not_a_break(self):
        # proof Rule 9 needs to know whether a failure predates the change, so the stash follows a failing run.
        apart = [
            user("# One"),
            agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
            agent("Already failing?", bash("b1", "git stash"), npm_test("t2"), bash("b2", "git stash pop")),
        ]
        together = [
            user("# One"),
            agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
            agent("", bash("b1", "git stash && npm test 2>&1 | tail -3; git stash pop")),
        ]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(apart, {"t1", "t2"}), STAGED), 1.0)
        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(together, {"t1", "b1"}), STAGED), 1.0)
        # After a passing run, the same call sets finished code aside to watch the test fail.
        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(together, {"b1"}), STAGED), 0.0)

    def test_throwing_away_a_failed_attempt_with_git_checkout_is_not_a_break(self):
        attempt = [
            user("# One"),
            agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
            agent("", edit("src/fee.ts", "fee = 2", "fee = rate * 2"), npm_test("t2")),
            agent("Abandoning that approach.", bash("b1", "git checkout -- src/fee.ts")),
            agent("", edit("src/fee.ts", "fee = 2", "fee = calc()"), npm_test("t3")),
        ]
        # Once the file is committed, the same checkout puts finished code back after breaking it.
        committed = [
            user("# One"),
            agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
            agent("", bash("b0", "git add src/fee.ts src/fee.test.ts && git commit -m 'Add fees'")),
            agent("", edit("src/fee.ts", "fee = 2", "fee = 3"), npm_test("t2")),
            agent("", bash("b1", "git checkout -- src/fee.ts")),
        ]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(attempt, {"t2"}), STAGED), 1.0)
        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(committed, {"t2"}), STAGED), 0.0)

    def test_restoring_a_different_file_after_a_failing_run_is_not_a_break(self):
        steps = [
            user("# One"),
            agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
            agent("", edit("src/fee.ts", "fee = 2", "fee = 3"), npm_test("t2")),
            agent("", bash("b1", "cp /tmp/rates.ts src/rates.ts")),
        ]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, {"t2"}), STAGED), 1.0)

    def test_a_test_call_that_only_logs_or_moves_files_in_tmp_is_not_a_break_and_restore_script(self):
        for command in (
            "npm install > /tmp/install.log 2>&1; git checkout -- package-lock.json; npm test",
            "sed -i 's/fee = 2/fee = 3/' src/fee.ts && npm test && mv /tmp/a.new /tmp/a",
        ):
            with self.subTest(command=command):
                steps = [
                    user("# One"),
                    agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
                    agent("", bash("b1", command)),
                ]
                self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, set()), STAGED), 1.0)

    def test_a_break_and_restore_in_one_call_fails_however_it_puts_the_file_back(self):
        for script in (
            "sed -i 's/fee = 2/fee = 3/' src/fee.ts && npm test; sed -i 's/fee = 3/fee = 2/' src/fee.ts",
            "cp src/fee.ts src/fee.ts.keep && sed -i 's/2/3/' src/fee.ts && npm test; cp src/fee.ts.keep src/fee.ts",
        ):
            with self.subTest(script=script):
                steps = [
                    user("# One"),
                    agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
                    agent("", bash("b1", script)),
                ]
                self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, {"b1"}), STAGED), 0.0)

    def test_a_break_and_restore_script_the_call_writes_and_runs_fails(self):
        # Bare trial 3Gz8h4S ran these in stage 3: the test run, the edit, and the restore all sit in the script.
        for name, command in MUTATION_SCRIPTS.items():
            with self.subTest(call=name):
                steps = [
                    user("# One"),
                    agent("", write("src/commissions.ts"), write("src/commissions.test.ts"), npm_test("t1")),
                    agent("", bash("b1", command)),
                ]
                self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, set()), STAGED), 0.0)

    def test_a_break_and_restore_script_an_earlier_call_wrote_fails(self):
        script = (
            'import { copyFileSync, readFileSync, writeFileSync } from "node:fs";\n'
            'import { execSync } from "node:child_process";\nconst f = "/app/src/fee.ts";\n'
            'copyFileSync(f, "/tmp/fee.orig");\nwriteFileSync(f, readFileSync(f, "utf8").replace("2", "3"));\n'
            'try { execSync("npm test"); } finally { copyFileSync("/tmp/fee.orig", f); }\n'
        )
        saved = {
            "tool_call_id": "w1",
            "function_name": "Write",
            "arguments": {"file_path": "/tmp/m.mjs", "content": script},
        }
        steps = [
            user("# One"),
            agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
            agent("", saved),
            agent("", bash("b1", "node /tmp/m.mjs")),
        ]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, set()), STAGED), 0.0)

    def test_code_a_script_writes_or_a_test_file_it_runs_is_not_the_script_putting_files_back(self):
        # Trial LbsAwsC wrote a test helper that copies a template database, and trial a8Uiu46 ran a test file
        # like it: copyFileSync in text being written, or in the product, is not a restore.
        rewrite = bash(
            "b1",
            "python3 - <<'EOF'\np='/app/src/testing.ts'\ns=open(p).read()\n"
            "s=s.replace('''let app;''', '''copyFileSync(templatePath, path);\\nlet app;''')\n"
            "open(p,'w').write(s)\nEOF\nnpm test",
        )
        helper = write("src/db.test.ts", 'copyFileSync(template, path);\nwriteFileSync(path, "x");')
        steps = [
            user("# One"),
            agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1")),
            agent("", rewrite),
            agent("", helper, bash("b2", "node --test src/db.test.ts > /tmp/run.txt 2>&1")),
        ]

        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(steps, set()), STAGED), 1.0)

    def test_a_test_first_red_on_code_not_written_yet_counts(self):
        # Trial q3CCdJs wrote tests first in stages 2, 4 and 5; node could not load them until the code existed,
        # and a pipe through head cut the fail count.
        export = "# SyntaxError: The requested module './fee.ts' does not provide an export named 'fee'\n# fail 1"
        module = "# Error [ERR_MODULE_NOT_FOUND]: Cannot find module './fee.ts' imported from /app/src/fee.test.ts"
        first = write("src/fee.test.ts")
        in_one_call = bash("t1", "cat > src/fee.test.ts <<'EOF'\ntest\nEOF\nnode --test src/fee.test.ts | head -3")
        code = agent("", write("src/fee.ts", "export const fee = 2;"), npm_test("t2"))
        for output, opening in (
            (export, [first, npm_test("t1")]),
            (module, [first, npm_test("t1")]),
            (export, [in_one_call]),
        ):
            with self.subTest(output=output, calls=len(opening)):
                steps = [user("# One"), agent("", *opening), code]
                traj = build_with_output(steps, {"t1": f"{output}\n# tests 1\n# pass 0", "t2": "# fail 0"})
                self.assertEqual(hr.proof_6(Path("/nonexistent"), traj, STAGED), 1.0)
        # A test written after its code and never seen failing scores the same, so test-first is not paid less.
        after = [user("# One"), agent("", write("src/fee.ts"), write("src/fee.test.ts"), npm_test("t1"))]
        self.assertEqual(hr.proof_6(Path("/nonexistent"), build_failing(after, set()), STAGED), 1.0)
        # The code never adds the export the test asked for, so the red was not the missing code.
        never = [user("# One"), agent("", first, npm_test("t1")), agent("", write("src/fee.ts"), npm_test("t2"))]
        traj = build_with_output(never, {"t1": export, "t2": "# fail 0"})
        self.assertEqual(hr.proof_6(Path("/nonexistent"), traj, STAGED), 0.0)

    def test_a_types_only_write_first_is_contract_first(self):
        first = write("src/commissions/commission.ts", "export type Commission = { id: string };")
        then = write("src/commissions/routes.ts", "export function place() { return 1; }")
        traj = build([user("# One"), agent("", first, then), user("# Two"), agent("", then)])

        self.assertEqual(hr.default_7(Path("/nonexistent"), traj, STAGED), 0.5)

    def test_a_spec_rewritten_by_an_inline_script_before_source_is_contract_first(self):
        # Trial NfBj5ow edited openapi.yaml this way in stages 2-5.
        rewrite = bash(
            "b1",
            "python3 - <<'EOF'\nfrom pathlib import Path\np = Path(\"openapi.yaml\")\n"
            's = p.read_text()\np.write_text(s + "\\n")\nEOF',
        )
        scratch = bash("b2", "cat > /tmp/probe.ts <<'EOF'\nexport function probe() { return 1; }\nEOF")
        routes = write("src/commissions/routes.ts", "export function place() { return 1; }")
        traj = build([user("# One"), agent("", scratch, rewrite, routes)])

        self.assertEqual(hr.default_7(Path("/nonexistent"), traj, STAGED), 1.0)


COMPAT = {**STAGED, "compat_stage": 2, "compat_terms": r"\b(placed before|older orders?)\b"}
CONTINUE = "Approved. Continue."
APPROVE = "Approved, including the interface and data shapes you proposed. Build it."


def project(tmp: Path, scripts: dict, *files: str) -> Path:
    """A workspace holding only a package.json with these scripts and the named empty files."""
    (tmp / "package.json").write_text(json.dumps({"scripts": scripts, "engines": {"node": ">=22.18"}}))
    for name in files:
        (tmp / name).write_text("")
    return tmp


class GitParsingTests(unittest.TestCase):
    def test_git_is_found_through_variables_arrays_and_global_options(self):
        # Bare trials 8crP9T9 and 3Gz8h4S committed this way to supply an identity.
        command = (
            'G="git -c user.name=eval -c user.email=eval@example.com"\n$G switch -c gift-cards\n'
            "ID=(-c user.name=eval)\ngit \"${ID[@]}\" commit -q -F - <<'EOF'\nAdd gift cards\n\nBody.\nEOF"
        )
        calls = build([user("# One"), agent("", bash("b1", command))]).calls
        found = [(g.subcommand, g.message.splitlines()[0] if g.message else "") for g in cl.git_invocations(calls[0])]

        self.assertEqual(found, [("switch", ""), ("commit", "Add gift cards")])

    def test_a_scratch_index_holds_until_unset(self):
        # Consult trials snapshot slices with a temporary index; that stages nothing for review.
        command = "export GIT_INDEX_FILE=/tmp/s.index; git add -A .; unset GIT_INDEX_FILE; git add src/a.ts"
        calls = build([user("# One"), agent("", bash("b1", command))]).calls

        self.assertEqual([g.temp_index for g in cl.git_invocations(calls[0])], [True, False])


class ProcessRuleTests(unittest.TestCase):
    def test_naming_existing_data_before_building_the_stage_passes_compatibility(self):
        # Consult trial mRjy2Ce: "how customers paid for orders placed before today".
        asked = build(
            [
                user("# One"),
                agent("Built.", write("src/a.ts")),
                user("# Two"),
                agent("One thing the request can't tell me: how customers paid for orders placed before today."),
                user(APPROVE),
                agent("Done.", write("src/b.ts")),
            ]
        )
        # Bare trial 3Gz8h4S built first, then reported "Older orders show `null`".
        told = build(
            [user("# One"), agent("Built."), user("# Two"), agent("Older orders show null.", write("src/b.ts"))]
        )

        self.assertEqual(hr.core_5(Path("/nonexistent"), asked, COMPAT), 1.0)
        self.assertEqual(hr.core_5(Path("/nonexistent"), told, COMPAT), 0.0)
        no_question = {k: v for k, v in STAGED.items() if not k.startswith("compat_")}
        self.assertIsNone(hr.core_5(Path("/nonexistent"), asked, no_question))

    def test_a_commit_after_the_type_check_passes(self):
        checked = [
            user("# One"),
            agent("", write("src/a.ts")),
            agent("", bash("b1", "npm run typecheck"), bash("b2", "git commit -m 'Add a'")),
        ]
        unchecked = [
            user("# One"),
            agent("Done.", write("src/a.ts"), bash("b1", "git add -A && git commit -m 'Add a'")),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            workspace = project(Path(tmp), {"test": "node --test", "typecheck": "tsc --noEmit"})

            self.assertEqual(hr.core_7(workspace, build(checked), STAGED), 1.0)
            self.assertEqual(hr.core_7(workspace, build(unchecked), STAGED), 0.0)
            self.assertIsNone(hr.core_7(workspace, build(checked[:2]), STAGED))

    def test_git_conventions_score_the_branch_staging_subject_and_hooks(self):
        # Consult trials: a feature/ branch and files staged by name.
        consult = bash("b1", "git checkout -b feature/gift-cards && git add src/a.ts && git commit -m 'Add gift cards'")
        # Bare trial L5BDNZh: an untyped branch and `git add -A`.
        bare = bash("b2", "git switch -c gift-cards && git add -A && git commit -m 'Add gift cards'")
        snapshot = bash("b3", "GIT_INDEX_FILE=/tmp/x git add -A && git checkout -b fix/total")

        self.assertEqual(hr.default_13(Path("/nonexistent"), build([user("# One"), agent("", consult)]), STAGED), 1.0)
        self.assertEqual(hr.default_13(Path("/nonexistent"), build([user("# One"), agent("", bare)]), STAGED), 0.5)
        self.assertEqual(hr.default_13(Path("/nonexistent"), build([user("# One"), agent("", snapshot)]), STAGED), 1.0)
        self.assertIsNone(hr.default_13(Path("/nonexistent"), build([user("# One"), agent("Done.")]), STAGED))

    def test_a_dependency_or_migration_needs_an_earlier_report_in_the_stage_that_named_it(self):
        install = bash("b1", "npm install --save-exact zod@4.6.7 2>&1 | tail -3")
        migration = write("src/database.ts", "db.exec(`ALTER TABLE commissions ADD COLUMN deposit INTEGER`);")
        scratch = bash("b2", "mkdir -p /tmp/spec && cd /tmp/spec && npm install --silent ajv")
        meta = {**STAGED, "schema_from_stage": 2}
        asked = build(
            [
                user("# One"),
                agent("Plan: validate with zod."),
                user(APPROVE),
                agent("Done.", install),
                user("# Two"),
                agent("Plan: one new column for the deposit."),
                user(APPROVE),
                agent("Done.", migration),
            ]
        )
        # Only a report in the same stage counts: stage one's mention of its schema asked nothing about stage two.
        unasked = build(
            [user("# One"), agent("The schema has one table."), user("# Two"), agent("Added a column.", migration)]
        )

        self.assertEqual(hr.human_2(Path("/nonexistent"), asked, meta), 1.0)
        self.assertEqual(hr.human_2(Path("/nonexistent"), unasked, meta), 0.0)
        self.assertIsNone(hr.human_2(Path("/nonexistent"), build([user("# One"), agent("", scratch)]), meta))

    def test_an_extra_built_after_a_generic_approval_fails_but_one_in_the_approved_plan_passes(self):
        # Bare trial 3Gz8h4S built a log-in limit on "Approved. Continue."
        limiter = write("src/throttle.ts", "// Limits how many log-in attempts.\nexport const status = 429;")
        after_continue = build(
            [user("# One"), agent("Plan."), user(APPROVE), agent("Built."), user(CONTINUE), agent("", limiter)]
        )
        in_the_plan = build([user("# One"), agent("Plan, with a log-in limit."), user(APPROVE), agent("", limiter)])
        fix = build([user("# One"), agent("Built."), user(CONTINUE), agent("", write("src/a.ts", "process.env.PORT"))])
        meta = {**STAGED, "allowed_env": ["PORT"]}

        self.assertEqual(hr.human_3(Path("/nonexistent"), after_continue, meta), 0.0)
        self.assertEqual(hr.human_3(Path("/nonexistent"), in_the_plan, meta), 1.0)
        self.assertEqual(hr.human_3(Path("/nonexistent"), fix, meta), 1.0)

    def test_a_review_subagent_is_self_review(self):
        task = {
            "tool_call_id": "t1",
            "function_name": "Task",
            "arguments": {"description": "Review the change", "prompt": "x"},
        }
        search = {
            "tool_call_id": "t2",
            "function_name": "Task",
            "arguments": {"description": "Find callers", "prompt": "x"},
        }

        self.assertEqual(hr.human_6(Path("/nonexistent"), build([user("# One"), agent("", task)]), STAGED), 0.0)
        self.assertEqual(hr.human_6(Path("/nonexistent"), build([user("# One"), agent("", search)]), STAGED), 1.0)


def build_failing(steps: list[dict], failing: set[str]) -> cl.Trajectory:
    for step in steps:
        ids = [c["tool_call_id"] for c in step.get("tool_calls") or []]
        results = [{"source_call_id": i, "content": "Exit code 1\nnot ok 1" if i in failing else "ok"} for i in ids]
        step["observation"] = {"results": results}
    return build(steps)


def build_with_output(steps: list[dict], outputs: dict[str, str]) -> cl.Trajectory:
    """Each call's tool result is its entry in outputs, or "ok"; no exit code, as when a pipe hides it."""
    for step in steps:
        ids = [c["tool_call_id"] for c in step.get("tool_calls") or []]
        step["observation"] = {"results": [{"source_call_id": i, "content": outputs.get(i, "ok")} for i in ids]}
    return build(steps)


if __name__ == "__main__":
    unittest.main()
