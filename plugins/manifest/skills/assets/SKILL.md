---
name: assets
description: "Files artwork, audio, video, mocks, diagrams, and other non-code files with their feature, and marks which are approved. Use in a project that has a manifestdocs.yaml before using, adding, generating, or replacing such a file."
---

# Artwork and other files

## Use or make one

Read the `index.md` of the feature's `assets/` folder, and those above it. Never
copy, match, or build on a file that isn't `approved`. A file without a row isn't
approved: tell the user. If asked for a change, rework the `in review` file: it
stays `in review`. Code can use it, but no other artwork may match it.

Before you make one, open the reference for its style and for each character,
object, or place in it.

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
| [chef-v2.png](chef-v2.png) | Chef reference: front, side | approved | `chef-prompt.txt` |
| [chef-v1.png](chef-v1.png) | Chef | replaced by [chef-v2.png](chef-v2.png) | `draw.py` |
```

- **Shows:** the content, and any style, character, or place it is the
  reference for.
- **Status:** `in review` until a person answers, then `approved`,
  `rejected`, or `replaced by` with a link.
- **From:** the prompt, script, or source file.
- **Links:** relative paths, with `%20` for a space.

Options outside the repository need no row.

In the feature's file, link the index and each approved file that code must match.

Add a replacement under a new name, and keep the old file.

## When a person answers

- **Approved:** change its row, any replaced file's row, and every link to the
  replaced file.
- **Rejected or not picked:** set `rejected`, keep the file, and stop using it in
  code.
- **Set a rule, or turned down a look, for later work:** use `manifest:decision`.

## Check

If `command -v mfd` succeeds, run `mfd check --offline <tree folder>`. Fix its
findings in files that you changed, and report the rest. Otherwise check links
yourself, and report that `mfd check` didn't run.
