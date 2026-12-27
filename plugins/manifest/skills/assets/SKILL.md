---
name: assets
description: "Files artwork, audio, video, mocks, diagrams, and other non-code files with their feature, and marks which are approved. Use in a project that has a manifestdocs.yaml before using, adding, generating, or replacing such a file."
---

# Artwork and other files

## Use or make one

Read the `index.md` of the feature's `assets/` folder, and those above it. Never
copy, match, or build on a file that isn't `approved`. A file without a row isn't
approved: tell the user. You can rework your own `in review` file, and code
can use it, but no other artwork may match it.

Before you make one, open the reference for its style and for each character,
object, or place in it. What it must show is a requirement: `manifest:feature`.

## Where files go

Put a file in the `assets/` folder of its feature, or of the nearest parent of
several.

If the build reads a file, link it without moving it. Don't move or delete
existing files unless the user asks.

For large binary files, suggest Git LFS. Don't set it up.

## The index

Each folder's `index.md` has a row for every file:

```markdown
| File | Shows | Status | From |
|---|---|---|---|
| [chef-v2.png](chef-v2.png) | Reference for the chef: front, side | approved | `chef-prompt.txt` |
| [chef-v1.png](chef-v1.png) | Chef | replaced by [chef-v2.png](chef-v2.png) | `draw.py` |
```

- **Shows:** the content, and any style, character, or place it is the
  reference for.
- **Status:** `in review` until a person approves it, then `approved`, or
  `replaced by` with a link.
- **From:** the prompt, script, or source file.
- **Links:** relative paths to files that exist. Write a space as `%20`.

In the feature's file, link the index and each approved file that code must match.

Add a replacement under a new name, and keep the old file.

## When a person answers

- **Approved:** change its row, any replaced file's row, and every link to the
  replaced file.
- **Rejected or not picked:** commit your new file, then delete it and its row.
- **A pick, a rejection, or a rule about the look:** record it and why:
  `manifest:decision`.

## Check

If `command -v mfd` succeeds, run `mfd check --offline <tree folder>`. Fix its
findings in files that you changed, and report the rest. Otherwise check links
yourself, and report that `mfd check` didn't run.
