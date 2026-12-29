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
- `plugins/orchestrator/`, `plugins/manifest/`, `plugins/correct/`, and
  `plugins/all/` are separate plugins, each with its own README. Consult's scope
  and size limits don't cover them. "Wording" does. No plugin may need another
  one, except `all`, which only installs the other four.
- After a change to the scripts of the orchestrator, Manifest, or Correct, run
  that plugin's `scripts/test.sh`. Manifest's and Correct's skills have at most
  400 words each, and Manifest's files keep the format that `mfd check` accepts.
