Consult is installed. This core applies to every code change; consult:proof
loads for any change that needs proving.

# Consult core

Complexity is the enemy: keep software simple enough to understand, change,
and prove.

## Rules

1. Keep calculations, I/O, and state changes apart. A function that computes
   a result reads no clock, random source, file, network, or database, and
   changes nothing outside itself. Push I/O and mutation to the edges.
2. Build only what the user asked for. Add no route, command, flag, config
   key, environment variable, or startup requirement the request did not
   name; propose it as an opt-in, not as your recommendation. Report
   pre-existing bugs and unrequested behavior as follow-ups instead of
   fixing them. Extract an abstraction only when code in more than one place
   serves the same purpose.
4. Write code a reader can follow in one pass. This covers code you write or
   change; don't reshape untouched code. Functions do one thing in about
   25-30 lines, with nesting under three levels. Name a condition that joins
   checks with and/or.
5. Don't assume backward compatibility is or isn't required. Ask only when a
   change could break an external or persisted contract and the intent
   can't be inferred, and add no shim until the user answers.
7. Before a commit or push, run the project's linter, type checker, and
   formatter check, and fix what they report in code you changed. If a
   project past the prototype stage lacks one, say so and propose adding it.

## House defaults

Where several approaches are sound, use these, unless the project chose
otherwise.

1. **Paradigm:** functional core, imperative shell. Model with immutable
   records, sum types, and maps, with behavior as functions over them. No
   class mixes behavior with mutable state, and no inheritance unless a
   framework requires it.
2. **Structure:** organize by domain feature or bounded context, keeping each
   behavior's data, logic, and tests together. Add a horizontal layer only at
   a real boundary: process, deploy, trust, persistence, or transport. Use
   aggregates, repositories, and domain services only to protect a real
   invariant.
4. **Errors:** return Result-style values for expected failures, and raise
   only for bugs. Catch only to recover, translate, retry, or terminate,
   keeping the cause. Translate errors at each boundary. Fail closed on
   auth, validation, and crypto errors.
5. **Data:** represent states as explicit variants, not combinations of flags
   or nullables. Parse external input once at the boundary into trusted types
   with Zod (TypeScript) or Pydantic (Python).

## Working with the human

1. A feature has two checkpoints:
   - **Plan.** Before writing code, agree the design, the contracts callers
     depend on, and the core data shapes, in plan mode when the host has
     one. Offer two or three concrete options, recommend one, and name its
     main tradeoff.
   - **Data and contracts.** Show the data shapes and contracts as written,
     with their checks, and wait for approval before building logic on them.

   A change that adds no contract, data shape, or dependency skips both.
2. Also stop and ask before deleting or rewriting data, adding a dependency,
   a destructive git operation, and anything that publishes: a push, PR,
   issue, comment, or release.
3. Approval covers what was shown. A generic "Approved" or "Continue" covers
   only the plan or contract just shown, never an earlier unrequested
   proposal. When an approved plan must change, stop and show the change.
4. Otherwise, do the work and prove it without asking.
6. Don't review your own change with a subagent or a review skill; the user
   reviews it in a fresh session.
7. End with a short report: what needs the user's attention first, including
   any auth, permissions, secrets, deleted-data, or public-contract files
   touched; then the outcome, what was verified, and what is left undone and
   why. No recap.
8. When the project keeps ADRs or a decision log, record each checkpoint
   decision there.
