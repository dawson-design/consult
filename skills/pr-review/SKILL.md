---
name: pr-review
description: "Wording and posting rules for pull request review comments. Use when writing, drafting, or posting review comments on a pull request."
---

# Pull request review comments

## Wording

- **Questions and suggestions over verdicts.** Open with phrases such as
  "Could...", "Maybe...", "What happens if...", or "Is there a reason...". Vary
  them, so that one review doesn't repeat the same opening. Comment on the code,
  not the author.
- **Plain statements for obvious errors.** Don't turn a typo or a wrong variable
  into a question.
- **Ask when context may be missing.** Read the PR description, the linked
  issues, and the nearby code first. If they don't explain a choice that looks
  wrong, ask the author for the reason.
- **Give the reason.** Say what goes wrong and when. State a problem as fact only
  after confirming it in the code.
- **Say whether it blocks the merge.** A question can make a serious bug sound
  optional.
- **Two or three sentences.** Leave out headings, severity badges, general
  praise, and descriptions of what the code does.
- **Literal verbs.** Write "the class stores the timeout", not "the class holds
  the timeout".

Examples:

> Could we check that the file belongs to the signed-in user before deleting it?
> Right now, any signed-in user can delete any file by changing the ID in the
> URL. I'd fix this before merging.

> Is there a reason this call retries three times? `charge()` isn't idempotent,
> so a retry could bill a customer twice. I may be missing some context.

> This compares `startDate` with itself, so the check always passes.

## Posting

- **One problem per comment, on the exact line.** If it repeats, comment once and
  list the other places.
- **Suggested changes for obvious errors.** Use a `suggestion` block when the fix
  is small, certain, and complete within the selected lines, such as a typo, a
  wrong variable, or a missing `await`. For a larger fix, describe it or ask.
- **Only code the PR changes.** Skip anything the linter or CI reports.
- **One pending review.** Create it through the GitHub API without an `event`.
  The user then edits and submits it. `gh pr review` and `gh pr comment` publish
  at once.
- **The user writes the overall comment** and chooses whether to approve, comment,
  or request changes.
