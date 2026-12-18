---
name: pull-request
description: "Size and description rules for pull requests. Use when splitting work into pull requests, opening one, or editing its description."
---

# Pull requests

## Size

- **Choose the solution first.** The size limit affects delivery only. Don't pick
  a different design to make a PR smaller.
- **Under 1,000 changed lines.** Split larger work into PRs that each pass their
  checks. Go over the limit when splitting would make the change harder to review.
  Don't count lockfiles or generated files.

## Description

- **What changed, then why.** Open with one or two sentences. Say what the PR
  changes, then why. For a bug, say what went wrong and what caused it. For an
  improvement, say what is better than before. For a feature, say why the project
  needs it.
- **Details after the summary, as bullets.** One point per bullet, in about one
  line.
- **Only what the diff doesn't show.** Good bullets name a change in behavior, a
  decision and its reason, a risk, or a step someone must take. Don't list files
  or describe the code line by line.
- **Breaks and manual steps first.** Start the bullets with anything that breaks
  other code, changes stored data, or needs a step at deploy.
- **The final diff, not the work.** Compare the branch with its base. Leave out
  earlier attempts.
- **Length to match the PR.** A small fix needs the summary alone. One feature
  needs up to five bullets. Put the bullets under a few short headings when the PR
  makes several connected changes.

If the repository has a PR template, fill it in by these rules and delete
sections that don't apply.

## Wording

- **Literal verbs.** Write "the class stores the timeout", not "the class holds
  the timeout".
- **No selling.** Leave out words such as "comprehensive", "robust", and
  "seamless", and don't report that the tests pass.

Examples:

> Compare `startDate` with `endDate` in the booking check. The check compared
> `startDate` with itself, so it accepted bookings that end before they start.

> Retry failed webhook deliveries for up to 24 hours. Before, a delivery that
> failed once was never sent again, so customers missed events during short
> outages.
>
> - Run the migration before deploying. It adds a `webhook_attempts` table.
> - The wait between attempts grows from 1 minute to 1 hour.
