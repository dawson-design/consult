# Consult rebuild: PRD and tech spec

Status: released as version 21.0.0 of Consult on 2026-12-18. The core is in
`core.md` and eleven skills are in `skills/`. Milestone 1's checks ran on
2026-12-18 with Claude Code 2.1.352, and each passed in a single run.
"Milestones" says what they show, and that the release came before the week of
real use.

This project is a small set of instructions for coding agents. It tells an
agent which design to pick when two or more good options exist. It also
sets the maintainer's style for pull requests, review comments, and questions
about design.
It was written in an empty repository and replaced version 20 of Consult, whose
rules ran to 12,336 words across a core and 11 skills.

In this document, "current Consult", "the old Consult", "the old core", "the old
eval", and "the old repository" mean version 20. It is at the `v20.0.1` tag of
this repository, with its eval.

The maintainer has agreed every rule in `core.md`. Rules marked **On hold**
need a yes before they go in.

## Product

### Problem

Current Consult mixes two kinds of rule: design choices, and instructions for
how an agent should test, review, commit, and report. The last published eval
(old repository, `eval/results/2026-11-04-houseStyle.json`) scored how often
the code followed each rule, with and without Consult.

| Rule | Without | With |
|---|---|---|
| Functional core | 0.00 | 1.00 |
| Expected errors returned as values | 0.00 | 1.00 |
| States as explicit variants | 0.20 | 1.00 |
| Contract written first | 0.00 | 0.88 |
| Code grouped by feature | 0.68 | 1.00 |
| Calculations free of side effects | 0.39 | 0.67 |
| Short functions, shallow nesting | 0.90 | 0.96 |
| Comments explain why | 1.00 | 0.90 |
| Libraries for solved problems | 1.00 | 0.90 |
| Untrusted input checked | 1.00 | 0.77 |

The choices changed the code. The general good practice did not, because agents
already followed it. That run also used 2.06 times the output tokens. Samples
were small, at 5 to 10 runs for the rules that record a count, so read the
table for direction and not for exact sizes.

### Goals

1. State the maintainer's design choices in a core of at most 575 words and skills
   of at most 400 words each.
2. Change a rule by editing one file, with no build step and no eval to update.
3. Keep token use and run time low. Add one step to an agent's work, the
   question about a second check, and no others.
4. Give no guidance that applies to only one programming language.

### North star

Rich Hickey's talk *Simple Made Easy*. Simple means each part does one job, and
you can change it without changing the others. Easy means familiar or quick to
write. When you can't have both, pick simple.

### Test for every line

A line goes in only if it does one of these:

- It picks a side where a good engineer could pick the other.
- It sets a limit the maintainer wants, such as nesting depth.

A line that teaches a practice, or tells an agent to check its work, stays out.
So does a line that tells an agent to use a specific library or framework. The
project or the user makes that choice.

The second-check line in the core and the `second-check` skill are the
exception. They tell an agent how to work, and the maintainer chose to add
them.

### Out of scope for the first version

- An eval suite. The rules will change often, and each change would
  mean updating the evals.
- Instructions for running tests, finding bugs in review, git, releases,
  documentation, or tickets. The `testing` skill covers which tests to write, not
  when to run them. The exceptions are `pull-request` and
  `pr-review`, which cover what goes into a PR and its review, and
  `second-check`, which covers a check by a second agent.
  Current coding agents already write working code and check it.
- Approval steps, required reports, and plan checkpoints. `compare-options` covers
  how to ask the user for a design decision, not when to stop for approval. The
  core has two exceptions. The agent asks before a change deletes or rewrites
  stored data. After a change of more than 50 lines, it asks whether a second
  agent should check the change.
- CI, a validator, and generated files. The first draft of this spec also ruled
  out a website. On 2026-12-18 the maintainer chose to keep version 20's
  website in `site/`, with `pages.yml`, the one workflow that publishes it.

## Rules

### Core

The text is in `core.md`.

Three rules differ from current Consult:

- **Compatibility:** the old rule asked the user each time. The new one assumes
  the answer is no.
- **Nesting:** the old limit was under three levels. The new one allows three.
- **Review:** the old rule told the agent not to start a review of its own
  change, and left the review to the user in a new session. The new one tells
  the agent to ask whether a second agent should check the change.

### Why some lines are there

- **Frameworks:** Spring, Angular, NestJS, and ASP.NET Core are built around
  injection containers and classes. In Spring, write controllers, transactions, and
  JPA entities the way its documentation shows. Write business rules as
  functions over immutable data. One example of the risk: `@Transactional` rolls back by default when a
  method throws an unchecked exception, but can commit when the method returns
  a failure value.
- **Folder layout:** Rails defines `app/models`, `app/controllers`, and the
  rest. In a Rails project, use that layout, and still name things with the
  words the business uses. Spring Boot doesn't require a layout, so grouping by domain applies
  there, even though many Spring projects use layer folders.
- **Older code:** agents copied the existing design in the old eval even
  without Consult. A rule that told them to copy it would add more code with the
  same mistakes. Written instructions show that someone chose a design; a pattern in
  the code does not.
- **Established libraries:** agents already used libraries in every run of the old
  eval without Consult (1.00, against 0.90 with it). The line is here because the
  next rule limits extra parts, and an agent could read that as a reason to write
  its own authentication.
- **Stored data:** this limits the compatibility rule to code, because nobody
  can rebuild deleted data.
- **A second check:** the maintainer added this line on 2026-12-18, after a
  second session reviewed milestone 1. That session found rules that
  contradicted each other and a wrong sentence in this spec. The first
  session's checks had passed all of them. In the old eval, no agent started a
  review of its own change, with or without Consult. The agent asks and doesn't
  start the check itself, so the user chooses when to spend the tokens and the
  time. A change of 50 lines or fewer gets no question, so a small fix doesn't
  end with one. That floor has no exception for a short change to
  authentication or stored data.
- **Comments:** the maintainer added "Names over comments" on 2026-12-21. It
  replaces a personal rule that asked for a comment on every public symbol and
  every file, which steered agents into extra work. A strong engineer could
  choose either: document everything, or let names and types explain the code.
  The maintainer chose names and types, with comments only on how a class or
  public function works with the rest of the system. Version 20's eval found
  that agents already explain why in comments (1.00 without Consult, 0.90
  with it), so the line doesn't ask for that.

### Core: on hold

Neither line has an eval result. Add one only if real use shows a need.

| # | Line |
|---|---|
| P7 | Pass collaborators and settings in, to a function or a constructor. Don't use globals or look them up inside the code. |
| P8 | Compute a value from data already held. Don't store a copy. |

### Skills

A skill lists the choices for one topic. The first version has eleven:

| Skill | Source |
|---|---|
| `api`, `ui-design` | The old library, trimmed |
| `database`, `money-and-dates`, `testing` | Short selections from the old `database`, `domain-modeling`, and `proof` skills |
| `observability`, `background-jobs` | Choices from the `observability` and `async-systems` skills in version 19.0.0 |
| `compare-options`, `pull-request`, `pr-review`, `second-check` | New |

#### The `api` skill

The text is in `skills/api/SKILL.md`. The old skill had 637 words plus four
reference files with 733 more. These parts changed or stayed behind:

| Old rule | Now | Why |
|---|---|---|
| Keep shipped contracts working | Only when the user asks | Contradicts the core's compatibility rule |
| JSON:API for new APIs | Plain JSON | Adds an envelope and a media type that most frameworks don't produce, and an agent can easily follow only part of it |
| Write the OpenAPI spec by hand first | Allow specs generated from code | FastAPI and others generate it, so a second copy would drift |
| Full status table | Only the codes where two answers are plausible | Agents already pick the right code for the rest |
| Signed, versioned page cursors | Cut | Adds a secret to manage. Authorization protects the data, not the cursor |
| Webhook key rotation, replay tools, event versions | Cut | Extra features nobody asked for |
| `409` for an idempotency key reused with a different body | `422`, with `409` for a request still running | Matches the current IETF draft for the `Idempotency-Key` header, version 09 |
| Four reference files to read before coding | Key lines moved into the skill | Saves file reads on every API task |
| Workflow, contract tests, and "done when" lists | Cut | They tell an agent how to work |

One line is an exception to the core: in an existing API, use the format it
already has. Without that line, new endpoints would return a different error
format from the existing ones.

#### The `ui-design` skill

The text is in `skills/ui-design/SKILL.md`. Design has few fixed rules, so the
skill separates defaults, which an agent can change to suit the product, from
accessibility requirements, which it can't. The first default is to check whether
the project already uses a design system. If it does, the agent follows that
system wherever it differs from the other defaults. The old skill had 460 words
plus two reference files with 627 more. These parts changed or stayed behind:

| Old rule | Now | Why |
|---|---|---|
| One primary action on every screen | Most screens | Editors and dashboards often need several |
| Squint test | Cut | An agent can't squint at a screen |
| Carbon for web tools, IBM Plex for type | Cut | The library doesn't name specific products. The platform guidelines from Apple and Google stay, because they describe the platform itself |
| Spacing in `px` | Multiples of 8, written in `rem` in CSS | `rem` follows the browser's font size setting; `px` doesn't. Apple platforms and Android use other units |
| No one-off CSS values at all | Prefer tokens | An agent would create a token for every value |
| Test with a screen reader | Cut | Agents can't run one, and it is an instruction for how to work |
| Look up WCAG and widget patterns online each time | Cut | Adds web requests to every UI task |
| Keyboard focus details for composite widgets, SVG roles, system color names | Cut | Agents already write these, and native elements avoid most of them |

#### The `pr-review` skill

The text is in `skills/pr-review/SKILL.md`. Agents write review comments that
are long, certain, and alike. The skill sets the maintainer's style instead:
questions and suggestions with varied openings, a request for context when a
choice looks wrong, and a suggested change for an obvious error.

- **Sources:** GitHub's documentation recommends one review for several
  comments. GitHub's blog recommends questions, reasons, and a clear difference
  between blockers and preferences. Google's review guide recommends labels for
  severity.
- **Difference from the sources:** GitHub's blog and Google both recommend
  specific praise. The skill leaves out general praise, because agents add it to
  most reviews.
- **Submitting:** the agent creates a pending review. The user submits it, writes
  the overall comment, and makes the approval decision.

#### The `testing`, `money-and-dates`, and `database` skills

- **`testing`:** selects the old choices about where to test and what to check. The
  old eval didn't score these choices, so they are the maintainer's preference.
  The old rules about failing tests first and proof reports stay behind. The skill
  names RSpec and Vitest only as examples of a style, so an agent can choose any
  library that has it.
- **`money-and-dates`:** replaces `domain-modeling`. The core already covers one
  variant per state.
- **`database`:** requires a migration tool, from the framework or an established
  library. It leaves out SQL over ORM, because some frameworks include an ORM.
  It also leaves out steps for one specific database. Expand-and-contract steps
  apply only when the user asks for a deploy with no downtime.

#### The `observability` and `background-jobs` skills

The old library removed its `observability` and `async-systems` skills in November
2026, because the eval showed no improvement and the maintainer hadn't seen them
change an agent's work. Most of their text was general advice. The new skills keep
only choices. Remove either one if real use shows the same result.

- **`observability`:** the level depends on who relies on the project. An agent
  suggests the next level and doesn't add it, to match "only what was asked".
- **`background-jobs`:** starts with a queue in the existing database, to match "no
  extra parts without a named need".

The old `security` and `performance` skills stay out. Agents checked untrusted input
in every run without Consult (1.00, against 0.77 with it). The core already limits
new caches.

#### The `compare-options` skill

The text is in `skills/compare-options/SKILL.md`. It's hard to choose a UI, an art
direction, or a complex architecture from a paragraph of text. The agent builds an
HTML page with each option and gives the user a URL to open.

#### The `second-check` skill

The text is in `skills/second-check/SKILL.md`. The core tells the agent when to
ask. The skill sets what the agent offers, what it gives the second agent, and
what it does with the findings.

- **The offer:** one agent for a change of up to 1,000 changed lines, and a
  group above that. The number is the PR limit in `pull-request`. A group
  divides the change by pull request or business domain, with four agents at
  most, so each agent checks one part and not the whole change.
- **The brief:** the second agent gets the user's request and the command that
  prints the diff. It doesn't get the first agent's summary, reasons, or list
  of checks, so it doesn't start from the first agent's conclusions.
- **The findings:** the first agent confirms each finding in the code. It fixes
  the ones that hold and belong to the request, and tells the user about every
  finding.
- **One round:** the agent asks once and doesn't ask again after it fixes the
  findings.

The old `code-review` skill stays behind. It told an agent how to find bugs.
This skill sets who checks a change and what they receive.

#### The `pull-request` skill

The text is in `skills/pull-request/SKILL.md`. A PR stays under 1,000 changed lines
unless splitting it would make the review harder. The limit affects delivery only:
the agent chooses the solution first, and then splits it.

Agents write descriptions that are long, list every file, and give the reason late
or not at all. The skill sets this order: what changed, why, then details as short
bullets. The length matches the size of the PR.

Leave out `scaffolding` too: most of it recommends specific frameworks and
tools. The other old skills
(`proof`, `code-review`, `git`, `release`, `documentation`, `issue-tracking`)
are instructions for how an agent works, so leave them out.

### Changes from the milestone 1 review

A second Claude Code session reviewed milestone 1 on 2026-12-18. These lines
changed as a result:

- **Domain-driven design:** "Domains over layers" no longer says "Use
  domain-driven design". That method's entity and aggregate classes combine
  functions and changing data, which "Functions and data over objects" forbids.
  The other sentences in the line state the choices.
- **Side effects:** the core now lists reads of a file, a cache, or a database
  with the writes. The earlier text allowed a function that calculates to query
  the database too.
- **Authentication:** `api` lists authentication with the work that middleware
  does. The earlier text put authorization in the route and didn't mention
  authentication. An agent could then authenticate inside each route, and a
  route without the call would be open.
- **Jobs and transactions:** `background-jobs` no longer allows queueing a job
  after the transaction commits. That is a write to two systems, and `database`
  replaces it with an outbox table.
- **Migration tests:** `database` says which engine to test migrations on. The
  earlier text told the agent to run the migration before shipping, which is an
  instruction to check its work.
- **`compare-options` description:** it starts with "Shows", not "Show".
  Anthropic's guide to writing skills asks for descriptions in the third person.
- **Subagents:** the `SubagentStart` hook skips the built-in Explore agent. See
  "Loading the core".

## Technical design

### Layout

```text
.claude-plugin/plugin.json        name, description
.claude-plugin/marketplace.json   lets Claude Code install from this repository
hooks/hooks.json                  sends core.md to sessions and subagents
core.md                           the always-on rules
skills/<name>/SKILL.md            topic rules, one folder per skill
docs/spec.md                      this document
docs/corrections.md               choices an agent got wrong in real use
CLAUDE.md                         instructions for working in this repository
site/                             the website
.github/workflows/pages.yml       publishes site/ when it changes on main
README.md, CHANGELOG.md           for people who install or update the plugin
```

The repository root is the plugin. No file is generated from another, so an
edit to `core.md` takes effect in the next session. `docs/corrections.md`
doesn't exist yet. Milestone 2 adds it with the first correction.

An installed copy contains every file in the repository, the website included.
Claude Code loads only the core and the skills into context. A commit that
changes only the website still counts as a new version of the plugin.

"Website" says what the site contains and when a change to the rules must also
change it.

`plugin.json` has no `version`. Claude Code then takes the version from the
commit hash, so each commit is a new version. An installed copy gets it from
`claude plugin update`, or from auto-update, which is off by default for most
marketplaces. A `version` string would keep installed copies on their cached
files until someone changed it. The release numbers are in `CHANGELOG.md` and
the git tags.

### Loading the core

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|clear|compact",
        "hooks": [
          { "type": "command", "command": "cat \"${CLAUDE_PLUGIN_ROOT}/core.md\"" }
        ]
      }
    ],
    "SubagentStart": [
      {
        "matcher": "^(?:[^E].*|E(?:[^x].*)?|Ex(?:[^p].*)?|Exp(?:[^l].*)?|Expl(?:[^o].*)?|Explo(?:[^r].*)?|Explor(?:[^e].*)?|Explore.+)?$",
        "hooks": [
          {
            "type": "command",
            "command": "jq -Rs '{hookSpecificOutput: {hookEventName: \"SubagentStart\", additionalContext: .}}' \"${CLAUDE_PLUGIN_ROOT}/core.md\""
          }
        ]
      }
    ]
  }
}
```

The `compact` matcher prints the core again after a long conversation is
summarized.

A subagent doesn't receive the text that a SessionStart hook prints. An
interactive session on Claude Code 2.1.352, with the old Consult installed,
showed this. A `general-purpose` subagent and a custom one had both `CLAUDE.md`
files and the skill list, but not the core. No saved output records that test.

The `SubagentStart` entry sends the core to every subagent except the built-in
Explore agent, at about 970 tokens each. The estimate uses the ratio of
characters to tokens that `claude plugin details` shows for the skills. Explore
can't edit files. Claude Code also starts it without the `CLAUDE.md` files, "to
keep research fast and inexpensive" in the words of its documentation. The Plan
agent starts without them too, but it receives the core, because the design
choices apply to a plan.

The matcher is a regular expression that accepts every agent name except
`Explore`. Claude Code reads a matcher as a JavaScript regular expression when
it has characters such as `^` or `(`. The shorter pattern `^(?!Explore$)` gives
the same answers there. Codex reads this file too, and its regular expressions
have no look-ahead: Codex 0.174.0 reported a parse error for that pattern at
each session start. The pattern in the file has one branch for each prefix of
"Explore", and each branch accepts the names that stop matching "Explore" at
that point. A test on 2026-12-18 ran both patterns on 16 agent names in
JavaScript, and they agreed on each one.

Claude Code adds a `SubagentStart` hook's output to the subagent's context only
when the output is JSON, so the command wraps `core.md` with `jq`. On a machine
without `jq`, the command fails and the subagent starts without the core.

`claude plugin details` counts no tokens for hooks. Its always-on figure, about
610 tokens for the list of skills, leaves the core out.

### Codex

The repository has no files for Codex. Codex reads
`.claude-plugin/marketplace.json` and `.claude-plugin/plugin.json`, so
`codex plugin marketplace add` and `codex plugin add consult@consult` install
this plugin as it is. A test on 2026-12-18 with Codex 0.174.0 and a separate
Codex home folder installed it both with and without Codex's own manifest
files. Without them, Codex's plugin list shows no display name, brand colour,
or starter prompts.

`codex plugin marketplace upgrade consult` updates an installed copy. In a
test on the same day, that command alone replaced an install of 20.0.1 from
the `v20.0.1` tag with the release branch's files. It needed no second
`codex plugin add`.

Version 20 had `.codex-plugin/plugin.json` and
`.agents/plugins/marketplace.json`. Both are removed, so one set of manifests
serves both tools.

Codex reads `hooks/hooks.json` as well. It asks the user to trust a plugin's
hook before it runs the hook.

### Website

`site/` has three pages, written by hand: the home page, `skills/`, and `why/`.
Version 20's Evidence page and its chart are removed, because no eval has run
on version 21. The home page and `why/` cite version 20's eval at the `v20.0.1`
tag.

Every sentence on the site states something that `core.md` or a skill says, or
a number that someone measured. The site quotes the core's opening, names each
core rule, describes each skill, and states the sizes. A change to any of those
also updates `site/`.

`why/` is the maintainer's essay. Its list of influences names only work that a
rule in version 21 draws on. These entries from version 20's list are removed:
Alistair Cockburn, Michael Feathers, John Hughes and Koen Claessen, Hillel
Wayne, Bill Wake, the guides to splitting stories, the three books on
typography, and IBM Carbon and GOV.UK.

### Size limits

- `core.md`: 575 words. The old core has 1,028. The limit was 500 until
  2026-12-18. The maintainer raised it to 525 so that the second-check line
  could go in without removing an agreed line, and to 575 on 2026-12-21 for
  "Names over comments". The week of real use can show which line to cut.
- Each `SKILL.md`: 400 words, with no `references/` folder.

When a file reaches its limit, a new line replaces an old one. Check with
`wc -w`.

### Wording

- Name the choice first, then what to avoid.
- Use literal verbs and concrete nouns. Say what the code does, or what a person
  does. Code, classes, files, and tests don't hold, ask, want, know, expect, or
  decide. Standard programming terms such as "return" and "throw" are fine.

  | Don't write | Write |
  |---|---|
  | The class holds the timeout setting. | The class stores the timeout in a field. |
  | The handler asks the service for the user. | The handler calls `getUser`. |
  | The test expects an error. | The test fails unless the call returns an error. |
  | The module owns validation. | Validation code is in this module. |

  This applies to skills, all documentation, PR descriptions, and PR reviews.
- Don't use em dashes, capitals for emphasis, or job levels such as "senior".
- State what the code should look like. Don't discuss the library, the agent,
  or which instruction outranks another.

### Checks

`claude plugin validate .` is the only check, run by hand before a release. It
passes with these warnings:

- `plugin.json` has no `version`. The maintainer left it out; see "Layout".
- The icon is missing. Loading doesn't depend on it.
- `CLAUDE.md` is at the plugin root. Claude Code doesn't load it from a plugin.
  The file has instructions for working in this repository, not for the
  plugin's users.

The validator also prints "Hosts not declared", because `plugin.json` has no
`network.hosts` list. It doesn't count this as a warning.

### Learning without evals

When an agent makes a choice the maintainer has to correct, add one line to
`docs/corrections.md` with the date, the agent's choice, and the right one. Two
corrections of the same kind justify a new or reworded line. Consider a small
eval once the core has gone a month without an edit.

## Milestones

1. **Core.** Settle the wording. Add the manifests, the hook, and `core.md`.
   Done when a new session can state the nesting limit and the compatibility rule
   without opening a file, and loads the right skill for an endpoint change, a
   PR review, a PR description, and a design decision.

   The checks were headless sessions on Fable 5.2, with the maintainer's
   user-level settings and instructions loaded. Each ran once and passed:

   - One session stated both rules with every tool turned off.
   - Four sessions each loaded the expected skill. Each stopped when the agent
     called the skill, so it shows that the skill loads, not what the agent
     then writes. The `compare-options` check ran again after its description
     changed. The other six skills have no such check, and no check shows that
     a skill stays unloaded for an unrelated task.
   - Two sessions started subagents. A `general-purpose` subagent quoted the
     nesting rule from the core in both. The second session ran with the
     matcher, and its Explore subagent had no such rule. A third session ran
     after the matcher lost its look-ahead, with the same result.
   - Three sessions checked the second-check rule, each with a task in a
     throwaway project. After a change of about 130 lines, the agent loaded
     `second-check` and ended its report with the question. After a one-line
     change, the agent didn't ask. The third session's prompt answered yes in
     advance. Its agent started a `general-purpose` subagent with the request
     in the user's words and a command that prints the diff, and without its
     own summary. It then fixed one finding, and listed six that it left and
     one that it couldn't confirm. No session changed more than 1,000 lines,
     so no check covers the offer of a group.
2. **Real use.** Use the released version on real projects for a week and
   record corrections. The maintainer released version 21 before this
   milestone, on 2026-12-18. Check how agents use the framework line: reword it
   if one cites it for a design that the framework doesn't call for. Count how
   often the second-check question gets a yes, and how many findings hold. Move
   the 50-line floor if the counts show it is wrong.
3. **Adjust.** Reword or cut lines based on the corrections. Consider a short skill
   for writing issues.
4. **Release.** Done on 2026-12-18, before milestones 2 and 3. Version 21.0.0
   replaced version 20 on `main` of the Consult repository, under the same
   plugin ID, `consult@consult`.

   A test on that day installed 20.0.1 into a separate config folder, replaced
   the marketplace's files with this tree, and ran `claude plugin update`. The
   command reported the update. The next session start printed the new core and
   listed 11 skills. The test's marketplace was a folder, not GitHub.

## Open decisions

| # | Question | Decision |
|---|---|---|
| 1 | What is the project called? `consult-next` is only a folder name. | Settled on 2026-12-18: it is version 21.0.0 of Consult, in the same repository and marketplace |
| 2 | Does the first version support Codex? | Settled on 2026-12-18: Codex installs the plugin from the Claude Code manifests, and the repository has no Codex files. See "Codex" |

Both are settled. The plugin's ID stays `consult@consult`, so an installed
20.0.1 receives version 21 through `claude plugin update`.

## Source material

Version 20 is at the `v20.0.1` tag. Read these for wording, not structure:

- `git show v20.0.1:agents/.agents/core.md`: version 20's core.
- `git show v20.0.1:eval/results/2026-11-04-houseStyle.json`: the eval results
  that this spec cites.
- Branch `refactor/modular-skills` (PR 57): an earlier, unmerged draft of a
  shorter core and skills.
- `rewrite/`, an untracked folder in the maintainer's checkout: an unreleased
  shorter draft of the core and six skills.
