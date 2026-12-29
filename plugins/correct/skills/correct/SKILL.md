---
name: correct
description: "Fixes an agent's mistake, or drafts a Consult issue."
argument-hint: "<mistake> | scan"
disable-model-invocation: true
---

# Correct

Scripts: `${CLAUDE_PLUGIN_ROOT}/scripts/`

For `scan`, list mistakes repeated in recent reverts, fix commits, review comments,
and only sessions from `sessions.sh`. The user picks one.

## Find the cause

`checkout.sh` prints the current Consult repository's folder. Only read it.

- **Old copy:** only the current text covers the mistake. A different version isn't
  proof. Name its folder, say how to update it, and stop. `claude plugin update` may
  skip `~/.claude/plugins/synced/`.
- **Skill not loaded:** change its description only if the session listed it and the
  description doesn't cover the task. Otherwise, name the cause or missing evidence,
  and stop.
- **Rule not followed:** add a check, or reword it.
- **No rule:** add one.

## Pick the first fitting destination

- **This repository:** the fix names its files, commands, or tools.
- **Consult:** right in an unrelated project, in any language, and passes "Test
  for every line" in its `docs/spec.md`.
- **Another plugin there, or Correct:** right in an unrelated project, and that
  plugin's job.

## Fix this repository

Pick the first that works: remove the code path that allowed the mistake, leaving one
way; a type; a lint or CI check that names the replacement; a test; a written rule.

Show the fix, any deleted rule or CI cost, and a written rule's old and new wording.
Change no file before a yes. Stop if the user refuses or wants read-only work.

On a non-default branch, show the check failing on the real mistake and passing after
the fix. Delete the written rule it replaces, never a feature tree's decision
(`manifestdocs.yaml`). Commit only the fix. Don't push.

Only if your instructions give edits to workers, brief one with the fix, mistake,
check, and these steps.

## Draft a Consult issue

1. In the mistake's repository, run `new-draft.sh <topic>`. Put the real example in
   its `evidence.md`.
2. Fill `draft.md` in generic terms. **What went wrong:** each step, and why it's
   wrong. **Example:** invented code, same fault. **Expected:** and why.
   **Versions:** model, coding tool, plugin.
3. Search open and closed `github.com/dawson-design/consult` issues for "Correction:".
   Link one of the same kind.
4. Run `check-draft.sh <folder>`. Reword what it finds. Only the user allows terms.
5. Show the source repository, allowed terms, and full title and body. After a yes:
   `approve.sh <folder> <fingerprint>`.
