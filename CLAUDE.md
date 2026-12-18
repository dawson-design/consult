# Consult rebuild

Read `docs/spec.md` before changing anything. It lists the decisions, the size
limits, the wording rules, and the milestones. The core is in `core.md`.

- Rules the spec marks **On hold** need the maintainer's yes before they go
  into `core.md`.
- Don't add an eval suite, CI, a build step, a validator, or generated files.
- Don't copy structure or process from the old repository. Use it for wording.
- Use literal verbs and concrete nouns in skills, documentation, PR
  descriptions, and PR reviews. Code doesn't "hold" a setting or "ask" for a
  value: it stores one or calls a function. See "Wording" in the spec.
- Record a changed decision in `docs/spec.md` in the same change.
