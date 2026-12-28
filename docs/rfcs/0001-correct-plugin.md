# RFC 0001: A `correct` plugin that sends each correction to the right place

- **Status:** Accepted
- **Author:** Alastair Dawson
- **Date:** 2026-12-28
- **Applies to:** a new plugin, `plugins/correct/`

## Decisions

The maintainer decided these on 2026-12-28. Where the text below differs, these apply.

- **Build rollout steps 1 to 3 now.** The project destination, step 4, waits for a real shared skills repository. The plugin doesn't read the `Shared skills:` line.
- **Consult gets issues only.** The plugin never opens a pull request, branch, or commit against the Consult repository, for any plugin in it. A second correction of the same kind is a new issue that links the first. The issue must describe in detail what went wrong. So a draft has no `change.patch`, and the script checks only the title and the body.
- **No label.** Someone outside the organization can't set one. The title starts with "Correction: ".
- **The orchestrator's suggestion comes later.** Open question 3 stays as recommended.
- **In a repository, a yes comes first.** The agent shows the fix and waits before it changes a file. `/correct:correct` then commits it on a branch, never the default one. `/correct:publish` handles only what leaves the repository.
- **Two tests for a line.** A line for Consult must pass "Test for every line". A line for the orchestrator or Manifest must be right in an unrelated project and belong to that plugin's job. The agent reads the current spec from its own checkout of Consult.
- **A decision in a feature tree stays,** even when a check replaces the rule. Other written rules that a check replaces are deleted.
- **The destination's own names pass:** `github.com`, `dawson-design`, and `consult`.
- **No configured GitHub account stops publishing.** The script says how to set one. It compares the account only, because an issue has no commit email.

## Summary

Add a fourth plugin, `correct`, with a command that the user runs after noticing an agent's mistake. The agent finds the cause, picks one of three destinations, and drafts the fix on the user's machine. The destinations are the repository, the skills that a project's repositories share, and Consult itself. A script checks every draft that leaves the repository for private names, and the user approves the exact text before anything is published.

## Problem

`docs/spec.md` has a plan for learning from real use: add a line to `docs/corrections.md` for each mistake, and change a rule after two of the same kind. That file doesn't exist yet, and the plan has three gaps:

- **It covers only Consult.** Many mistakes belong to one repository, or to a group of repositories with the same platform.
- **It ends in more text.** Nothing fails when an agent ignores a written rule. A type, a lint rule, or a test does fail.
- **It has no privacy step.** Consult is a public repository. A correction from a client's project can include internal names or code.

The idea of fixing a mistake at the strongest level comes from the `/correct` skill in Lauren Tan's [pstack](https://github.com/cursor/plugins/tree/main/pstack). pstack's version works on one repository and starts fixing at once. This one adds the three destinations, the local check, and the approval.

## Proposal

### Commands

| Command | What it does |
|---|---|
| `/correct:correct <what was wrong>` | Handles one mistake that the user names |
| `/correct:correct scan` | Finds mistakes that happened at least twice in this repository, and lists them for the user to pick from |
| `/correct:publish` | Publishes a draft that the user approved |

The skills set `disable-model-invocation`, so they run only when the user types them and add nothing to other sessions.

A scan reads recent reverts, fix commits, review comments, and the saved sessions of this repository. It doesn't open the sessions of another project.

### Step 1: Find the cause

A mistake doesn't always need a new rule.

| Cause | Fix |
|---|---|
| The installed plugin is out of date, and the current version covers the mistake | Update the plugin. Draft nothing |
| The rule is in a skill that didn't load | Change the skill's description, or the topics that the core names |
| The agent had the rule and didn't follow it | Reword the rule, or enforce it with a check |
| No rule covers it | Add one at the right level |

The first cause is real. A session on 2026-12-28 had Consult 19.0.0 loaded, six days after the release of 21.3.1.

### Step 2: Pick the destination

| Test | Destination |
|---|---|
| The fix names this repository's files, commands, or tools | Repository |
| It is true in the project's other repositories, because of their domain or platform | Project |
| It would be right in an unrelated project, in any language, and it passes the "Test for every line" in `docs/spec.md` | Consult, or the plugin in its repository that caused the mistake |

When two destinations fit, the agent picks the narrower one. A rule that is too narrow costs one more correction. A rule that is too broad affects every project. When the same correction appears in a second place, the agent suggests moving it up a level.

To find the project level, the agent reads one line in the repository's `CLAUDE.md`:

```markdown
Shared skills: <org>/<repo>
```

Without that line, it offers only the repository and Consult.

### Step 3: Draft the fix

In a repository, the agent uses the first of these that works:

1. **Structure.** Leave one way to do the task, and delete the old one.
2. **Types.** Make the wrong code fail the type check.
3. **A lint rule or a CI check.** Its message names what to use instead. If the pattern is already common, it fails only on new uses.
4. **A test** of the behavior.
5. **A written rule,** only when the choice needs judgment.

It runs each new check against the real mistake and confirms that the check fails. It then deletes any written rule that the check replaces. A check that raises the cost of CI or another paid service needs the user's explicit approval first.

At the project level, the fix is usually a shared lint rule or a skill. In Consult, it is a change to the text.

Every draft for Consult or a project records these fields:

| Field | Content |
|---|---|
| Task | What the agent was asked to do, in generic terms |
| Result | What the agent did |
| Expected | What it should have done |
| Cause | One of the four in step 1 |
| Versions | The model, the coding tool, and the plugin |

The first three fields are enough to build an eval case later. RFC 0002 uses them.

### Step 4: Check it on the user's machine

All work up to this point is local. The agent changes Consult or a shared skills repository in a separate checkout. That keeps files from the source repository out of the commit.

Drafts go in `~/.consult/corrections/<date>-<topic>/`:

- `draft.md` has the text to publish.
- `change.patch` has the change, if there is one.
- `evidence.md` has the real example. It is never published.

A script then compares everything that would be published with the source repository. It checks the title, body, patch, branch name, and commit messages for:

- names of the organization, repository, and hosts in the Git remotes
- file paths, and identifiers such as `camelCase` and `snake_case` names, that are in the source repository and not in the destination
- URLs, email addresses, and ticket numbers
- terms in the user's own list, `~/.consult/private-terms`

A match blocks publishing until the text changes or the user allows that term.

The script can't recognize an internal system that the text describes without naming. For that reason the user also reads the full text and approves it. Any edit after approval cancels the approval, and the script runs again.

A fix that stays in the repository skips this step.

### Step 5: Publish

`/correct:publish` runs only on an approved draft. Before it pushes, it shows the commit author's email and the GitHub account. It stops if either one differs from what the user configured for that destination. A commit from a work machine can otherwise put a work email in a public repository.

| Destination | First time | Same kind again |
|---|---|---|
| Repository | A commit on a branch | The same, at a stronger level |
| Project | A pull request | A pull request |
| Consult | An issue with the label `correction` | A pull request that cites both issues |

The Consult row keeps the spec's rule that two corrections justify a change. Issues replace `docs/corrections.md`, because pull requests from several projects would conflict in one file.

Some machines shouldn't push to a public repository at all. An approved draft can stay in its folder. Moving it to another machine is subject to the client's rules, even when its text is generic.

### Files

```text
plugins/correct/.claude-plugin/plugin.json
plugins/correct/README.md
plugins/correct/skills/correct/SKILL.md
plugins/correct/skills/publish/SKILL.md
plugins/correct/scripts/check-draft.sh
plugins/correct/scripts/test.sh
```

The same change adds the plugin to `marketplace.json` and to the `all` plugin, and records the decision in `docs/spec.md`. The plugin needs no other plugin.

## Alternatives considered

- **A skill in Consult.** The spec keeps instructions for how an agent works out of Consult. The orchestrator and Manifest are separate plugins for the same reason.
- **A part of the orchestrator.** Corrections also happen in sessions that the user leads directly.
- **Agents that file corrections by themselves.** The user is the one who knows that the result was wrong, and a public issue needs a person's approval.
- **A model as the only privacy check.** An agent that checks its own text can miss a name. A script gives the same answer each time.

## Risks

- **A private detail gets through.** The script finds names, and not descriptions. The user's approval is the last check.
- **Too many false matches.** If the script flags common words, users will allow everything. It starts with compound identifiers only.
- **Too many lint rules.** Each check adds work for people who edit the repository. The user picks which fixes to make.

## Rollout

1. Build the repository destination and the cause check. Try them on one game project.
2. Add `check-draft.sh` with tests that plant private names in each field that would be published. Every planted name must be found.
3. Add the Consult destination, and send three real corrections through it.
4. Add the project destination once a project has a shared skills repository.

## Open questions

| # | Question | Recommendation |
|---|---|---|
| 1 | Does the first Consult correction open an issue or a pull request? | An issue. It keeps the two-correction rule and avoids conflicts |
| 2 | Where do shared project skills live? | One repository per project, installed as a plugin. This needs a real project to test it |
| 3 | Should the orchestrator suggest `/correct:correct` when the user makes the same correction twice? | Yes, once, and only when the plugin is installed. Add it after step 3 of the rollout |
