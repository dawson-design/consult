---
name: decision
description: "Records a significant decision in the project's feature tree, and accepts, rejects, or replaces one. Use in a project that has a manifestdocs.yaml when someone chooses between real alternatives, sets a convention, rejects an approach, departs from a requirement, or finds an outside limit."
---

# Record a decision

Record it when anyone:

- picks between real alternatives
- fills a gap in a requirement, or departs from one
- sets a convention
- rejects an approach and says why
- finds an outside limit, such as an API's rate limit

Skip personal preferences and details that the code shows. Never write secrets or
personal data.

## Format

Use the feature that it affects, the nearest parent of several, or the root. Read
the decisions there, then write `<feature folder>/decisions/YYYY-MM-DD-<topic>.md`.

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

**Why.** Readers rarely scroll past 20 results.

**Rejected.** Infinite scroll: it broke the back button.
```

- **`id`:** `dc-` and seven characters from `openssl rand -hex 4 | cut -c1-7`.
  Search the tree to make sure that it is unused.
- **`node`:** the feature's ID.
- **`title`:** in double quotes, with `\"` for a quote.
- **`status`:** `accepted` only when a person made or confirmed the choice. Your
  own choice is `proposed`.
- **Optional:** `decided_by`, a person's username, never an agent. `source`,
  issues or pull requests, as `[owner/repo#12]`. `applies_to`, code, as
  `[src/page.ts]`.
- **Body:** a few lines, with the person's reasons.

If it changes what the software does, also change the requirement with
`manifest:feature`.

## Change a decision

Never delete one or rewrite its choice.

- **Accept** one when a person says yes: set `status: accepted`.
- **Reject** one: set `status: rejected`, and add the reason under **Rejected**.
- **Replace** one: write a new file with the same `topic` and
  `supersedes: <old id>`. Put the old choice and why it was dropped under
  **Rejected**. On the same date, add `-2` to the file's name. Set the old one to
  `status: superseded` only when the new one is accepted.

Tell the user about each decision that you proposed.

## Check

If `command -v mfd` succeeds, run `mfd check --offline <tree folder>` and fix what
it reports. Otherwise check IDs and quotes yourself, and report that `mfd check`
didn't run.
