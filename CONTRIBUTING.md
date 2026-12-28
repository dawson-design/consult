# Contributing

Consult is a set of text files: `core.md`, eleven `SKILL.md` files, and the
website in `site/`. Nothing is built or generated. The other plugins are in
`plugins/`, each with its own README.

## Rules

Read [`docs/spec.md`](docs/spec.md) first. It has the test that every line
must pass, the size limits, and the wording rules. A rule states a choice
between sound options, sets a limit, or prevents a fault that another rule can
cause. Apart from the three exceptions in the spec, it doesn't tell an agent how
to do its work.

Before you open a pull request:

```sh
wc -w core.md skills/*/SKILL.md   # a skill: 400 words at most
claude plugin validate .
```

For a change in `plugins/`, also run these for the plugin that you changed:

```sh
wc -w plugins/{manifest,correct}/skills/*/SKILL.md   # 400 words at most
claude plugin validate plugins/<name>
plugins/<name>/scripts/test.sh             # orchestrator, manifest, and correct
```

## The site

`site/` is static HTML, CSS, and JavaScript. GitHub Pages publishes it when it
changes on `main`. Preview it with:

```sh
python3 -m http.server --directory site
```

The site quotes the core's opening, names each core rule, describes each
skill, and states the sizes. A change to any of those also changes the site.

## Pull requests and bugs

- One change per pull request, on a `feature/`, `fix/`, or `refactor/` branch.
- Commit subjects under 72 characters, with no AI-attribution trailers.
- For a bug, open an issue with the coding tool and its version, the skill
  involved, the prompt, and what you expected.

## Corrections

A correction says that an agent made a wrong choice because of a rule here, or for
lack of one. Open an issue for it, not a pull request. Write it by hand, or with the
[`correct`](plugins/correct/README.md) plugin. The title starts with "Correction: ",
and the body has these sections:

| Section | Content |
|---|---|
| Task | What the agent was asked to do, in generic terms |
| What went wrong | In detail, what the agent did, in order, and why it is wrong |
| Example | Invented code or text that shows the same fault |
| Expected | What the agent should have done, and the reason |
| Proposed change | The line to add, reword, or remove |
| Cause | An old copy, a skill that didn't load, a rule that the agent didn't follow, or no rule |
| Versions | The model, the coding tool, and the plugin |

An issue without these details is closed. If an earlier issue describes the same
kind of mistake, link it: two of a kind justify a change. Leave out names, code, and
links from private projects, because issues are public.

Report a security issue as [`SECURITY.md`](SECURITY.md) describes, not in a
public issue.
