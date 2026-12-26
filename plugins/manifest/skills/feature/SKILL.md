---
name: feature
description: "Adds, changes, moves, or retires a feature in the project's feature tree. Use in a project that has a manifestdocs.yaml, before changing what the software does, or when the user asks to start a tree."
---

# Change the feature tree

Change the feature before the code, in the same branch.

## Format

A feature is a kebab-case folder with a file of that name, such as
`search/search.md`. Its parent is the nearest feature folder above it.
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
  check that it is unused. Never change it.
- **`title`, `summary`:** one line, in double quotes, with `\"` for a quote.
- **`status`:** `approved` only if a person agreed to the requirements. After a
  change that nobody agreed to, set it back to `draft`.
- **Body:** what the software must do, one behavior per requirement. Put
  implementation detail in another file in the folder, and link it.
- **Links:** relative paths to files that exist.

## Actions

- **Start a tree,** only when the user asks. Use a new folder, `docs/features/`
  or one that they name: a check reads every Markdown file in it. Write
  `manifestdocs.yaml` with `name: <project>`, and the root feature beside it,
  `<project>.md`. Add a few features that link the existing docs in place,
  such as `../guide.md`.
- **Describe code.** Write what it does, and list `## Open questions`.
- **Move.** Rename the folder and its file together, and fix all links.
- **Replace.** Set `status: superseded` and add `superseded_by: <new id>`.
- **Remove.** Ask the user first: this also deletes its decisions and assets.
  Move out any child that stays, delete the folder, and record why on the parent
  with `manifest:decision`.

## Check

If `command -v mfd` succeeds, run `mfd check --offline <tree folder>`. Fix its
findings in files that you changed, and report the rest. Otherwise check quotes,
IDs, and links yourself, and report that `mfd check` didn't run.
