---
name: decision
description: "Records, accepts, rejects, or replaces a significant decision in the project's feature tree. Use in a project that has a manifestdocs.yaml when someone chooses between real alternatives, sets a convention, rejects an approach, departs from a requirement, or finds an outside limit."
---

# Record a decision

Record it when anyone:

- picks between real alternatives
- fills a gap in a requirement, or departs from one
- sets a rule for later work, even about taste
- rejects an approach that later work must avoid
- finds an outside limit

Skip one-off faults, other preferences, and what the code shows. Never write
secrets or personal data.

## Format

Use the feature that it affects, the nearest parent of several, or the root. Read
its decisions, then write `<feature folder>/decisions/YYYY-MM-DD-<topic>.md`.

```markdown
---
id: dc-3f1a8c2
node: fd-7c2e41
title: "Results show 20 recipes per page"
status: accepted
topic: search-page-size
date: 2026-10-28
---

**Decision.** Search shows 20 recipes per page.

**Why.** Readers rarely scroll further.

**Rejected.** Infinite scroll: it broke the back button.
```

- **`id`:** `dc-` and seven characters from `openssl rand -hex 4 | cut -c1-7`.
  Search the tree for duplicates.
- **`node`:** the feature's ID.
- **`title`:** in double quotes, with `\"` for a quote.
- **`status`:** `accepted` only when a person made or confirmed the choice, with
  what they turned down under **Rejected**. `rejected` if they chose nothing
  instead. Your own choice is `proposed`.
- **Optional:** `decided_by: <username>`, `source: [owner/repo#12]`,
  `applies_to: [src/page.ts]`.
- **Body:** a few lines: the person's words and reasons.

If it changes what the software does, change its requirement: `manifest:feature`.

## Change a decision

Never rewrite its choice, or delete one unless its feature is removed.

- **Accept** one when a person agrees: set `accepted`. If it has
  `supersedes`, set the old one to `superseded`.
- **Reject** one: set `rejected`, and add the reason under **Rejected**.
- **Replace** one: write a new file with the same `topic` and
  `supersedes: <old id>`. Put the old choice and why it was dropped under
  **Rejected**. On the same date, add `-2` to the file's name. Don't change the
  old one yet.

Tell the user what you proposed.

## Check

If `command -v mfd` succeeds, run `mfd check --offline <tree folder>`. Fix its
findings in files that you changed, and report the rest. Otherwise check IDs and
quotes yourself, and report that `mfd check` didn't run.
