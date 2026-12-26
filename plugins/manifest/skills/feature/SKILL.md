---
name: feature
description: "Adds, changes, moves, or retires a feature in the project's feature tree. Use in a project that has a manifestdocs.yaml, before changing what the software does, or when the user asks to start a feature tree."
---

# Change the feature tree

Change the feature before the code, in the same branch.

## Format

A feature is a kebab-case folder with a file of that name, such as
`search/search.md`. Its parent is the nearest folder above that is a feature.
Never name one `decisions`, `briefs`, or `assets`.

```markdown
---
id: fd-1a2b3c
title: "Recipe search"
status: draft
summary: "Finds recipes by ingredient and cooking time."
---

# Recipe search

## Requirements

### Requirement: Filter by cooking time
Search SHALL limit results to the time that the reader picks.

#### Scenario: Under 30 minutes
- WHEN a reader picks "under 30 minutes"
- THEN every result takes 30 minutes or less
```

- **`id`:** `fd-` and the output of `openssl rand -hex 3`. Search the tree to
  make sure that it is unused. Never change it later.
- **`title` and `summary`:** one line, in double quotes, with `\"` for a quote.
- **`status`:** `draft`, or `approved` once a person agrees to the requirements.
- **Body:** what the software must do, one behavior per requirement. Put
  implementation detail in another file in the folder, and link it.
- **Links:** relative paths to files that exist.

## Actions

- **Start a tree,** only when the user asks. In `docs/`, or the folder that they
  name, write `manifestdocs.yaml` with the line `name: <project>`, and the root
  feature beside it, `<project>.md`. Avoid the repository's root: a check reads
  every Markdown file in the tree. Add a few features that link the existing docs
  where they are.
- **Describe existing code.** Write the behavior that you see. List what the code
  doesn't settle under `## Open questions`.
- **Move.** Rename the folder and its file together, and fix the links to and
  from it.
- **Replace.** Set `status: superseded` and add `superseded_by: <new id>`.
- **Remove without a replacement.** Ask the user first. Move out any child that
  stays, delete the folder, and record why on the parent with
  `manifest:decision`.

## Check

If `command -v mfd` succeeds, run `mfd check --offline <tree folder>` and fix what
it reports. Otherwise check quotes, IDs, and links yourself, and report that
`mfd check` didn't run.
