# Project instruction templates

Use when writing a root instruction file, an `@AGENTS.md` import, or a
path-scoped rule. Fill each placeholder from the repository; delete a
section that would be empty rather than padding it.

## Root `CLAUDE.md` or `AGENTS.md`

```markdown
# <Project name>

<One sentence: what this repository is and who depends on it.>

## Commands

- Install: `<command>`
- Test: `<command>`; one test: `<command> <path>`
- Lint, format, typecheck: `<commands>`
- Run locally: `<command>`

## Decisions that differ from the house defaults

- <Topic>: <this repository's choice>, because <reason>.

## Known wrong defaults

| An agent writes | This project expects | Shown in |
|---|---|---|
| <default> | <expected> | `<path>` |

## Path-scoped rules

- `.claude/rules/<topic>.md` loads when files matching `<glob>` are read.
```

## `@AGENTS.md` import for cross-agent repositories

`CLAUDE.md` holds one line:

```markdown
@AGENTS.md
```

## Path-scoped rule

`.claude/rules/<topic>.md`:

```markdown
---
paths:
  - "<glob>"
---

# <Topic>

- <Constraint>, because <reason>.
```

## Leave out

- Directory layouts, dependency lists, and architecture tours that the code
  already shows.
- Advice a current model follows unprompted, such as "write clean code" or
  "handle errors".
- Anything a hook, permission, linter, or CI check already enforces.
- Emphasis in capitals.
