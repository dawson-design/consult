# Consult

Read `docs/spec.md` before changing anything. It lists the decisions, the size
limits, the wording rules, and the milestones. The core is in `core.md`.

- Rules the spec marks **On hold** need the maintainer's yes before they go
  into `core.md`.
- Don't add an eval suite, CI, a build step, a validator, or generated files.
  `pages.yml`, which publishes `site/`, is the only workflow.
- Don't copy structure or process from version 20, which is at the `v20.0.1`
  tag. Use it for wording.
- The website in `site/` quotes the core's opening, names each core rule,
  describes each skill, and states the sizes. A change to any of those also
  updates `site/`.
- Follow "Wording" in `docs/spec.md` for skills, documentation, PR
  descriptions, and PR reviews.
- Record a changed decision in `docs/spec.md` in the same change.
- `plugins/orchestrator/` is a separate plugin with its own README. Consult's
  scope and size limits don't cover it. "Wording" does. After a change to its
  scripts, run `plugins/orchestrator/scripts/pane-test.sh`.
