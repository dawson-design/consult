---
name: decision
description: "Records, accepts, rejects, or replaces a decision in the feature tree. Use in a project with a manifestdocs.yaml when someone chooses between real alternatives, sets a convention, rejects an approach, departs from a requirement, or finds an outside constraint that changes the design."
---

# Record a decision

Record it when anyone:

- picks between real alternatives
- fills a gap in a requirement, or departs from one
- sets a rule for later work, even about taste
- rejects an approach that later work must avoid
- finds an outside constraint that changes the design, such as a provider's
  largest batch size

Skip one-off faults, other preferences, and what the code shows. Never write
secrets or personal data.

## Format

Use the affected feature, the nearest parent of several, or the root. Read
its decisions, then write `<feature folder>/decisions/YYYY-MM-DD-<topic>.md`.

```markdown
---
id: dc-3f1a8c2
node: fd-7c2e41
title: "20 recipes per page"
status: accepted
topic: search-page-size
date: 2026-10-28
---

**Decision.** Search shows 20 recipes per page.

**Why.** Readers rarely scroll.

**Rejected.** Infinite scroll broke the back button.
```

- **`id`:** `dc-` and seven characters from `openssl rand -hex 4`. Search the
  tree for duplicates.
- **`node`:** the feature's ID.
- **`title`:** in double quotes, with `\"` for a quote.
- **`status`:** `accepted` only when a person made or confirmed it, with
  what they turned down under **Rejected**. `rejected` if they chose nothing
  instead. Your own choice is `proposed`: tell the user.
- **Optional:** `decided_by: <username>`, `source: [owner/repo#12]`,
  `applies_to: [src/page.ts]`.
- **Body:** a few lines: the person's words and reasons. Never invent a reason.

If the software's behavior changes, use `manifest:feature` too.

## Change a decision

Never rewrite its choice. Delete one only with its feature.

- **Accept** one when a person agrees, before or after you write it: set
  `accepted`. In the same edit, set any that it `supersedes` to `superseded`.
- **Reject** one: set `rejected`, with the reason under **Rejected**.
- **Replace** one: write a new file with the same `topic` and
  `supersedes: <old id>`. Put the old choice and why it was dropped under
  **Rejected**. On the same date, add `-2` to its name. While it is
  `proposed`, the old one stays `accepted`.

## Check

Run `mfd check --strict --offline <tree>`. Fix its findings in files you
changed, and report the rest. Without `mfd`, check IDs and quotes yourself, and
report that it didn't run.
