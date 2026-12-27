---
name: assets
description: "Files artwork, audio, video, mocks, diagrams, and other non-code files with the feature they belong to, and marks which are approved. Use in a project that has a manifestdocs.yaml before using, adding, generating, or replacing such a file."
---

# Artwork and other files

## Use or make one

Read the `index.md` of the feature's `assets/` folder, and of those above it.
Never copy, match, or build on a file that isn't `approved`. A file without a row
isn't approved: tell the user. Code can use your own new file while it is
`in review`.

Before you make one, open the reference for its style and for each character,
object, or place in it. What it must show is a requirement: `manifest:feature`.

## Where files go

Put a file in its feature's `assets/` folder, or in the nearest common parent's
if several features use it.

Leave a file that the build reads where it is, and link it from the index. Don't
move or delete existing files unless the user asks.

## The index

Each `assets/` folder has an `index.md` with a row for every file:

```markdown
| File | Shows | Status | From |
|---|---|---|---|
| [chef-v2.png](chef-v2.png) | Reference for the chef: front, side | approved | Prompt: "ink lines" |
| [chef-v1.png](chef-v1.png) | Chef | replaced by [chef-v2.png](chef-v2.png) | `draw.py` |
```

- **Shows:** the content, and any style, character, or place that it is the
  reference for.
- **Status:** `in review` until a person approves it, then `approved`, or
  `replaced by` with a link.
- **From:** the prompt, script, or source file.
- **Links:** relative paths to files that exist. Write a space as `%20`.

In the feature's file, link the index and each approved file that code must match.

Add a replacement under a new name, and keep the old file.

## When a person answers

- **Approved:** change its row. Also change the replaced file's row, and every
  link to it in the features.
- **Rejected:** commit your new file, then delete it and its row.
- **A pick, a rejection, or a rule about the look:** record it and the reason
  with `manifest:decision`.

## Check

If `command -v mfd` succeeds, run `mfd check --offline <tree folder>`. Fix its
findings in files that you changed, and report the rest. Otherwise check links
yourself, and report that `mfd check` didn't run.
