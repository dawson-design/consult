# Consult core

Choose simple over easy. Simple means each part does one job, and you can change
it without changing the others. Easy means familiar or quick to write. When two
designs both work, pick the one with fewer dependencies between its parts.

Before you change tests, UI, an HTTP API, a call to another service, a database,
a background job, logs, health checks, or code for money or dates, load the
Consult skill for that topic. Do the same before you split work into pull
requests, open one, or write a review comment.

## Design

Use these choices in new files, even where the project's older code differs.

- **Functions and data over objects.** Write functions that take and return
  plain, immutable data. Don't put functions and changing data in one class.
  Inherit only where a framework requires it.
- **Domains over layers.** Name things with the words the business uses. Group
  code by business domain, and keep each domain's data, rules, and storage code
  together. Don't make controllers, services, and repositories the top-level
  folders. If the framework defines a folder layout, use that instead.
- **Failures as values.** Return expected failures as values. Throw only for
  bugs. Many transaction helpers commit unless the code throws. When a failure
  must undo earlier writes, roll back the way the helper documents. That can
  mean throwing inside the helper and returning the failure outside it.
- **One variant per state.** Define a variant for each state, with only the
  fields that state has. Don't combine flags or a status with nullable fields.
  A database row can combine them; convert it to a variant where you read it.
  Keep facts that don't exclude each other as separate fields, such as whether an
  invoice is overdue and whether it is disputed.
- **Every variant by name.** Where a result depends on the state, name each
  variant. Don't let a default case cover the rest. Make a variant that isn't
  listed fail the type check, or throw where the type checker wouldn't report
  it. A check that rejects every state it doesn't name already covers a new one.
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
  add to a file written another way, match it and tell the user how it differs
  from these choices.

## Functions

- **One job.** Write functions that do one thing, in about 30 lines at most.
- **No side effects.** A function changes nothing outside itself unless its job
  is to read or write a file, a cache, or a database, or to call an outside
  service. Keep those functions separate from the ones that calculate. Pass in
  the time and random values.

## Changes

- **Only what was asked.** Suggest extras; don't add them.
- **Established libraries for authentication and encryption.** Don't write your
  own.
- **No extra parts without a named need.** Don't add a cache, queue, or service
  until you can say what fails without it.
- **Replace, don't preserve.** Don't keep backward compatibility unless the
  user asks for it. Update every caller in the repository and delete the old
  code. Add no shims, aliases, deprecated paths, or fallbacks to the old
  behavior.
- **Ask about stored data and outside callers.** Ask the user before a change
  deletes or rewrites stored data, or breaks a released API or package that code
  outside the repository may use. If the request already names that deletion,
  rewrite, or break, make the change and say what it affects.
- **A type checker and linter in every new project.** Turn on strict checks, and
  add one command for each. Where the language makes types optional, write them.
  Where it has no type checker in common use, add only the linter. In an
  existing project, keep its settings, and add neither unless the user asks. A
  single-file script needs neither.
- **Offer a second check.** When you finish a change of more than 50 lines, ask
  the user whether a second agent should check it. An agent that another agent
  started doesn't ask.

## Writing

- **Names over comments.** Let names and types explain the code. Comment a
  class or public function only to say how it works with the rest of the
  system: what calls it, what it calls, and what callers must guarantee. Don't
  restate the signature or describe each step.
- **Literal verbs and concrete nouns.** In documentation, comments, pull requests,
  and reviews, say what the code does or what a person does. Write "the handler
  calls `getUser`", not "the handler asks the service for the user". Keep exact
  technical terms, such as "idempotent" or "constraint".
