---
name: assets
description: "Files artwork, audio, video, mocks, diagrams, and other non-code files with their feature, and marks which are approved. Use in a project with a manifestdocs.yaml before using, adding, generating, or replacing such a file."
---

# Artwork and other files

## Use or make one

Read the `index.md` of the feature's `assets/` folder, and those above it. Never
copy, match, or build on a file that isn't `approved`. A file without a row isn't
approved: tell the user. If asked for a change, rework the `in review` file: it
stays `in review`. Code can use it, but no other artwork may match it.

Before you make one, open the reference for its style and each character,
object, or place in it.

## Where files go

Put a file in the `assets/` folder of its feature, or the nearest parent of
several.

If the build reads a file, link it without moving it. Don't move or delete
existing files unless the user asks.

For large binaries, suggest Git LFS. Don't set it up.

## The index

Each folder's `index.md` has a row per file:

```markdown
| File | Shows | Status | From |
|---|---|---|---|
| [chef-v2.png](chef-v2.png) | Chef reference: front, side | approved | `chef-prompt.txt` |
| [chef-v1.png](chef-v1.png) | Chef | replaced by [chef-v2.png](chef-v2.png) | `draw.py` |
```

- **Shows:** content, and any style, character, or place it is the reference
  for.
- **Status:** `in review` until a person answers, then `approved`,
  `rejected`, or `replaced by` with a link.
- **From:** the prompt, script, or source file.
- **Links:** relative paths, with `%20` for a space.

Options outside the repository need no row.

In the feature's file, link the index and each approved file that code must match.

Give a replacement a new name, and keep the old file.

## When a person answers

- **Approved:** change its row and any replaced file's status. In code and current
  documents, link the new file. Keep the link in the old file's row, and links in
  decision records.
- **Rejected or not picked:** set `rejected`, keep the file, and stop using it in
  code.
- **Set a rule, or turned down a look, for later work:** use `manifest:decision`.

## Check

Run `mfd check --strict --offline <tree>`. Fix its findings in files you
changed, and report the rest. Without `mfd`, check links yourself, and report
that it didn't run.
