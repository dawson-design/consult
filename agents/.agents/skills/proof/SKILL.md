---
name: proof
description: "Proves a change meets its acceptance criteria with checks that fail when a criterion is not met. Use when writing or changing tests, fixing a bug, refactoring, or before reporting work as done, fixed, or passing."
---

# Proof

## Iron law

Every acceptance criterion needs a check that fails when the criterion is not met.

Acceptance criteria are the results the request asks for, whether they come
from a ticket, a spec, or a one-line prompt. If none are written down, list
them from the request in a sentence or two before choosing checks. A check is
a test, or a command you run and read. Each criterion needs at least one
check where the caller would see the result: the endpoint, CLI, UI, or public
API. "The tests pass" does not count until you can say which criterion each
test proves.

## Not for

- Edits that change no behavior: formatting, typos, comments, and renames or
  moves that tooling confirms.

## Rules

1. Anything else you report as true, such as a root cause, an invariant, or
   unchanged behavior, also needs a check. Report anything without one as
   `unproven` and name the missing evidence. A claim about version-specific
   library, framework, or API behavior is checked against the installed
   version and its official docs, because model memory is not evidence; name
   the source.
2. A bug fix starts with a test that reproduces the bug and fails. Name
   the root cause in one sentence that explains every symptom, fix it until
   that test passes, and keep the test in the suite. The fix is one atomic
   change aimed at that cause. A refactor needs the same checks passing
   before and after.
3. Each test asserts a business rule from the acceptance criteria or spec,
   with expected values taken from there, not from the code. A test that
   would still pass if the rule were wrong proves nothing, such as one that
   checks only for no error, a 200, or that a field exists. For each rule,
   choose the level that shows it most directly. Where the type checker
   enforces a criterion exactly, it is the check. Every custom guard
   (sanitizer, validator, prototype guard, redirect check, redaction helper,
   crypto wrapper) ships with a negative test that fails on the unguarded
   code and passes with the guard. Every public operation that can fail has
   at least one failure-path test asserting what the caller sees. Name each
   test for what the feature does for its user, in a spec-style library
   (RSpec for Ruby, Vitest or Jest `describe` and `it` for TypeScript) unless
   the project already uses another.
4. Use the real code a test calls; mock only the network and filesystem, or
   write down why. Fix the clock, random values, and generated IDs so the
   same input gives the same output.
6. See the check for each acceptance criterion fail once for the right
   reason. If you wrote it before the code, run it first; if after, break
   the change once by hand, run it, and restore the change. One failure per
   criterion is enough; don't script bulk break-and-restore mutation runs
   unless the user asks, because they cost more than the change they check.
7. Check config, generated files, and docs by loading or running them the
   way the system does, never by asserting their text.
8. Before editing, run the existing tests for the code you will change.
   Never edit, skip, weaken, or delete a test, golden file, or snapshot to
   make the change pass. If one fails, fix the change, get the user's
   approval for the behavior change, or replace a test of internals with a
   test of the same rule and say so.
9. Run the narrowest relevant check first, then widen. Ask before running a
   suite that takes more than 30 seconds. Before saying done, re-read the
   latest request and corrections and look at each changed file as it is
   now. Report a failure unrelated to the change separately; it does not
   block. List each acceptance criterion with its check and result: proven,
   partly proven, blocked, or unproven. For a check run by hand, record the
   command and its output.
10. Tests enter at the outermost boundary the caller reaches, with one "when
    X, Y happens" test per behavior. A helper gets its own tests only when
    its logic is non-trivial in isolation: a parser, state machine, or pure
    algorithm. Size committed tests like their neighbors; scratch scripts and
    quick checks are not kept as tests.

## Workflow

1. List the acceptance criteria.
2. Run the existing tests for the code you will change (Rule 8).
3. For a bug, write the failing reproduction first (Rule 2).
4. Make the change, and see each criterion's check fail once (Rule 6).
5. Run the narrowest checks, then widen, asking before a long suite (Rule 9).

## Done when

- Each criterion has a check you have seen fail and pass.
- No test, golden file, or snapshot was weakened.
- Every claim without a check is labeled `unproven`.

## References

- `references/black-box.md`: load when choosing test inputs or outputs, or
  writing a black-box or integration test, a golden file, or a bug's
  regression guard.
- `references/test-theater.md`: load when a test asserts how the code is
  built instead of what it does, when placing checks in a pipeline, parser,
  validator, or middleware chain, and for removals and replacements.
