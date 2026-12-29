---
name: testing
description: "Choices about test style, which tests to write, and what they check. Use when adding, changing, or deleting tests, or choosing a test library."
---

# Testing

## Style

- **`describe`, `context`, and `it` blocks over flat test functions.** When a
  language has several test libraries, choose one with this style, as in RSpec and
  Vitest, unless the project already uses another. If the language's usual tool has
  no such blocks, use it and keep the descriptive names.
- **One purpose per block.** `describe` names the feature, `context` the condition,
  and `it` the result. Without `context`, use a nested `describe` that starts with
  "when" or "with".
- **Plain code over Gherkin.** In a new suite, don't use Cucumber or
  `Given/When/Then` feature files.
- **Names that describe behavior.** The blocks read as one sentence: "booking, when
  it ends before it starts, returns an error", not `validateBooking 2`.

## Where to test

- **The boundary over internal functions.** Test through the API, command, or screen
  that callers use. Test a function by itself only when its logic has many cases,
  such as a parser, price calculation, or state machine.
- **Real dependencies over mocks.** Run the real database and code. Mock only
  services outside the project. Use fixed values for time, random numbers, and
  generated IDs.

## What to check

- **Expected values from the request or the spec.** Don't copy them from the code's
  output. A copy passes even when the code is wrong.
- **Results over calls.** Check the response, stored record, or sent message, not
  only that the code called a mock.
- **The whole result.** A check for "no error", a `200`, or one field passes with
  wrong data in the rest.
- **Failures that callers can get.** For each operation that can fail, check the
  error the caller receives.

## What to leave out

- **Tests that a removed feature is gone.** Delete its tests with it. Keep a test
  for a rejection that callers rely on, such as a `403`.
- **Tests of constants, simple getters, or the framework.**
- **Edits that make a failing test pass.** Change a test only for requested
  behavior, a rename, a mistake that the spec shows, or a fault in its setup, such
  as a broken fixture or the real clock. A setup fix leaves the tested case and
  expected result unchanged. Otherwise, fix the code.
