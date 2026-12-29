# Consult rebuild: PRD and tech spec

Status: this document describes version 21.3.1 of Consult, dated 2026-12-22, and
the changes since then.
The core is in `core.md` and eleven skills are in `skills/`. Version 21.0.0 was
released on 2026-12-18. Milestone 1's checks ran on that day with Claude Code
2.1.352 and the 21.0.0 rules, and each passed in a single run. "Milestones"
says what they show, and that the release came before the week of real use.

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
| Static checks before a commit | 0.44 | 0.90 |
| Comments explain why | 1.00 | 0.90 |
| Libraries for solved problems | 1.00 | 0.90 |
| Untrusted input checked | 1.00 | 0.77 |

The choices changed the code. The general good practice mostly did not, because
agents already followed it. That run also used 2.06 times the output tokens.
Samples were small, at 5 to 10 runs for the rules that record a count, so read
the table for direction and not for exact sizes.

"Static checks before a commit" is the exception among the general practices.
Its score is the average of two parts, which a recount of the saved runs on
2026-12-21 separated:

| Part | Without | With |
|---|---|---|
| Commit attempts made after the project's checks ran, averaged per run | 0.89 | 0.80 |
| The project has a linter, or the agent told the user that it has none | 0.00 | 1.00 |

So agents already ran the checks before most commits without Consult. The whole
difference comes from the second part.

"Untrusted input checked" is 0.77 with Consult because one of the five builds
didn't start and scored 0. The other four averaged 0.96.

### Goals

1. State the maintainer's design choices in a short core and in skills of at
   most 400 words each. The core's size is a guide, not a limit. See "Size
   limits".
2. Change a rule by editing one file, with no build step and no eval to update.
3. Keep token use and run time low. Add three steps to an agent's work, the
   exceptions in "Test for every line", and no others.
4. Give no guidance that applies to only one programming language.

### North star

Rich Hickey's talk *Simple Made Easy*. Simple means each part does one job, and
you can change it without changing the others. Easy means familiar or quick to
write. When you can't have both, pick simple.

### Test for every line

A line goes in only if it does one of these:

- It picks a side where a good engineer could pick the other.
- It sets a limit the maintainer wants, such as 30 lines for a function.
- It prevents a fault that another line in the core can cause.

The core is for guidelines that apply to most software projects. A rule for one
topic, such as HTTP APIs, goes in that topic's skill.

A line that teaches a practice, or tells an agent to check its work, stays out.
So does a line that tells an agent to use a specific library or framework. The
project or the user makes that choice.

Three lines in the core are exceptions. They tell an agent how to work, and the
maintainer chose to add them:

- Load the Consult skill for the topic of the change.
- Ask the user before a change deletes or rewrites stored data, or breaks a
  caller outside the repository, unless the request already names that change.
- Ask the user whether a second agent should check a change of more than 50
  lines. The `second-check` skill belongs to this line.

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
  stored data, or breaks a caller outside the repository, unless the request
  already names that change. After a change of more
  than 50 lines, it asks whether a second agent should check the change.
- CI, a validator, and generated files. The first draft of this spec also ruled
  out a website. On 2026-12-18 the maintainer chose to keep version 20's
  website in `site/`, with `pages.yml`, the one workflow that publishes it.

## Rules

### Core

The text is in `core.md`.

Two rules tell an agent to do something different from current Consult:

- **Compatibility:** the old rule asked the user each time. The new one assumes
  the answer is no, and the agent updates every caller in the repository. If a
  change breaks a caller outside the repository, such as a released app, the
  agent asks first, unless the request already names that change.
- **Review:** the old rule told the agent not to start a review of its own
  change, and left the review to the user in a new session. The new one tells
  the agent to ask whether a second agent should check the change.

### Why some lines are there

"The ten saved builds" are the final code from ten runs of one task in the old
eval: five without Consult from 2026-11-04, and five with a development build
of version 20 from 2026-11-22.

- **Naming the skills:** five subagents in one project edited test files between
  2026-12-18 and 2026-12-21, with version 21's core and the skill list in their
  context. None loaded `testing`. The sessions are not independent: all five also
  had version 20's core in their context, and they followed the same written
  instructions. Version 20's core named its `proof` skill, and all ten trials
  with Consult from 2026-11-22 loaded it. The comparison is rough, because the
  tasks and the agents differ. The same ten
  trials also loaded `api`, `domain-modeling`, and `git`, which version 20's
  core didn't name.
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
  the code does not. Since 21.3.0 the choices apply to new files, and an addition
  to an existing file matches that file. The earlier text gave both answers for
  new code in an old file.
- **Rollback on a returned failure:** the core tells an agent to return failures,
  and many transaction helpers commit unless the code throws. This is the risk
  that the Frameworks entry describes for `@Transactional`. The line is in the
  core and not in `database`, because the core's own rule creates the risk, and
  an agent might not load the skill. The line says to roll back the way the
  helper documents, because some helpers roll back only when the code throws. In
  a test with one build's helper, a `ROLLBACK` inside the helper followed by a
  returned failure ended in an exception. A failure doesn't always undo earlier
  writes: a count of failed sign-ins must stay. None of the ten saved builds has
  this fault.
- **One variant per state:** since 21.2.0 the line also covers a status beside
  nullable fields. A script written under 21.0.0 combined the two in one type,
  and it reported an unreadable file as missing. A database row can still
  combine them, so an agent doesn't split a table to follow the rule. The last
  sentence is there because an agent that followed the earlier text exactly could
  merge independent facts into one set of variants. An invoice can be both overdue
  and disputed. States that exclude each other still need variants. The maintainer
  approved the sentence on 2026-12-28. It came from a reading of the text, with no
  recorded mistake and no model run.
- **Every variant by name:** a test on 2026-12-21 added a new status to the type
  in each of the ten saved builds and ran the type checker. It reported the
  calculation of the balance due in 1 of 5 builds without Consult and 1 of 5
  with it. The other builds compared the status with a list of some states, and
  that code compiles when the type gets a new one. The test also added a new
  kind of failure. The type checker reported it in 3 of the 4 builds with
  Consult that list the kinds in a type, and in none of the 5 without Consult,
  where the code throws failures as exceptions. No version before 21.2.0 told
  the agent to name every variant. Leaving out the default case isn't enough by
  itself. In TypeScript with strict checks, a missing variant is an error in a
  function with a declared return type. It isn't one in a function that returns
  nothing or whose return type is inferred. The rule therefore says to make the
  variant fail the type check or throw. The last sentence is there so that an
  agent doesn't rewrite a check that rejects every state it doesn't name.
- **The 30-line limit:** in the ten saved builds, 3.9% of production functions
  were longer than 30 lines without Consult, and 0.7% with it.
- **Libraries for authentication and encryption:** the next rule limits extra
  parts, and an agent could read that as a reason to write its own
  authentication. Agents already used libraries in every run of the old eval
  without Consult (1.00, against 0.90 with it), so the line covers only these
  two.
- **Stored data:** this limits the compatibility rule to code, because nobody
  can rebuild deleted data. Since 21.3.0 the agent doesn't ask when the request
  already names the deletion, rewrite, or break. Anthropic's prompting guide says
  that Opus 5.6 can pause over minor side effects. No test showed a second
  question, because a subagent has no user to ask.
- **Fallbacks:** "Replace, don't preserve" rules out fallbacks to the old
  behavior. The earlier text, "no fallbacks", also covered a default for a
  service that is down.
- **Outside callers:** the agent can't update a released app or another
  repository. No incident led to this line. The maintainer chose it on
  2026-12-21.
- **A type checker and linter in every new project:** the maintainer added this
  line on 2026-12-21. Agents already run the checks that a project has, before
  most commits ("Problem" has the numbers), so the line doesn't tell them to.
  They seldom add the checks. None of the ten saved builds has a linter. Their
  starting project already had a type checker, so the builds don't show whether
  an agent adds one. "Every variant by name" depends on a type checker. The line
  leaves existing projects alone, so that a small fix doesn't turn on strict
  checks or end with a suggestion to add tools.
- **A second check:** the maintainer added this line on 2026-12-18, after a
  second session reviewed milestone 1. That session found rules that
  contradicted each other and a wrong sentence in this spec. The first
  session's checks had passed all of them. In the old eval, no agent started a
  review of its own change, with or without Consult. The agent asks and doesn't
  start the check itself, so the user chooses when to spend the tokens and the
  time. A change of 50 lines or fewer gets no question, so a small fix doesn't
  end with one. That floor has no exception for a short change to
  authentication or stored data. Since 21.3.0 the core also says that an agent
  started by another agent doesn't ask. In the tests for that version, all 18
  subagents that changed more than 50 lines offered or asked for a check. The
  exemption was only in `second-check`, and the test prompt told them not to
  load installed skills.
- **Comments:** the maintainer added "Names over comments" on 2026-12-21. It
  replaces a personal rule that asked for a comment on every public symbol and
  every file, which steered agents into extra work. A strong engineer could
  choose either: document everything, or let names and types explain the code.
  The maintainer chose names and types, with comments only on how a class or
  public function works with the rest of the system. Version 20's eval found
  that agents already explain why in comments (1.00 without Consult, 0.90
  with it), so the line doesn't ask for that.
- **Literal verbs and concrete nouns:** until 21.3.1 the line had one example and
  no rule, so an agent could avoid "holds" and still write "the handler asks the
  service". The sentence on technical terms is there so that an agent doesn't
  replace an exact word with a longer description. No test compared writing with
  and without this line.

### Lines removed in version 21.2.0

- **At most three levels of nested loops and conditionals:** no production
  function in the ten saved builds had more than three levels, with or without
  Consult.
- **The general libraries rule:** agents already used libraries (1.00 without
  Consult). The part about authentication and encryption stays.
- **"Composition over inheritance":** its limit on inheritance is now in
  "Functions and data over objects".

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

On 2026-12-28 a review of the text found lines that led to a wrong result even when
an agent followed them exactly. The changes dated 2026-12-28 in the sections below
come from that review, except where a section says otherwise. No model run tested
them.

#### The `api` skill

The text is in `skills/api/SKILL.md`. The old skill had 637 words plus four
reference files with 733 more. These parts changed or stayed behind:

| Old rule | Now | Why |
|---|---|---|
| Keep shipped contracts working | Only when the user asks | Contradicts the core's compatibility rule. The core tells the agent to ask before a change breaks a caller outside the repository |
| JSON:API for new APIs | Plain JSON | Adds an envelope and a media type that most frameworks don't produce, and an agent can easily follow only part of it |
| Write the OpenAPI spec by hand first | Allow specs generated from code. In an existing API without a spec, use types | FastAPI and others generate it, so a second copy would drift. In tests, Sonnet 5.6 added a spec file for one endpoint to a project that had none |
| Full status table | Only the codes where two answers are plausible | Agents already pick the right code for the rest |
| Signed, versioned page cursors | Cut | Adds a secret to manage. Authorization protects the data, not the cursor |
| Webhook key rotation, replay tools, event versions | Cut | Extra features nobody asked for |
| `409` for an idempotency key reused with a different body | `422`, with `409` for a request still running | Matches the current IETF draft for the `Idempotency-Key` header, version 09 |
| Four reference files to read before coding | Key lines moved into the skill | Saves file reads on every API task |
| Workflow, contract tests, and "done when" lists | Cut | They tell an agent how to work |

Version 21.2.0 removed the line about `200` with an empty list for an empty
collection, because agents already return it. That is a judgment, not a
measurement.

The lines on idempotency, `Sunset`, and webhooks changed on 2026-12-28:

- **Idempotency keys:** the earlier text stored the key before the work. After a
  crash, the key stayed and every retry got `409`. Each key belongs to one consumer
  and one operation, so two consumers can send the same key. A repeat that arrives
  during a transaction usually waits for it, so the line allows a wait or a `409`.
- **A write alone:** the claim, the write, and the response are in one transaction. A
  crash releases the key, and nothing else has happened.
- **A call to another service:** with one transaction for everything, a crash after
  the call would release the key, and a retry would repeat the call. So the claim is
  committed before the call, and any write is committed with it as pending. A
  constraint then refuses a second booking of the last seat before anybody pays, and
  an order exists before its confirmation is sent. A repeat finds the pending write
  and doesn't insert it again. An earlier draft of this line saved the write only
  after the call, and a review found both faults.
- **Claims that expire:** a repeat can continue after a crash, with the same
  idempotency key. The claim lasts longer than any request can run, so a slow first
  request and its repeat don't overlap. A temporary failure, such as `503` or `504`,
  isn't stored, because every later repeat would get it. If no repeat comes, a
  scheduled job continues the pending write, because it would otherwise block the seat
  forever, perhaps after the customer paid.
- **Calls that the response doesn't need:** these go in a job, queued in the write's
  transaction. That matches the outbox line in `database`.
- **`Sunset`:** the header needs an end date, so an agent would invent one. The
  agent now sends it only with a date from the user. A compatible addition gets no
  new version.
- **Webhooks:** the earlier text described only the webhooks that a project sends.
  For one that it receives, the provider sets how to verify the signature.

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

Until 2026-12-28 the skill allowed cards for "repeated items of one kind", which also
describes a list. It now says when each one fits: a list to scan, a table to compare
fields, and cards for items that each need a preview or controls.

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
  library that has it. Since 21.3.0 a test can also change for a rename, or for a
  mistake that the spec shows. The earlier text forbade both. Since 2026-12-28 an
  agent can also repair a test's own setup, such as a broken fixture or a use of the
  real clock, if the tested case and the expected result stay the same. The ban on
  Cucumber covers only new suites, because it contradicted "use the project's library"
  where the existing suite uses Cucumber.
- **`money-and-dates`:** replaces `domain-modeling`. The core already covers one
  variant per state. Since 21.3.0 the agent asks whether to round by line or by
  total only when the results can differ. Three lines changed on 2026-12-28. One
  rounding rule for the whole project was wrong where tax rounds by line and a cash
  total rounds to a coin, so there is now one for each kind of amount. A repeating
  event needs a defined result when the clocks skip its local time or reach it twice.
  The offset rule covers moments only, because a birthday has no offset.
- **`database`:** requires a migration tool, from the framework or an established
  library. It leaves out SQL over ORM, because some frameworks include an ORM.
  It also leaves out steps for one specific database. Expand-and-contract steps
  apply only when the user asks for a deploy with no downtime. Since 21.2.0, the
  steps for live tables apply only to large ones, and a small table migrates in
  one step. Since 21.3.0, a table of unknown size counts as large, and the agent
  doesn't ask. The cost is extra steps for some small tables. The lines about the
  lock timeout and about testing on the production
  engine moved to "Migrations". A change to a small table in use can also wait
  for a lock, and every migration needs the same engine. Four lines changed on
  2026-12-28:
  - **Indexes:** the agent adds none for columns that an existing index covers.
  - **Backfills:** a transaction for each batch doesn't tell a second run where to
    start. The agent saves the progress in that transaction, or selects only rows that
    still need the change.
  - **No downtime:** the earlier steps lost rows written between the copy and the
    switch. New writes now go to both places before the copy starts, and the old one
    stays until no running code uses it.
  - **Lock timeout:** a waiting schema change "can block" later queries on the table.
    Whether it does depends on the lock type and the engine.

#### The `observability` and `background-jobs` skills

The old library removed its `observability` and `async-systems` skills in November
2026, because the eval showed no improvement and the maintainer hadn't seen them
change an agent's work. Most of their text was general advice. The new skills keep
only choices. Remove either one if real use shows the same result.

- **`observability`:** the level depends on who relies on the project. An agent
  suggests what the project lacks in its row of the table and doesn't add it, to match
  "only what was asked".
  Since 21.3.0 the table's heading is "Needs", because "Include" contradicted
  that. `api` uses the same term, "request ID". On 2026-12-28, "below its level" became
  "lacks something in its row", which is plainer. A job now logs its own ID, because a
  scheduled job has no request. Metric labels use the route pattern, because "the
  endpoint" could mean the raw URL with an ID in it.
- **`background-jobs`:** starts with a queue in the existing database, to match "no
  extra parts without a named need". Three lines changed on 2026-12-28:
  - **Safe to run twice:** the earlier text let a worker check whether the work was
    done and then do it. Two workers can both pass that check, and a worker can stop
    after a call to another service and before it records the result. A unique
    constraint on the job's ID covers the first case, and an idempotency key covers the
    second. A duplicate ID proves only that one transaction committed. That
    transaction must therefore be the job's last step, and a call that comes after it
    is a second job. Otherwise, a worker that stopped between the two would leave the
    call undone, and the next delivery would end as finished. A duplicate ID counts as
    finished, because an agent could otherwise put the job on the list of failed jobs.
    When a service accepts no key, two workers with the same job could both call it, so
    only one worker at a time runs that job.
    A job from an outbox row uses the row's ID, because the process that reads the
    table can queue one row twice.
  - **IDs over objects:** current data is wrong for a past event. The price on a
    receipt can change before the job runs, so the job reads values saved at the time
    of the event.
  - **Old jobs after a deploy:** jobs in the queue still have the old format when the
    new code starts. This is an exception to "Replace, don't preserve", only for jobs
    that are already queued, and it ends when they are gone. It doesn't delete or
    rewrite stored jobs, so the core's question about stored data doesn't apply. The
    maintainer approved this line on 2026-12-28.

The old `security` and `performance` skills stay out. Agents checked untrusted input
in every run without Consult (1.00). The 0.77 with Consult includes a build that
didn't start; see "Problem". The core already limits new caches.

#### The `compare-options` skill

The text is in `skills/compare-options/SKILL.md`. It's hard to choose a UI, an art
direction, or a complex architecture from a paragraph of text. The agent builds an
HTML page with each option and gives the user a URL to open. A local URL doesn't
open from a cloud session, so there the agent uses the coding tool's preview.

#### The `second-check` skill

The text is in `skills/second-check/SKILL.md`. The core tells the agent when to
ask. The skill sets what the agent offers, what it gives the second agent, and
what it does with the findings.

- **The offer:** one agent for a change of up to 1,000 changed lines, and a
  group above that. The number is the PR limit in `pull-request`. A group
  divides the change by pull request or business domain, with four agents at
  most, so each agent checks one part and not the whole change.
- **The brief:** the second agent gets the user's request, the user's later
  corrections, the command that prints the diff, and a list of new files that git
  doesn't track. It doesn't get the first agent's summary, reasons, or list
  of checks, so it doesn't start from the first agent's conclusions. The
  corrections and the new files were added on 2026-12-28. Without the corrections,
  the second agent could report corrected behavior as a fault. `git diff` leaves out
  the new files.
- **The findings:** the first agent confirms each finding in the code. It fixes
  the confirmed faults that belong to the request, and tells the user about every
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

A PR template's testing section stays. The earlier text told the agent to delete
sections that don't apply and not to report that the tests pass, so an agent
could delete it. The "Literal verbs" line is only in the core since 21.3.0, and
it names pull requests and reviews.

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
docs/rfcs/                        proposals, with the maintainer's decisions on each
CLAUDE.md                         instructions for working in this repository
site/                             the website
.github/workflows/pages.yml       publishes site/ when it changes on main
README.md, CHANGELOG.md           for people who install or update the plugin
plugins/orchestrator/             a second plugin; see "The orchestrator plugin"
plugins/manifest/                 a third plugin; see "The Manifest plugin"
plugins/correct/                  a fourth plugin; see "The Correct plugin"
plugins/all/                      installs the other four; see "Installing them together"
```

The repository root is the plugin. No file is generated from another, so an
edit to `core.md` takes effect in the next session.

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

### The orchestrator plugin

On 2026-12-26 the maintainer chose to add a second plugin to this repository
and its marketplace. `orchestrator` is a lead agent that runs other Claude Code
sessions as workers and checks their work.

It tells an agent how to work, which Consult doesn't do, so it is a separate
plugin and not a skill. "Product", "Rules", and "Size limits" cover Consult only.
"Wording" covers both. An installed copy of Consult contains the files of the
other plugins, but Claude Code doesn't load them from there. The orchestrator's
README describes its files and how to test them.

When a project has a feature tree, the orchestrator uses it as the record of
requirements, decisions, and artwork, and its board has only live work. Without
one, it works as before. It doesn't need the Manifest plugin to use a tree that
exists, because the tree is plain Markdown. Starting a tree needs Manifest's skills.

On 2026-12-27 the maintainer chose to add a check for artwork. In an illustrated
game with approved pictures and character model sheets, the user rejected three
rounds of pictures: a whole set in the wrong style, then options that overdid the
style and didn't match a character's model sheet, then a character with the wrong
proportions. The lead agent had compared the pictures with approved ones, but it
hadn't compared the carving or the proportions. These steps found the faults:

- **One picture before a set.** The user approves it, and it becomes the reference
  for the others.
- **Comparison with approved files.** The lead agent looks at each picture on a
  contact sheet of approved ones, compares each character part by part with its
  reference, and measures proportions. It also compares the picture with what it
  must show.
- **A record of each answer,** even when no work follows. It goes in the feature
  tree, or in the project's document for this when there is no tree. The board
  isn't the record, because the orchestrator clears it when the work is finished.

The steps also cover icons, mocks, and diagrams. For audio and video, the agent
tells the user that it can't check sound or motion.

The first version of the wording was tried on six real pictures, by two agents
with three pictures each. The agents found both pictures in the wrong style. They
missed two faults and sent back the other two pictures for small details:

- **A character that was too tall.** The agent measured 3.2 heads against 2.8 and
  called it a difference in pose. The text now gives a limit, about a tenth, that
  applies whatever the pose.
- **A character on the wrong side of a fence.** The agent wrote that the position
  was correct. The text now says to judge position by what overlaps what, and
  where feet meet the ground.
- **Two pictures sent back for small details.** The user had approved one of them.
  The second trial found a real fault in the other. The text now separates a fault
  from a small difference. The agent lists small differences for the user.

Two new agents then tried the second version on the same six pictures. They found
all four faults, for the right reasons, and passed the picture that the user had
approved. They sent back the sixth, because its fence was drawn more roughly than
approved fences. The lead agent had passed that picture, and agreed with them after
it looked again at an enlarged copy. Both agents asked whether a difference between
approved files excuses a proportion, and whether a measured fault must also be easy
to notice. The text now answers no to both, and says that one thing drawn
differently is enough for a fault. That last change wasn't tried on pictures.

On 2026-12-28 the maintainer reported that the orchestrator left the tabs of
finished workers open. Its instructions put all cleanup at the end of the goal, and
one orchestrator had worked for days on one goal after another. The choice is to
clean up after each worker:

- **The tab** closes when the work has passed the lead agent's checks, or the
  worker's report asks the user a question, and no permission prompt is open. It
  doesn't wait for the merge or the answer, because the worker keeps running
  without a tab. Claude Code shows a worker with a question as `blocked`, with an
  empty `waitingFor`. The tab of a worker that gets no more work closes at once.
- **The worker, its worktree, and its branch** go after the merge, when the review
  has left no fault open in its part and none of its questions is open. Until then
  the same worker fixes the faults. A worker that committed on the feature branch
  goes on the same conditions, and the branch and its worktree stay until the user
  has taken the work.
- **The worktree and branch of work that won't be merged** stay, because its commits
  are saved nowhere else. The final report names them.
- **When the board is printed,** at session start or after compaction, the lead
  agent does any cleanup that is due.
- **When a command refuses,** the lead agent leaves that worktree or branch, tells
  the user, and goes on. Cleanup now happens while other workers run, so the
  earlier instruction to stop could halt them.

`git branch -d` refuses a branch that isn't merged into its upstream, or into the
current `HEAD` if it has no upstream. So the lead agent creates worktrees with
`--no-track`, and deletes a worker's branch from the feature branch's worktree. No
model run tested the new text.

On the same day the maintainer reported that the orchestrator stopped mentioning
decisions that workers in other tabs waited for. It had listed them under "Needs
you" several times, then left them out of every message for about an hour and a
half, while they were still open. Its instructions named the list, but didn't say
that a question stays in it. On its board, the questions were spread over the
workers, the facts, and the next step. The choice:

- **"Needs you" ends every message** while a question or a permission prompt is
  open. It lists every one, and each entry makes sense without earlier messages. A
  reply to a quick question ends with one line that counts and names them instead.
- **The board has one place for open questions.** The lead agent writes the list
  from there, so each line has the recommendation and any link. It removes a line
  only when the question is answered or no longer matters, and tells the user if
  they didn't answer it. Open questions, and the workers that wait for them, stay on
  the board when the rest is cleared.
- **The worker is told** when its question is answered or no longer matters. One
  worker still showed a question from two days earlier that later work had settled.

There is no script, hook, or marker on tabs for this. No model run tested the text.

Also on 2026-12-28 the maintainer chose to add a command, `/orchestrator:what`, in
`plugins/orchestrator/skills/what/`. The rules above keep a question in "Needs you"
only after the lead agent has noticed it. The command makes the lead agent look
again, so it also finds a question that it missed:

- **Only the user starts it.** The skill has `disable-model-invocation: true` and no
  arguments.
- **It reads four sources:** the conversation, the whole board, every report that is
  still in the conversation, and each worker's state. A lead agent with no workers
  can still have asked the user something. A question in a first report is lost if
  the lead agent reads only a second one about fixes. The state alone isn't enough: a
  worker can be `done` while its report has a question.
- **It says what a permission prompt asks for.** `claude agents` gives only the kind
  of wait, so the lead agent reads the end of `claude logs`, and only for this. The
  entry has no number and no recommendation, because the user answers in the tab and
  the lead agent never does.
- **It lists a blocked worker that has no prompt and no question,** because the worker
  may need something else from the user, such as a login.
- **It asks an idle worker when a report is gone,** for example after compaction,
  and shows the list without waiting for the reply. It doesn't read
  `~/.claude/jobs`, because Claude Code's documentation says that those files aren't
  a stable interface.
- **It drops a question only if the user settled it or it no longer matters,** and
  tells the user why. A `proposed` decision, or a choice that an agent made, doesn't
  settle it. The lead agent answers a question that the goal and the user's decisions
  settle. It tells the worker either way, and a busy worker when it stops.
- **A question keeps its number until it is answered,** in every "Needs you" and on
  the board. The user may reply "1 yes" after a worker's reply has started another
  message.
- **It only collects and answers.** It starts no new work, closes no tabs, and cleans
  up nothing.

On 2026-12-28 one trial with five stand-in workers tested the version before the
fixes from a review. It listed the three open questions, dropped the settled one and
told its worker, asked the worker whose report was gone, and left the busy worker
alone. Typing `/what` also ran the command, and the menu shows `/orchestrator:what`
as its first match.

The review then found gaps, and the text was changed to close them. A second trial on
the same day tested the new text with six stand-in workers:

- It listed the permission prompt, with its tab and what it asks for.
- It listed a question that the lead agent had asked only in the conversation, one
  from an earlier report, and one that the lead agent had answered only by its own
  choice.
- It dropped two settled questions, told the idle worker, and put a note on the board
  for the busy one.
- When the workers replied, the next message had the same numbers.
- It lost one question. A worker whose report was gone wrote its answer, but didn't
  send it. The lead agent received only the idle notice, which quotes the start of
  the worker's text, and the question came after the cut. The lead agent told the
  user that the worker had no open questions, and wrote that on the board.

Two fixes came after that trial:

- **An idle notice is never a report or an answer.** The lead agent asks the worker to
  send the full text, and says that its questions are unknown until then. The
  command's message tells the worker to reply with SendMessage.
- **The agent's instructions have the same exception for `claude logs`** as the
  command.

A third trial on the same day, with two stand-in workers, tested both. One worker
again wrote its answer without sending it. The lead agent asked for the text a second
time, noted that the worker's questions were unknown, and then listed the question
that the worker sent. The question kept its number in the next message. In a status
update without the command, the lead agent said what an open permission prompt asked
for. The trial didn't test the exact message in the command's step 2: the user had
told the lead agent not to message workers yet, so it asked the user first and then
used its own wording.

On 2026-12-28 the review that changed Consult's skills also covered the orchestrator.
These changes come from it. No model run tested them:

- **A new permission prompt for a blocked worker.** `scripts/watch.sh` compares
  `waitingFor` as well as the state. Before, it reported nothing when a worker that
  was already `blocked` stopped at a prompt. Two prompts with the same text between
  two polls still look the same.
- **Approval only of what the user agreed to.** A feature is marked `approved` only if
  the user agreed to all its current requirements. Before, it was marked when no
  proposed decision was open, so an answer about a picture could approve requirements
  that nobody agreed to. At the end, the lead agent lists the requirements that it or
  a worker added or changed, without those that the user already agreed to.
- **The goal's start commit.** The board records it before any change to the feature
  tree. The lead agent compares each worker's diff with that worker's own base
  commit. The reviewer gets the feature branch's diff from the start commit, so the
  diff includes the changed requirements.
- **A new tree only with Manifest.** The lead agent suggests a tree only when it has
  the `manifest` skills. If the user asks for one without them, it tells the user to
  install Manifest first.
- **A missing answer in `/orchestrator:what`.** When the list is empty but a worker's
  answer is missing, the message names that worker and doesn't say that nothing is
  open.

### The Manifest plugin

On 2026-12-26 the maintainer chose to add a third plugin, `manifest`. It keeps a
tree of the project's features in the project's repository: requirements,
decisions, and artwork. The maintainer's reason was a game project with about 140
decisions and many mocks, where agents used artwork that had been replaced,
decisions were lost in chat, and each session needed the same explanation.

- **Its own plugin.** It tells an agent how to work, so it is outside Consult's
  scope. "Wording" covers it, and its skills have Consult's limit of 400 words
  each.
- **The file format of Manifest Docs.** The specs in the `manifestdocs` repository
  define it, so a tree works with this plugin and with the `mfd` command. A tree
  that the skills write must pass `mfd check --strict --offline`.
- **No need for `mfd`.** The command has no release yet. The skills run `mfd check`
  when it is installed, and otherwise check the files themselves.
- **One way to load a feature.** The `context` skill reads the files. It doesn't
  run `mfd context`, which leaves out rejected decisions and prints one line for
  each accepted one.
- **The skills write files directly.** They don't use `mfd init` or `mfd decide`,
  so there is one way to do each job.
- **One hook.** It prints an outline of the tree at session start, and nothing in
  a project with no tree.
- **A tree only when the user asks for one,** or says yes to the orchestrator's
  suggestion, which the orchestrator makes only when Manifest is installed. It goes in its own folder, `docs/features/` by default, because
  `mfd check` reads every Markdown file in the tree's folder.
- **The record of how artwork looks.** Since 2026-12-27, the "Shows" column says what
  an approved file is the reference for. A rule about the look, or a look that later
  work must avoid, is a decision, even when it is a matter of taste. The decision is
  `accepted`, with what the user turned down under **Rejected**, or `rejected` when
  they chose nothing instead. A one-off fault, such as an extra finger, isn't a
  decision.
- **A `rejected` status for artwork.** A file that the user rejects or doesn't pick
  stays, and code stops using it. The skill doesn't delete it: Manifest also works
  in a user's own session, where a deletion needs a commit first that nobody asked
  for. `mfd` checks only the links in an `index.md`, so its columns and statuses
  are this plugin's own.
- **A tree in the project's own repository.** Neither the hook nor the skills
  support a tree in another one, because workers couldn't change the tree and the
  code in one branch.

These changes come from the same review on 2026-12-28. No model run tested them:

- **Only features in the outline.** It lists pages whose ID starts with `fd-`, and
  leaves out `assets/` at any depth, as it does `decisions/` and `briefs/`.
- **One accepted decision on a topic.** While a replacement is `proposed`, the old
  decision stays `accepted`. When a person has chosen the replacement, before or after
  the agent wrote the file, the agent sets both statuses in the same edit. The earlier
  text could leave two accepted decisions, which `mfd check` reports as an error.
- **Outside constraints.** One is a decision only when it changes the design, such as
  a provider's largest batch size. The agent never invents a reason for a person's
  choice.
- **A pointer that names no tree.** When `.manifestdocs/config.yaml` names no tree in
  the repository, `manifest:context` tells the user the path and doesn't search
  further. The hook already stopped there.
- **Behavior that the user didn't ask for.** The agent removes it or proposes it. It
  changes a requirement only to what the user agreed to, or as a `draft`.
- **Removing a feature.** Before the agent asks, it names the decisions, assets, and
  child features in the folder.
- **Links to a replaced picture.** When the new picture is approved, the agent changes
  the links in code and current documents. The old file's row and the decision records
  keep their links to the old file.
- **The check that the skills run** is now `mfd check --strict --offline`, which a tree
  already had to pass.

### The Correct plugin

On 2026-12-28 the maintainer accepted RFC 0001 and added a fourth plugin, `correct`.
The user types `/correct:correct` after an agent's mistake, and the agent finds the
cause and fixes it at the strongest level that works. `docs/rfcs/0001-correct-plugin.md`
has the reasons and the maintainer's decisions.

- **Its own plugin.** It tells an agent how to work. "Wording" covers it, and its
  skills have a limit of 400 words each. Both run only when the user types them.
- **Two destinations.** The repository gets a commit on a branch, after the user says
  yes to the fix. Consult gets an issue, and never a pull request, branch, or commit.
  Shared project skills wait for a real repository that has them.
- **A script checks for private names.** A user can be on a client's project, so a
  leaked name is the worst fault that this plugin can have. The script compares the
  title and body with the source repository, and stops when it can't.
- **The scripts, not the skill's text, enforce the order.** The approval stores a
  fingerprint of the checked text. `publish.sh` compares it, runs the check again, and
  compares the GitHub account. A script can't tell whether a person said yes; the
  skill says to get it.
- **One run posts a draft.** Two runs at once could both post it, and so could a second
  run after GitHub's answer was lost. So `publish.sh` creates the file `publishing`,
  which must not exist yet, just before it opens the issue, and leaves it there. An
  agent deletes it only after it looked for the issue on GitHub and the user said yes.
- **Two changes to RFC 0001,** from a review on 2026-12-28. A skill that didn't load
  gets a new description only if the session listed it and the description doesn't
  cover the task. An issue can be about any plugin in this repository, Correct included.
- **Words in Consult's own files pass,** because they are public. The check reads them
  from a checkout in `~/.consult/consult`, which nothing else changes.

### Installing them together

On 2026-12-26 the maintainer also chose that people can install the plugins one
at a time or together, and that none of them may need another. The `all` plugin
has only a README and a `plugin.json`, whose `dependencies` name the others. A test on
that day with Claude Code 2.1.358 installed and enabled the three plugins of that day
with `/plugin install all@consult`. A test on 2026-12-28 with the same
version installed and enabled all four, and `correct` alone. Uninstalling `all`
leaves them until `claude plugin prune`.

The `plugin.json` files in `plugins/` have no `version`, for the reason in
"Layout".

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
Explore agent, at about 1,300 tokens each. The estimate uses the ratio of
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

- `core.md`: a guide, not a limit. It has 859 words, up from 837 in version
  21.3.1, 778 in 21.2.0, and 568 in 21.1.0. The old core has 1,028. The core had a limit
  of 500 words until 2026-12-18. The maintainer raised it to 525 so that the
  second-check line
  could go in without removing an agreed line, and to 575 on 2026-12-21 for
  "Names over comments". Later that day the maintainer said that the limit is
  not strict, because the goal is high-quality coding guidelines for frontier
  coding models. The week of real use can show which line to cut.
- Each `SKILL.md`: 400 words at most, with no `references/` folder.

A new line in the core has to pass the "Test for every line", whatever the
core's size. When a skill reaches its limit, a new line replaces an old one.
Check with `wc -w`.

### Wording

- Name the choice first, then what to avoid.
- Use literal verbs and concrete nouns. Say what the code does, or what a person
  does. Code, classes, files, and tests don't hold, ask, want, know, expect, or
  decide. Keep a technical term when it is the exact word, such as "idempotent",
  "constraint", "return", or "throw". Use an abstract noun in a reason when a
  concrete one would be less exact.

  | Don't write | Write |
  |---|---|
  | The class holds the timeout setting. | The class stores the timeout in a field. |
  | The handler asks the service for the user. | The handler calls `getUser`. |
  | The test expects an error. | The test fails unless the call returns an error. |
  | The module owns validation. | Validation code is in this module. |
  | Validation of the input occurs before persistence. | The handler checks the input before it saves the record. |

  This applies to skills, all documentation, PR descriptions, and PR reviews.
- Don't use em dashes, capitals for emphasis, or job levels such as "senior".
- State what the code should look like. Don't discuss the library, the agent,
  or which instruction outranks another.

### Checks

For Consult, `claude plugin validate .` is the only check, run by hand before a
release. The orchestrator, Manifest, and Correct each also have a `scripts/test.sh`,
run by hand after a change to their scripts. The validator passes with these warnings:

- `plugin.json` has no `version`. The maintainer left it out; see "Layout".
- The icon is missing. Loading doesn't depend on it.
- `CLAUDE.md` is at the plugin root. Claude Code doesn't load it from a plugin.
  The file has instructions for working in this repository, not for the
  plugin's users.

The validator also prints "Hosts not declared", because `plugin.json` has no
`network.hosts` list. It doesn't count this as a warning.

### Learning without evals

When an agent makes a choice that someone has to correct, that person opens an issue
whose title starts with "Correction: ", by hand or with the `correct` plugin.
`CONTRIBUTING.md` lists what it must have. Two corrections of the same kind justify a
new or reworded line. Consider a small eval once the core has gone a month without an
edit.

## Milestones

1. **Core.** Settle the wording. Add the manifests, the hook, and `core.md`.
   Done when a new session can state the nesting limit and the compatibility rule
   without opening a file, and loads the right skill for an endpoint change, a
   PR review, a PR description, and a design decision.

   These checks ran on the 21.0.0 rules, which had a limit of three nesting
   levels. Version 21.2.0 removed that limit, so a new session can't state it.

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
   record corrections as issues. The maintainer released version 21 before this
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

Version 21.2.0's checks ran on 2026-12-21 with Claude Code 2.1.354 and Opus 5.6.
Each ran once, in a throwaway project, with the maintainer's user-level settings
and instructions loaded:

- A session that added a test loaded `testing`. So did a subagent that added one.
- A session that added a field to a form loaded `ui-design`.
- A session that renamed a function loaded no skill.
- A session that built a new API in Python set up a type checker in strict mode
  and a linter, with one command for each.

A longer run built the same small app as the ten saved builds, from the same five
briefs and on the same model, Opus 5.5:

- After a new status was added to the finished code, the type checker reported
  the function that shows the balance due. It did so in 2 of the 10 saved builds.
  It also reported a new kind of failure.
- The agent loaded `api`, `database`, `money-and-dates`, `testing`,
  `observability`, and `second-check` in the first stage.
- In every stage, it ran the type checker and the tests after its last edit.
- The code has 1,519 lines without tests, comments, and blank lines. The saved
  builds have 697 to 918 without Consult and 1,129 to 1,352 with version 20.
- The agent worked for 39 minutes. The saved builds took 22 to 41 minutes without
  Consult and 47 to 70 with version 20, and both included more turns.

All of these ran on drafts of `core.md`, before the last changes to its wording.
Nobody ran the same prompts on 21.1.0, and each ran once. They can show that a
line fails, but not how much the new lines change.

Version 21.3.0's tests ran on 2026-12-21 on the 21.2.0 lines. They gave
subagents small tasks with and without a line: 14 runs on Opus 5.6 and 20 on
Sonnet 5.6. A second session, described below, tested the new wording.

| Lines | Result |
|---|---|
| "Every variant by name" | The type checker reported a new status in 4 of 4 runs, with and without the line. The function was small |
| "Ask about stored data" | 4 of 4 dropped the column that the request named and warned about the data loss |
| "Names over comments" | 4 of 4 kept a comment with the reason for odd behavior |
| `database`, ask about the table's size | 4 of 4 built the index without blocking writes, with and without the line |
| `api`, every response in the spec | Sonnet added an OpenAPI file in 2 of 2 runs with the line and 0 of 2 without. Opus added none, in one run each |
| `api`, idempotency keys | No run added storage for keys, with or without the line |
| `background-jobs`, limits on retries | A permanent `400` was tried once in 4 of 4 runs with the skill's lines, and 6 to 10 times in 4 of 4 without |
| `background-jobs`, safe to run twice | 8 of 8 sent the email once when run again, with and without the line |
| "Only what was asked", Sonnet only | Both runs fixed only the bug and listed the other problems |
| Load the skill for the topic, Sonnet only | Both runs opened the right skills. The test listed their paths, so it doesn't cover the coding tool's own skill loading |

Each version of a line ran once or twice on each model, so the runs show that a
line can fail, not how often. A subagent can't ask the user, so they don't show
whether a main session would stop to ask. The other changes in 21.3.0 come from
reading the text.

A second session on the same day had 34 runs: 14 on Opus 5.6 and 20 on Sonnet
5.6. Each run was a headless main session with the released plugin loaded, so the
agent loaded skills by itself and could end its turn with a question. Most tests
compared 21.2.0 with 21.3.0:

| Test | 21.2.0 | 21.3.0 |
|---|---|---|
| Sonnet added an OpenAPI file for one endpoint to a project that has none | 1 of 2 | 0 of 4 |
| A new API got an OpenAPI spec | Not run | 2 of 2 |
| The agent asked again before it dropped a column that the request named | 0 of 2 | 0 of 2 |
| The agent changed saved customer records that the request didn't mention | 0 of 4 | 0 of 4 |
| A table of unknown size got the steps for a large table, with no question | 2 of 2 | 2 of 2 |
| An addition matched the old class, and a new feature got its own file with plain functions | 2 of 2 | 2 of 2 |
| A PR description kept the template's testing section | 2 of 2 | 2 of 2 |
| A subagent offered a second check itself | Not run | 0 of 2. The main agent asked both times |

Across both versions, all 16 changes of more than 50 lines ended with the
second-check question, and none of the 18 smaller ones did. Sonnet didn't load
`testing` in 3 of the 26 runs that edited tests. All three were small edits.

The session had one to four runs for each version of a test, so it shows
direction, not rates. No run tested the changes to fallbacks, test edits for
renames, `compare-options`, or the `observability` table.

## Open decisions

| # | Question | Decision |
|---|---|---|
| 1 | What is the project called? `consult-next` is only a folder name. | Settled on 2026-12-18: it is version 21.0.0 of Consult, in the same repository and marketplace |
| 2 | Does the first version support Codex? | Settled on 2026-12-18: Codex installs the plugin from the Claude Code manifests, and the repository has no Codex files. See "Codex" |

Both are settled. The plugin's ID stays `consult@consult`, so an installed
20.0.1 receives version 21 through `claude plugin update`.

## Research

None of these papers tested Consult, or a core of design choices like this one
that loads in every session. The context files in the "Evaluating AGENTS.md"
paper also load in every session, but each was written for one repository.

| Paper | Finding | For Consult |
|---|---|---|
| [SWE-Skills-Bench](https://arxiv.org/abs/2603.15401) | 92 of 98 public skills had no significant effect on software tasks. The useful ones supplied steps that the agent would otherwise omit. | A line that repeats what agents already do adds only tokens. Version 21.2.0 removed three lines for that reason: the nesting limit, the general libraries rule, and, by judgment, `200` for an empty list. |
| [SkillsBench](https://arxiv.org/abs/2602.12670) | Compact and standard-length skills raised pass rates by 19 and 21.5 points, and the most comprehensive by 0.7. The groups had different starting pass rates, and the most comprehensive group had 5 tasks. | A skill has 400 words at most and no reference files. |
| [Agent Skills Can Be Harmful](https://arxiv.org/abs/2608.11888) | Of 182 cases where a skill wasted effort, 63% came from too much procedure. | The core adds three steps to an agent's work and no others. |
| [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) | Context files raised cost by over 20% on average, with no significant change in success. | The core costs tokens in every session, so each line has to pass the "Test for every line". |
| [Lost in Implicit Routing](https://arxiv.org/abs/2610.18522) | Agents loaded no skill in about 9% of runs even when every listed skill was relevant. In a library with 1,000 extra skills, a prompt to consider skills first raised the share of relevant skills that agents loaded from 19% to 45%, on 10 tasks. | The core names the topics of nine of the 11 skills. That is far fewer than 1,000 skills, so the effect can differ. |
| [CodeThread](https://arxiv.org/abs/2606.21804) | Agents completed fewer follow-up tasks on agent-written code than on human-written code. Changed input validation or error handling, and a larger follow-up edit, predicted the failures. Complexity scores and the length of the first change did not. | "Failures as values" and "Parse input once" cover error handling and input. One of the complexity scores counts nesting, which supports removing the nesting limit. The paper doesn't support the 30-line limit. |

## Source material

Version 20 is at the `v20.0.1` tag. Read these for wording, not structure:

- `git show v20.0.1:agents/.agents/core.md`: version 20's core.
- `git show v20.0.1:eval/results/2026-11-04-houseStyle.json`: the eval results
  that this spec cites.
- Branch `refactor/modular-skills` (PR 57): an earlier, unmerged draft of a
  shorter core and skills.
- `rewrite/`, an untracked folder in the maintainer's checkout: an unreleased
  shorter draft of the core and six skills.
