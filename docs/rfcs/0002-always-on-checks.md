# RFC 0002: Put always-on checks in the orchestrator

- **Status:** Draft
- **Author:** Alastair Dawson
- **Date:** 2026-12-28
- **Applies to:** `plugins/orchestrator/`, `plugins/manifest/`, one line in `core.md`, and `CLAUDE.md`

## Summary

Version 21 removed most of Consult's instructions for checking work, and art style has drifted on a project since then. This RFC puts always-on checks in the orchestrator, which already leads work and checks it. Consult's core stays a list of design choices and gains one sentence. Manifest gains a short comparison step for images, so that sessions without the orchestrator are covered too. The RFC also sets when evals return, because they show whether these checks help.

## Problem

### What happened

After a couple of days on the new Consult, the maintainer noticed that agents were lax about consistent art style on one project. The maintainer's theory is that version 21 caused this by removing the checks that used to run every time. Nobody has tested the theory, and the plugins in use at the time aren't recorded here.

The repository supports part of that theory:

- Version 20's `proof` skill had a closing check. The agent reread the request and the user's corrections, looked at each changed file, and listed each requirement with its result. Version 21 has no such step.
- Version 20 didn't mention artwork, and it told agents not to review their own changes with a subagent. Bringing it back wouldn't add a comparison with approved art.
- The orchestrator has had an artwork check since 2026-12-27 at 14:24 Pacific. Sessions that started earlier, or that didn't use the orchestrator, had none.

### Why a general reminder isn't enough

In version 20's eval, extra process used 2.06 times the output tokens. It didn't make more tasks pass: 9 of 10 passed with Consult and 10 of 10 without. That eval measured code, where tests and type checks already catch many mistakes.

Artwork has no such check. The spec also records a lead agent that judged each picture alone and missed the wrong style. Two agents that compared pictures with approved files found it. What helped was a specific comparison.

### Gaps in the current checks

| Gap | Where |
|---|---|
| The reviewer gets a command that prints the diff, and a diff doesn't show images | Orchestrator, "Check the work" step 5 |
| The reviewer reports a bug without having to show it | Orchestrator, step 5 |
| A user's correction can be lost when the conversation is compacted | Orchestrator, "The board" |
| After two failed fixes, the next worker can start from the same wrong assumption | Orchestrator, step 3 |
| The final report doesn't have to give a result for each acceptance check | Orchestrator, "Finish" |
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

These edits add 92 words to an agent file of 2,400.

**Keep corrections on the board.** Add to its list:

```markdown
- **Corrections** that the user made, in their words
```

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

**Show artwork to the reviewer.** Add to step 5:

```markdown
For artwork, add the new files and the approved files that they must match,
because the diff doesn't show them.
```

**Ask for evidence.** In step 5, replace "It changes nothing":

```markdown
For a bug, also ask for a command that shows it and the output, or a note that
nothing was run. The reviewer changes nothing in the project. It can write
scripts in a temporary folder.
```

The orchestrator then runs that command when it confirms the finding. pstack's `interrogate` skill drops every finding that nobody ran. This version keeps them and marks them, because some requirements can only be checked by reading.

**Report each result.** In "Finish", replace "how you checked it, what you couldn't check":

```markdown
each acceptance check and whether it is proven, failed, or not checked
```

### 2. Manifest

A worker loads the `assets` skill, and so does a session that the user leads directly. Add to "Use or make one":

```markdown
Before you show an image, put it beside that reference and two approved files of
its kind. Compare line, color, detail, and proportions. Fix what stands out, and
report what still differs.
```

The skill has 397 of its 400 words, so other lines have to shrink. A trial edit came to exactly 400. It shortened seven lines and removed "Options outside the repository need no row". That line was added on purpose, so cutting it needs the maintainer's yes.

### 3. Consult

Add one sentence to "A type checker and linter in every new project":

```markdown
Where the linter has rules for unhandled variants and function length, turn them
on, with a limit of 40 lines.
```

The core grows from 837 to 857 words. Two of its rules then fail a check when an agent ignores them. The rule still says about 30 lines. The linter's limit is higher, so that it doesn't force a bad split at line 31.

Nothing else in the core or in `second-check` changes.

### 4. When evals return

The ban on an eval suite is temporary. Updating evals cost time while the rules were still changing. `CLAUDE.md` gives no end date, so an agent reads the ban as permanent. Split its line into two:

```markdown
- Don't add an eval suite yet. The core still changes too often. Bring back a
  small one when the core has gone a month without an edit.
- Don't add CI, a build step, a validator, or generated files. `pages.yml`,
  which publishes `site/`, is the only workflow.
```

The core last changed on 2026-12-22. The linter sentence restarts the month, so it should go in early.

The new suite follows these rules:

- **Score the result, not the wording.** A case checks that a new status fails the type check, for example. A rule can then be reworded without a change to its case.
- **Test one line at a time,** with and without it.
- **Grade with scripts where possible.** Use a model as the judge only for what a script can't measure.
- **Record tokens and time** beside each score.
- **Run it for a new model or a release,** and not for each edit.
- **Take cases from real corrections.** RFC 0001 records the task, the result, and the expected result.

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
| A type checker and linter in every new project | Opus 5.6 agents have said that they don't need it. None of ten Opus 5.5 builds added a linter without it. The spec has no Opus 5.6 run without it |
| `background-jobs`: safe to run twice | 8 of 8 runs did this, with and without the line |
| `api`: idempotency keys | No run added storage for keys, with or without the line. It may need new wording |

These samples are small. They show what to test next, and don't justify a cut by themselves.

## Test plan

Use the project where the style drifted. Give the same art task to fresh sessions in four setups, three times each:

| Setup | What it shows |
|---|---|
| A. Version 21.3.1 of Consult alone | The baseline |
| B. A, plus version 20's closing check | Whether the removed check would have been enough |
| C. A, plus Manifest with the new comparison step | Whether a direct session can hold the style |
| D. The orchestrator, with all the edits | Whether the reviewer adds anything to C |

The maintainer marks each picture as on style or off style without knowing its setup. Record tokens and time.

- If B does as well as C, the maintainer's theory is right, and a closing check should return more widely.
- If C does as well as D, drop the artwork edit to the reviewer.
- If none does better than A, the problem is in the reference files or the image model.

The orchestrator's `scripts/test.sh` passed with the trial edits. It covers the scripts, and not the agent's behavior. No agent has run with these edits yet.

## Alternatives considered

- **Restore version 20's checks in the core.** Every session would pay for them, including small code fixes that tests already cover.
- **Have Consult offer a second check for artwork.** The offer counts changed lines, and an image has none, so a set of new pictures never triggers it. It could count images. The orchestrator is a better place, because its check needs no question.
- **Review with several models,** as pstack does by default. It costs more on every run, and nothing here shows that one reviewer isn't enough.
- **Put how to check each feature in Manifest.** A feature could record how to reach it, run it, and prove that it works. This would help the orchestrator, but it affects the file format that `mfd` reads. It needs its own proposal.

## Limits

A session with Consult alone still has no artwork check. The README should say that a project with artwork needs Manifest or the orchestrator.

## Rollout

1. Merge the Consult sentence, the `CLAUDE.md` change, and the `docs/spec.md` text. The website states the core's size, so update `site/` in the same change.
2. Run setups A and B before changing the other plugins.
3. Merge the Manifest edit, then the orchestrator edits, in separate pull requests.
4. Run setups C and D, and keep the edits that made a difference.

## Open questions

| # | Question | Recommendation |
|---|---|---|
| 1 | Which plugins were in use when the style drifted? | Find out first. If the orchestrator's new check was running, this RFC has the wrong cause |
| 2 | What is the linter's limit for function length? | 40 lines |
| 3 | Can `assets` lose the line about options outside the repository? | Yes, unless agents have added rows for those files |
