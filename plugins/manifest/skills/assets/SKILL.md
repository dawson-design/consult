---
name: assets
description: "Files artwork, audio, video, mocks, diagrams, and other non-code files with the feature they belong to, and marks which are approved. Use in a project that has a manifestdocs.yaml before using, adding, generating, or replacing such a file."
---

# Artwork and other files

## Before you use one

Read its row in the `index.md` of the feature's `assets/` folder, and of the
`assets/` folders above it. Use only `approved` files as references. Never copy,
match, or build on a replaced one. A file without a row isn't approved: tell the
user.

## Where files go

Put a file in the `assets/` folder in its feature's folder. If several features
use it, use the `assets/` folder of their nearest common parent.

Leave a file that the project's build reads where the build needs it, and link
it from the index. Don't move or delete existing files unless the user asks.

For large binary files, suggest Git LFS. Don't set it up.

## The index

Each `assets/` folder has an `index.md` with a row for every file:

```markdown
# Search assets

| File | Shows | Status | From |
|---|---|---|---|
| [results-v2.png](results-v2.png) | Results page | approved | Prompt: "calm list, large photos" |
| [results-v1.png](results-v1.png) | Results page | replaced by [results-v2.png](results-v2.png) | `scripts/mock.py` |
| [app icon](../../../public/icon.png) | App icon | in review | [icon.svg](icon.svg) |
```

- **Status:** `approved` when a person approved it, `in review` before that, or
  `replaced by` with a link to the new file.
- **From:** the prompt, script, or source file that made it.
- **Links:** relative paths to files that exist. Write a space as `%20`.

In the feature's file, link the index and each approved file that code must
match, and say what to match. For example: "The page matches
[the approved mock](assets/results-v2.png)."

## Replace a file

Add the new file under a new name and keep the old one. When a person approves
the new one:

1. Change both rows in the index.
2. Change every link in the features from the old file to the new one.

When a person picks between options, record the pick and the reason with
`manifest:decision`.

## Check

If `command -v mfd` succeeds, run `mfd check --offline <tree folder>` and fix what
it reports. Otherwise check each link yourself, and report that `mfd check`
didn't run.
