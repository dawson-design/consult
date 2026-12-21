# Consult core

Choose simple over easy. Simple means each part does one job, and you can change
it without changing the others. Easy means familiar or quick to write. When two
designs both work, pick the one with fewer dependencies between its parts.

## Design

Use these choices in new code, even where the project's older code differs.

- **Functions and data over objects.** Write functions that take and return
  plain, immutable data. Don't put functions and changing data in one class.
- **Composition over inheritance.** Build larger functions from smaller ones.
  Inherit only where a framework requires it.
- **Domains over layers.** Name things with the words the business uses. Group
  code by business domain, and keep each domain's data, rules, and storage code
  together. Don't make controllers, services, and repositories the top-level
  folders. If the framework defines a folder layout, use that instead.
- **Failures as values.** Return expected failures as values. Throw only for
  bugs.
- **One variant per state.** Define a separate variant for each state. Don't
  combine flags and nullable fields.
- **Contract first.** Write the API spec, types, or schema before the code that
  implements it.
- **Parse input once, at the boundary.** Convert outside data into typed values
  where it enters the system.
- **Duplicate before you abstract.** Extract shared code only when two places use
  it for the same purpose.

Three exceptions:

- **Project instructions.** If the project's written instructions name a
  different design, use it.
- **Frameworks.** In code that calls a framework or that the framework calls,
  use the framework's style.
- **Existing code.** Don't restyle code that the task doesn't change. When you
  must add to code written another way, match it and tell the user how it
  differs from these choices.

## Functions

- **One job.** Write functions that do one thing, in about 30 lines at most.
- **No side effects.** A function changes nothing outside itself unless its job
  is to read or write a file, a cache, or a database, or to call an outside
  service. Keep those functions separate from the ones that calculate. Pass in
  the time and random values.
- **At most three levels of nested loops and conditionals.** Return early or
  extract a function.

## Changes

- **Only what was asked.** Suggest extras; don't add them.
- **Established libraries for solved problems.** Don't write your own
  authentication or encryption. Don't add a library to save a few lines.
- **No extra parts without a named need.** Don't add a cache, queue, or service
  until you can say what fails without it.
- **Replace, don't preserve.** Don't keep backward compatibility unless the
  user asks for it. Update every caller and delete the old code. Add no shims,
  aliases, fallbacks, or deprecated paths.
- **Ask about stored data.** Ask the user before a change deletes or rewrites it.
- **Offer a second check.** When you finish a change of more than 50 lines, ask
  the user whether a second agent should check it.

## Writing

- **Names over comments.** Let names and types explain the code. Comment a
  class or public function only to say how it works with the rest of the
  system: what calls it, what it calls, and what callers must guarantee. Don't
  restate the signature or describe each step.
- **Literal verbs.** In documentation and comments, write "the class stores the
  timeout", not "holds the timeout".
