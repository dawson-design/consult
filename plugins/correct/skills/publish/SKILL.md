---
name: publish
description: "Publishes one approved correction as an issue on the Consult repository."
argument-hint: "<draft folder>"
disable-model-invocation: true
---

# Publish a correction

Drafts are in `~/.consult/corrections/`. Publish the one that the user named. If
they named none, list the folders that have an `approved` file and no `published`
file, and let the user pick.

Run `${CLAUDE_PLUGIN_ROOT}/scripts/publish.sh <folder>`, and give the user the
issue's URL.

If it stops, tell the user why. Never publish another way, and don't fix the cause
yourself:

- **No approval, or an edit after it:** run `check-draft.sh <folder>` from the same
  scripts, and show the user the full title and body. After a yes, run
  `approve.sh <folder> <fingerprint>`.
- **No account, or another one:** the user picks the account. Give them the command
  that the script printed.
- **A private name:** reword it. The new text needs a new yes.
- **No source repository,** such as a removed worktree: put the path of another folder
  of the same repository in the draft's `source` file. Then get a new check and yes.
