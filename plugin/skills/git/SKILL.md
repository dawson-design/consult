---
name: git
description: "House rules for git and GitHub: committing a reviewed slice, history edits, force-push, conflicts, worktrees, and PR or issue text. Use when committing, rebasing, resolving conflicts, recovering work, force-pushing, or writing to GitHub."
---

# Git

## Iron law

Commit only when asked, and only the reviewed slice, staged by name. Don't
rewrite shared history or skip the recovery point.

## Rules

1. Check the tree, branch, and upstream state first, and stop on anything
   unexpected: the wrong branch, an unresolved merge, files you don't
   recognize.
2. Stage only named files for the slice, never `git add .` in a messy tree,
   and confirm the staged diff matches it. Leave unrelated changes unstaged,
   don't revert them, and name them in the report. Add no co-author,
   generated-by, or session-link trailers.
3. Create a branch, commit, or pull request only when asked. A request to
   commit on the default branch covers creating a topic branch first, named
   `feature/`, `fix/`, `refactor/`, or `chore/`; don't commit to `main` or
   `master`. When the new work is unrelated to the current topic branch,
   branch off the default and say so.
4. Before rewriting, deleting, or force-pushing, name a recovery point (a
   tag, branch, or reflog entry) and whether the branch is local, solo, or
   shared. Rewrite shared history only with explicit approval, and
   force-push with `--force-with-lease --force-if-includes`.
5. Resolve conflicts by keeping the intent of both sides, then run the
   checks. Confirm with `range-diff` or the log that the intended commits
   remain. For a generated file, resolve its source and regenerate it.
7. Each GitHub write needs an explicit request for that action. A direct
   command such as "create the PR" or "post this comment" covers that one
   write; approval doesn't carry over to a different write. Show PR, issue,
   and comment text before publishing, and never let a tool open an editor
   or send unreviewed text. Find which GitHub tool exists first (`gh`, a
   GitHub MCP server, or host tools). Word PR descriptions with
   `terse:pr-description` and review comments with `terse:pr-review` when
   they are installed.
8. Work on a branch in the main checkout. Create a worktree only when work
   must run in parallel with uncommitted changes there; put it outside the
   repository and remove it once its work is merged.

## Workflow

1. Check the tree, branch, and upstream (Rule 1).
2. Stage the slice by name and read the staged diff (Rule 2).
3. Run the project's linter, type checker, and formatter check.
4. Write the message: one change, subject under 72 characters.
5. Push or open a pull request only when asked (Rule 7).

## Done when

- The staged diff matches the slice, and unrelated changes are untouched
  and named.
- Nothing reached GitHub without a request for that write.
