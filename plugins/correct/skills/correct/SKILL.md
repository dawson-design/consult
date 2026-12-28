---
name: correct
description: "Fixes the cause of an agent's mistake, here or with a Consult issue."
argument-hint: "<what was wrong> | scan"
disable-model-invocation: true
---

# Correct a mistake

Scripts: `${CLAUDE_PLUGIN_ROOT}/scripts/`

For `scan`, read recent reverts, fix commits, review comments, and only the sessions
that `sessions.sh` lists. List mistakes that happened at least twice. The user picks
one.

## Find the cause

`checkout.sh` prints the current Consult repository's folder. Only read it.

- **Old copy:** the current text covers the mistake, and the loaded copy lacks it.
  A different version alone isn't proof. Name the copy's folder, say how to update
  it, and stop. `claude plugin update` may not change `~/.claude/plugins/synced/`.
- **Skill not loaded:** change its description.
- **Rule not followed:** add a check, or reword it.
- **No rule:** add one.

## Pick the first destination that fits

- **This repository:** the fix names its files, commands, or tools.
- **Consult:** right in an unrelated project, in any language, and passes "Test
  for every line" in its `docs/spec.md`.
- **Orchestrator or Manifest:** right in an unrelated project, and that plugin's
  job.

## Fix this repository

Pick the first that works: one way to do the task, a type, a lint rule or CI check
whose message names the replacement, a test, a written rule.

Show the fix, any rule it deletes, and any CI cost. Change no file before a yes.
Then, on a non-default branch:

- Show that the check fails on the real mistake.
- Delete the written rule that it replaces, but never a decision in a feature
  tree (`manifestdocs.yaml`).
- Commit only the fix. Don't push.

If you may not edit files, brief a worker, which can't load this skill, with the
fix, mistake, check, and these steps.

## Draft a Consult issue

1. In the repository where the mistake happened, run `new-draft.sh <topic>`. Put
   the real example in the new folder's `evidence.md`.
2. Fill `draft.md` in generic terms. **What went wrong:** each step the agent took,
   and why it is wrong. **Example:** invented code with the same fault.
   **Expected:** with the reason. **Versions:** model, coding tool, plugin.
3. Search `dawson-design/consult` issues, open and closed, for "Correction:". Link
   one of the same kind.
4. Run `check-draft.sh <folder>`. Reword what it finds. Only the user allows terms.
5. Show the source repository, and the full title and body. After a yes:
   `approve.sh <folder> <fingerprint>`.
