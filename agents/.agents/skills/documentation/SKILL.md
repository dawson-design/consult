---
name: documentation
description: "Writes or updates docs for existing code: READMEs, runbooks, API docs, and comments, linking the source of truth instead of restating it. Invoke with /consult:documentation when docs are the deliverable."
disable-model-invocation: true
---

# Documentation

## Iron law

Document only what needs prose, and keep docs near the code, contract, or
team that maintains them.

## Rules

2. Check whether the answer already lives in code, schema, tests, CLI help,
   OpenAPI, or a dashboard. Write only the missing context and link the
   source of truth; do not restate generated facts. Restate a fact only
   when its source cannot be linked and the fact is stable.
4. README is purpose, install and run, minimal usage, and links onward.
6. Delete stale docs you cannot fix now, or mark them with a tracked rewrite
   owner. Orphaned prose is misinformation.

## Workflow

1. Name the reader and the question the doc answers.
2. Find where the answer already lives (Rule 2), and link it.
3. Write only the missing context. When `~/.terse/voice.md` exists, follow
   it for tone and wording.
4. Delete or mark the stale docs you found on the way (Rule 6).

## Done when

- Every fact the doc states either links its source or is stable.
- No stale page you touched is left unmarked.
