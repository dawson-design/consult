---
name: instructions
description: "Audits and rewrites a project's agent instruction files (CLAUDE.md, AGENTS.md, .claude/rules) so each line loads only where it applies. Invoke with /consult:instructions when creating or trimming them."
disable-model-invocation: true
---

# Instructions

## Iron law

Each instruction lives in the first place that fits, and a line that a tool
enforces or a current model already follows is deleted.

## Rules

1. Place each line by the first test it passes:

   | If the line... | It goes in |
   |---|---|
   | can be enforced by a permission, hook, linter, formatter, or CI check | that tool, not prose |
   | says what a current model does unprompted, or what reading the code shows | nowhere: delete it |
   | applies to every repository | the user's global file or a plugin |
   | applies to one domain or task type across repositories | a skill |
   | applies to this whole repository | the root `CLAUDE.md` or `AGENTS.md` |
   | applies to one subtree or file type | a `.claude/rules/` file with `paths:`, or a `CLAUDE.md` in that subtree |
   | is one person's note | `CLAUDE.local.md` or auto-memory |

2. The root file stays under 500 words: commands first, then the decisions
   that differ from the house defaults, then known wrong defaults.
3. Record a mistake agents have made more than once as a row in a "Known
   wrong defaults" table: what the agent writes, what the project expects,
   and the file that shows it.
4. A repository other agents also read keeps its rules in `AGENTS.md`, and
   `CLAUDE.md` is a one-line `@AGENTS.md` import. Claude Code reads
   `AGENTS.md` only when no `CLAUDE.md` exists from the working directory
   up, so the import keeps the behavior explicit.
5. Write each rule as a plain constraint with its reason. No capitalized
   emphasis, and an absolute ("never") only with its scope.
6. A `paths:` rule loads when a matching file is read or edited, and after
   compaction only when one is touched again. A rule that must hold before
   the first file is opened stays in the root file.

## Workflow

1. Inventory every `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`,
   `.claude/rules/` file, and subdirectory instruction file, with its word
   count and whether it loads at launch or on demand.
2. Run each paragraph through Rule 1 and note its destination.
3. Propose the moves as one table (line, from, to, reason): deletions,
   `paths:` rules, subdirectory files, and settings or hooks.
4. Show the diff and wait for approval.
5. Write the approved changes from `references/template.md`, then run
   `/doctor` and fix what it flags about instruction files.

## Done when

- The root file is under 500 words and opens with the commands.
- No line repeats a tool's enforcement, a skill, or the global file.
- `/doctor` flags no oversized or contradictory instruction file.

## References

- `references/template.md`: read before writing a root instruction file, an
  `@AGENTS.md` import, or a path-scoped rule.
