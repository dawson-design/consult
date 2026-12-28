# RFC 0002: Put always-on checks in the orchestrator

- **Status:** Draft
- **Author:** Alastair Dawson
- **Date:** 2026-12-28
- **Applies to:** `plugins/orchestrator/`, `plugins/manifest/`, `docs/spec.md`, and one line in `CLAUDE.md`

## Summary

Art style has drifted on a project that uses Consult. This RFC keeps the user's corrections in front of the orchestrator, its workers, and its reviewer. Manifest gains a short comparison step for images, so that sessions without the orchestrator are covered too. Consult's core stays as it is. The RFC also sets when evals return, because they show whether these checks help.

## Problem

### What happened

After a couple of days on the new Consult, the maintainer noticed that agents were lax about consistent art style on an illustrated game. The maintainer's theory was that version 21 caused this by removing the checks that used to run every time. The evidence doesn't support that:

- **2026-12-21:** complaints about style also came in a session with version 20.0.1 loaded. It never loaded the `proof` skill, which had the closing check. The lead agent had put the pictures beside approved ones. It saw a character's wrong head and eye, passed the picture anyway, and told the user only that the character was larger.
- **2026-12-26 and 27:** the sessions had version 21's core, and an orchestrator from before the artwork check. The lead agent had compared these pictures too. First it looked at faces, coats, and legs, and not at the carving. Later it checked a character's size in the scene, and not the character's proportions.

An installed plugin changes only when it is updated, so the artwork check of 2026-12-27 had reached `main` and not the sessions.

### Why a general reminder isn't enough

In version 20's eval, all of version 20 together used 2.06 times the output tokens. It didn't make more tasks pass: 9 of 10 passed with Consult and 10 of 10 without. That eval measured code, where tests and type checks already catch many mistakes.

Artwork has no such check, and "compare with approved pictures" isn't enough, because the lead agent did that. The text must name what to compare, and say that each fault is fixed or reported.

### Gaps in the current checks

| Gap | Where |
|---|---|
| A user's correction can be lost when the conversation is compacted, and no step gives it to the workers or the reviewer | Orchestrator |
| After two failed fixes, the next worker can start from the same wrong assumption | Orchestrator |
| No step compares a new image with approved ones | Manifest, `assets` |

## Principle

Add a check only where nothing automatic catches the mistake, and say exactly what to compare. Where a tool can catch it, turn on the tool.

| Plugin | Job |
|---|---|
| Consult | Says which design to pick. Offers one optional second check |
| Manifest | Records what is approved, and compares new images with it |
| Orchestrator | Runs checks on every goal, without asking |

## Proposal

### 1. The orchestrator

These edits add 25 words to an agent file of 2,400.

**Keep corrections on the board.** Change the "Decisions" line:

```markdown
- **Decisions and corrections**, in the user's words where they matter. With a
  feature tree, only the ones that aren't in it yet
```

**Give them to each worker and to the reviewer.** In the brief's list, write "decisions and corrections already made". In step 5 of "Check the work", write "Give it the user's request and corrections in their words".

**Check them.** Add to "Check the work", step 1:

```markdown
Check that the work follows each correction on the board.
```

**Question the assumption after failed fixes.** Replace the second sentence of step 3:

```markdown
After two rounds that didn't fix it, write down what both fixes assumed. Start a
new worker whose brief says to test that first, or take the missing decision to
the user.
```

### 2. Manifest

A worker loads the `assets` skill, and so does a session that the user leads directly. Add to "Use or make one":

```markdown
Before you report an image, put it beside each reference that you opened and up to
two approved files of its kind. Compare line or carving, color, detail, each
character's features, and measured proportions, where a tenth off is a fault. Redo
a fault once, then report what still differs.
```

The text has 50 words, and the skill has 397 of its 400. A trial edit came to exactly 400. It lost:

- "For large binary files, suggest Git LFS. Don't set it up."
- the example row for a replaced file. The "Status" line still says how to write one.
- 25 words from nine other lines, with the same instructions

"Options outside the repository need no row" stays. Without it, an agent might commit every option that nobody picked.

This covers only a project with a feature tree, because the skill's description needs a `manifestdocs.yaml`.

### 3. Consult

The core, `second-check`, and `site/` don't change.

### 4. When evals return

The ban on an eval suite is temporary. Updating evals cost time while the rules were still changing. `CLAUDE.md` gives no end date, so an agent reads the ban as permanent. Split its line into two:

```markdown
- Don't add an eval suite yet; see "Learning without evals" in `docs/spec.md`.
- Don't add CI, a build step, a validator, or generated files. `pages.yml`,
  which publishes `site/`, is the only workflow.
```

The conditions go only in "Learning without evals". It already says to consider a small eval once the core has gone a month without an edit, and the core last changed on 2026-12-22. Add the new suite's rules there:

- **Score the result, not the wording.** A case checks that a new status fails the type check, for example.
- **Test one line at a time,** with and without it.
- **Grade with scripts where possible.** Use a model as the judge only for what a script can't measure.
- **Record tokens and time** beside each score.
- **Run it for a new model or a release,** and not for each edit.
- **Take cases from real corrections.** A correction issue describes the task, what went wrong, and the expected result.

### 5. Until then

Add to "Learning without evals" in `docs/spec.md`:

```markdown
When a new model becomes the default, run a few small tasks without each core
line that describes good practice, such as the type checker and linter line.
Before the runs, write down the result that would cut the line. Cut the line if
the model does the same work without it. Keep the lines that choose between two
good options.
```

Start with these lines:

| Line | What we know |
|---|---|
| A type checker and linter in every new project | The maintainer's observation, not a test: Opus 5.6 agents have said that they don't need it. None of ten Opus 5.5 builds added a linter without it. The spec has no Opus 5.6 run without it |
| `background-jobs`: safe to run twice | 8 of 8 runs did this, with and without the line |
| `api`: idempotency keys | No run added storage for keys, with or without the line. It may need new wording |

These samples are small. They don't justify a cut by themselves.

## Held

These edits wait until real use shows a need:

- **Show artwork to the reviewer.** The reviewer isn't told to compare it, and it would be a third comparison, after the worker's and the lead agent's.
- **Ask the reviewer for a command that shows each bug.** No incident calls for it.
- **Report each acceptance check as proven, failed, or not checked.** No incident calls for it, and the edit deletes "what you couldn't check" from the final report.

## Test plan

1. **Test the comparison text on pictures that exist.** `docs/spec.md` describes six pictures: five with a fault, and one that the user approved. Give them to fresh agents with the old and the new text, and count the faults that each finds. This needs no new images. The new text doesn't mention position, so expect it to miss the character on the wrong side of a fence.
2. **Compare one pair at a time,** with the edited plugin loaded from a branch with `--plugin-dir`. Write down the expected result first.

   | Pair | What it shows |
   |---|---|
   | Manifest, without and with the new text | Whether a direct session can keep the style |
   | The orchestrator, without and with the corrections edits | Whether a correction still reaches the work after the conversation is compacted |

3. **Merge only what passed.**

The maintainer marks each new picture as on style or off style without knowing its setup. Record tokens and time. Three runs for each setup are too few to separate a success rate of 60% from one of 90%, so a small trial shows direction only.

## Alternatives considered

- **Add a sentence to the core that turns on linter rules** for unhandled variants and function length. It gives two limits, 30 lines in the core and 40 in the linter, and it restarts the month without edits. With Consult, only 0.7% of functions were longer than 30 lines.
- **Restore version 20's checks in the core.** Every session would pay for them, including small code fixes that tests already cover. Version 20 didn't mention artwork.
- **Have Consult offer a second check for artwork.** The offer counts changed lines, and an image has none.
- **Review with several models,** as pstack does by default. It costs more on every run, and nothing here shows that one reviewer isn't enough.
- **Put how to check each feature in Manifest.** It affects the file format that `mfd` reads, so it needs its own proposal.

## Limits

A session with Consult alone still has no artwork check. The README should say that a project with artwork needs Manifest, with a feature tree, or the orchestrator.

## Rollout

1. Update the installed plugins, record their versions, and see whether the drift continues.
2. Merge the `CLAUDE.md` line and the `docs/spec.md` text.
3. Run the first step of the test plan, and then each pair.
4. Merge the Manifest edit and the orchestrator edits that passed, in separate pull requests.

## Open questions

| # | Question | Recommendation |
|---|---|---|
| 1 | Can `assets` lose the Git LFS line and the example row for a replaced file? | Yes. Neither is about which artwork is approved |
| 2 | Should the comparison also name position, such as what overlaps what? | Decide after the six pictures. The orchestrator's check already names it |
