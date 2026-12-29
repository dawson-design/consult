# Consult

Design choices for AI coding agents.

Consult is a small plugin. It tells a coding agent which design to pick when
two or more good options exist. It also sets a style for pull requests, review
comments, and questions about design.

It leaves out the steps that version 20 added to an agent's work: plan
checkpoints, stops for approval, a check for each requirement, and a closing
report. In version 20's eval, the design choices changed the code. The steps
didn't make more tasks pass: 10 of 10 passed without Consult and 9 of 10 with
it, and Consult used 2.06 times the output tokens. Version 21 keeps the
choices: 5,120 words, down from 12,336. No eval has run on version 21.

## What loads

- **The core** (`core.md`, 859 words) loads at the start of every session, and
  for each subagent except Explore. It has design choices, limits for
  functions, rules for changes, and two rules for writing. It also names the
  topics to load a skill for.
- **Eleven skills** load when their topic comes up. Each has at most 400
  words.

| Skill | Topic |
|---|---|
| `api` | HTTP endpoints, status codes, error bodies, pagination, webhooks |
| `background-jobs` | Jobs, queues, workers, scheduled tasks, retries |
| `compare-options` | Two to four options for the user, on an HTML page |
| `database` | Schemas, constraints, indexes, migrations |
| `money-and-dates` | Money, dates, times, and time zones |
| `observability` | Logs, request IDs, health checks, metrics, traces, alerts |
| `pr-review` | Wording and posting of review comments on a pull request |
| `pull-request` | Size and description of a pull request |
| `second-check` | A second agent's check of a finished change |
| `testing` | Test style, which tests to write, and what they check |
| `ui-design` | Design defaults and accessibility requirements |

The design choices apply to new files. Three things come before them: the
project's written instructions, a framework's own style, and files that already
exist.

## Install

Run each command inside Claude Code:

```
/plugin marketplace add dawson-design/consult
/plugin install consult@consult
```

A hook sends the core to subagents, and it needs `jq`. Without `jq`, a
subagent starts without the core. The main session doesn't need it.

In Codex:

```sh
codex plugin marketplace add dawson-design/consult
codex plugin add consult@consult
```

Codex installs the same files and asks you to trust Consult's hook.

## Update from version 20

In Claude Code:

```sh
claude plugin marketplace update consult
claude plugin update consult@consult
```

In Codex, one command replaces the installed files:

```sh
codex plugin marketplace upgrade consult
```

Read the [changelog](CHANGELOG.md) first. Version 21 removes eight skills. The
agent also no longer stops for plan approval, or before a migration, a new
dependency, or a push. Version 20 stays at the
[`v20.0.1` tag](https://github.com/dawson-design/consult/tree/v20.0.1).

## Change a rule

Edit `core.md` or one `SKILL.md`. Nothing is generated, so no build step
follows. The core's size is a guide, not a limit. Check the sizes and the
manifests by hand:

```sh
wc -w core.md skills/*/SKILL.md   # a skill: 400 words at most
claude plugin validate .
claude --plugin-dir .             # start a session on the working tree
```

[`docs/spec.md`](docs/spec.md) has the reason for each choice, the limits, and
the wording rules. `site/` is the website.

## Three more plugins

This repository has three more plugins for Claude Code. Each of the four works
alone, and installing Consult doesn't install the others.

| Plugin | What it is for |
|---|---|
| `consult` | Which design to pick for the code |
| [`orchestrator`](plugins/orchestrator/README.md) | A lead agent that agrees features with you, runs other Claude Code sessions as workers, and checks their work |
| [`manifest`](plugins/manifest/README.md) | A tree of the project's features in its repository: requirements, decisions, and approved artwork |
| [`correct`](plugins/correct/README.md) | A command that you type after an agent's mistake. It proposes a fix for the repository, or drafts a Consult issue for you to approve |

Together, on one project: you agree a feature with the orchestrator, and it reads
that feature's requirements and decisions from the tree. Its workers update the
tree, then write the code with Consult's design choices. The orchestrator compares
the result with the requirements, and shows you the decisions that the workers
proposed.

Install all four:

```
/plugin install all@consult
```

Or install one:

```
/plugin install orchestrator@consult
/plugin install manifest@consult
/plugin install correct@consult
```

## License

MIT
