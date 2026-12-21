---
name: compare-options
description: "Shows the user two to four options on an HTML page with a link. Use before asking the user to choose between UI designs, art directions, or complex code architectures."
---

# Compare options

When the user must choose between designs, build an HTML page that shows the
options, and give the user a URL to open it. Ask in plain text when the choice is
small enough to explain in a sentence or two.

## What to show

- **UI and art direction.** Build a mockup of each option, not a description of
  it. Use the project's real content, colors, and type. Make the controls work
  when the choice depends on how they behave.
- **Code architecture.** For each option, show a diagram of the parts and the data
  that moves between them, and a short code sample. Use the same example in every
  option, such as one request from start to finish.
- **Two to four options that differ in a way that matters.** Label them with
  letters from A, so the user can answer with one. Show them side by side where
  they fit.
- **A recommendation.** Say which option to pick, why, and its main cost. Put the
  cost of each other option next to it.

## How to share it

- **A URL the user can click.** Serve the page locally if the user can open a local
  URL. In a cloud session, use the coding tool's own preview or private page. Open
  the URL first to check that the page works.
- **Private by default.** Ask before publishing a page where other people can open
  it.
- **The question with the link.** Put the URL, the recommendation, and the question
  together in one short message.
- **Outside the project's commits.** Save the page in a temporary folder unless
  the user wants to keep it. Keep the server running until the user decides.
- **A record of the decision.** If the project has a decision log, add the chosen
  option and the reason.
