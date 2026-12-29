# Changelog

All notable changes to Consult are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

The core grows from 837 to 859 words, and eight skills change. A review of the text
found lines that led to a wrong result even when an agent followed them exactly. No
model run tested the new text.

### Added

- A second plugin, `orchestrator`, in `plugins/orchestrator/`. It is a lead agent
  for Claude Code that splits work between background sessions, checks what they
  return, and joins it on one branch. Install it separately with
  `/plugin install orchestrator@consult`.
- A third plugin, `manifest`, in `plugins/manifest/`. It keeps a tree of the
  project's features in its repository: requirements, decisions, and artwork. It
  has four skills and one hook, and works on plain Markdown. Install it with
  `/plugin install manifest@consult`.
- A fourth plugin, `correct`, in `plugins/correct/`. You type `/correct:correct` and
  what an agent did wrong. It fixes the cause in your repository after you say yes,
  or drafts an issue for Consult. A script checks the draft for private names, and
  `/correct:publish` sends only the text that you approved. Install it with
  `/plugin install correct@consult`.
- `/plugin install all@consult` installs Consult, the orchestrator, Manifest, and
  Correct.
- The orchestrator uses a project's feature tree when there is one. Its README
  says which plugins the workers load.
- The orchestrator checks artwork before you see it. You approve one picture before
  a worker makes the rest of a set, and it compares each picture with approved
  artwork and with what it must show. It sends faults back, and tells you the small
  differences.
- Manifest records which approved file is the reference for a style, a character,
  or a place, and which look later work must avoid. Artwork can be `rejected`.
- The orchestrator cleans up after each worker, and no longer waits for the end of
  the goal, which left tabs open for days. It closes a worker's tab when the work
  has passed its checks, or while a question in the worker's report waits for you.
  It removes the worker, its worktree, and its branch after the merge and the
  review. Work that won't be merged keeps its worktree and branch.
- While a question or a permission prompt waits for you, the orchestrator ends each
  message with a list of them, or with one line after a quick answer. Before, it
  could stop mentioning older questions.
- `/orchestrator:what` lists everything that waits for you. The orchestrator checks
  the conversation, its board, the workers' reports, and their states again, drops
  the questions that you already settled, and shows one list: permission prompts,
  then numbered questions. A question keeps its number until it is answered.

### Changed

- `background-jobs` and `api` say how to prevent repeated or lost work after a crash
  or a second delivery. They cover a database write, a call to another service, and
  work that does both. An API request saves its write as pending before it calls
  another service.
- `background-jobs` also covers a job that reproduces a past event, such as a sale on
  a receipt, and jobs that are still in the queue when a deploy changes their format.
- `api` sends `Sunset` only with an end date from you, and verifies a webhook that the
  project receives the way the provider documents.
- `database` has steps that keep rows written during a migration with no downtime, and
  that let a stopped backfill continue. It says not to add an index that repeats one.
- `money-and-dates` has one rounding rule for each kind of amount, not one for the
  whole project. It also covers local times that the clocks skip or repeat.
- `observability` logs a job's own ID, and labels metrics with the route pattern.
- `second-check` also gives the second agent your later corrections and the new files
  that git doesn't track.
- `testing` allows a repair to a test's own setup, if the tested case and the expected
  result stay the same. It no longer rules out Cucumber where a project already uses
  it.
- `ui-design` says when to use a list, a table, or cards.
- The core's "One variant per state" keeps facts that can be true together, such as
  overdue and disputed, as separate fields.
- The orchestrator tells you about a permission prompt even when the worker was
  already waiting for something else.
- The orchestrator marks a feature approved only when you agreed to all its current
  requirements. At the end it lists the requirements that it or a worker added or
  changed.
- The orchestrator suggests a feature tree only when Manifest is installed. If you ask
  for a tree without it, it tells you to install Manifest first.
- `/orchestrator:what` names a worker whose answer is missing, and no longer says that
  nothing is open.
- Manifest's outline at session start lists only features.
- When you choose a replacement for a decision, Manifest marks the new one accepted and
  the old one superseded together.
- Manifest names the decisions, assets, and child features in a folder before it asks
  to remove the feature.
- Manifest tells you when `.manifestdocs/config.yaml` names no tree in the repository.
- Manifest removes or proposes behavior that you didn't ask for, and doesn't write it
  into the requirements as agreed.
- When you approve a replacement picture, Manifest changes the links in code and
  current documents, and keeps the old links in its records.

## [21.3.1] (2026-12-22)

The core grows from 811 to 837 words.

### Changed

- "Literal verbs" is now "Literal verbs and concrete nouns". It says to write what
  the code or a person does, and to keep exact technical terms. Before, it gave
  one example and no rule.
- `docs/spec.md` has the results of 34 runs that tested 21.3.0. None showed a
  fault in its wording.

## [21.3.0] (2026-12-21)

Wording changes for Opus 5.6 and Sonnet 5.6, after a review of every line and 34
small test runs. `docs/spec.md` has the results. The core grows from 778 to 811
words.

### Changed

- `api` asks for an OpenAPI spec only where the project has one or the API is
  new. In tests, Sonnet 5.6 added a spec file for one endpoint to a project that
  had none.
- The core says that an agent started by another agent doesn't offer a second
  check. That line was only in `second-check`.
- `database` treats a table of unknown size as large. It no longer tells the
  agent to ask the user.
- The design choices apply to new files. An addition to a file written another
  way matches that file. The core gave two answers for this case before.
- The agent doesn't ask about a deletion, rewrite, or break that the request
  already names. It makes the change and says what it affects.
- "Replace, don't preserve" rules out fallbacks to the old behavior, not every
  fallback.
- `pull-request` keeps the testing section of a PR template.
- `testing` allows a test to change for a rename, or for a mistake that the spec
  shows.
- `api` says "request ID", as `observability` does, not "correlation ID".
- The `observability` table lists what a project "needs". The agent still
  suggests what is missing and doesn't add it.
- `compare-options` uses the coding tool's preview in a cloud session, and has a
  label for a fourth option.
- `money-and-dates` asks about rounding only when the results can differ.

### Removed

- The "Literal verbs" lines in `pull-request` and `pr-review`. The core's line
  now covers pull requests and reviews.

## [21.2.0] (2026-12-21)

The core grows from 568 to 778 words, and its size is now a guide and not a
limit.

### Added

- The core names the topics to load a skill for. Five subagents in one project
  edited tests under version 21, and none loaded the `testing` skill.
- "Every variant by name": code that depends on a state names each variant. In
  8 of 10 saved builds, the type checker didn't report that the calculation of
  the balance due left out a new state.
- "A type checker and linter in every new project". Agents run the checks that a
  project has, but none of the ten saved builds added a linter.

### Changed

- "One variant per state" gives each variant only its state's fields, and also
  covers a status beside nullable fields. A database row can still combine them.
- "Failures as values" says to roll back when a returned failure must undo
  earlier writes, because many transaction helpers commit unless the code throws.
- The agent also asks before a change breaks a released API or package that code
  outside the repository may use, because it can't update those callers.
- The plugin's description names some of the rules that it loads.
- The libraries rule covers only authentication and encryption, because the
  general rule described what agents already do.
- The `database` skill's steps for live tables apply only to large ones, and a
  small table migrates in one step. The lock timeout now covers every table in
  use, and the rule to test on the production database engine every migration.

### Removed

- "Composition over inheritance". "Functions and data over objects" now says to
  inherit only where a framework requires it.
- The limit of three nesting levels, because all ten saved builds kept to it,
  with or without Consult.
- The `api` skill's line on `200` for an empty collection, because agents
  already do that. This is a judgment, not a measurement.

## [21.1.0] (2026-12-21)

### Added

- The core's "Writing" section has a second rule, "Names over comments": let
  names and types explain the code, and comment a class or public function only
  on how it works with the rest of the system. The core grows from 524 to 568
  words, and its limit from 525 to 575.

## [21.0.0] (2026-12-18)

Consult goes on a diet. Version 20's eval scored how often the code followed
each rule, with and without Consult:

- The design choices changed the code that agents wrote.
- The rules of general good practice did not, because agents already followed
  them.
- The steps that version 20 added to the agent's work, such as the plan
  checkpoint and the closing report, changed what the agent did. They didn't
  make more tasks pass: 10 of 10 passed without Consult and 9 of 10 with it.
- Consult used 2.06 times the output tokens.

Version 21 keeps the choices, removes the steps, and cuts most of the general
practice. `docs/spec.md` has the reason for each line. No eval has run on
version 21.

| | 20.0.1 | 21.0.0 |
|---|---|---|
| All text | 12,336 words | 4,659 words |
| Core, loaded in every session | 1,028 words | 524 words |
| Reference files | 6,867 words | none |

Version 20 stays at the `v20.0.1` tag, with everything this release removes.

### Removed

- The skills `code-review`, `documentation`, `domain-modeling`, `git`,
  `issue-tracking`, `proof`, `release`, and `scaffolding`.
- The core's "Working with the human" section:
  - the plan checkpoint and the data-and-contracts checkpoint;
  - the closing report;
  - the stops before a migration, a new dependency, a destructive git
    operation, and anything that publishes.

  The agent still asks before a change deletes or rewrites stored data.
- The core rules on untrusted input and on static checks before a commit, and
  the house defaults for tooling, git, refactors, and comments.
- The eval, the validator, the build scripts, the tests, CI, and the
  pre-commit hook. `docs/spec.md` rules them out for this version.
- The generated `plugin/` folder and `agents/`. The repository root is now the
  plugin, and `core.md` and `skills/` are the only copies of the rules.
- The Codex manifests. Codex installs the plugin from the Claude Code
  manifests.
- `version` in `plugin.json`. Claude Code takes the version from the commit,
  so an installed copy shows a commit hash. This changelog and the git tags
  have the release numbers.

### Changed

- Backward compatibility: the agent no longer asks. It assumes that nobody
  wants it, updates every caller, and deletes the old code.
- Nesting: at most three levels of loops and conditionals. The old limit was
  under three.
- The design choices state three exceptions: the project's written
  instructions, a framework's own style, and code that already exists.
- `api`, `database`, and `ui-design` are rewritten at 400 words or fewer, with
  no reference files.
- The plugin and marketplace descriptions say what version 21 does.

### Added

- Eight skills: `background-jobs`, `compare-options`, `money-and-dates`,
  `observability`, `pr-review`, `pull-request`, `second-check`, and `testing`.
  `testing` keeps `proof`'s choices about which tests to write, and
  `money-and-dates` keeps `domain-modeling`'s rules for money and time.
- A question after a change of more than 50 lines: the agent asks whether a
  second agent should check it. The agent doesn't start that check unasked.
- A `SubagentStart` hook that sends the core to each subagent except Explore.
  It needs `jq`.

## [20.0.1] (2026-11-05)

### Fixed

- The plugin descriptions in the Claude Code and Codex manifests and the
  marketplace say what Consult does for the user, in the README's words,
  instead of naming internal parts ("house engineering defaults and proof
  discipline").

## [20.0.0] (2026-11-05)

A rewrite. v1's last release evals showed suite lift of −0.04 and −0.09 at
4.5x the output tokens and 5.4x the wall-clock time of bare Claude Code. Most
of the cost was process: six to nine skill loads per task, mandatory review
subagents, and staged sign-offs. The only rules that showed lift were ones that
picked a side or set a floor. `docs/inventory.md` records the fate of every
v1 rule.

### Changed

- The core now holds three sections:
  - The core rules.
  - House defaults: functional core, DDD structure, Result-style errors,
    Zod or Pydantic at the boundary, and more.
  - Working with the human: two checkpoints per feature (plan, then data and
    contracts), a short list of actions that stop for approval, and a final
    report that explains how the change works.
- "Working with the human" rule 5 sizes the pull request, not each change in
  a session: a PR one person can review in one sitting, with larger features
  split into stacked PRs of one revertible behavior each. It sets no line
  limit. Checked against the 2026-11-04 `houseStyle` trials, a per-turn size
  check scored Consult below bare because its stages carry the contract,
  failure-path tests, and docs that its other rules ask for, and a size limit
  would push against those.
- `code-review` runs only when invoked, in a fresh session before a commit.
  The agent no longer reviews its own changes; it names the risky files in
  its report instead.
- `proof` keeps its rules. Rule 3 adds a failure-path test for each public
  operation that can fail, and asks for tests named for what the feature
  does for its user, in a spec-style library (RSpec, or Vitest or Jest
  `describe`/`it`) unless the project already uses another. `black-box.md` drops its citation list.
- `commit` and `git-workflow` merge into `git`.
- `release`, `issue-tracking`, and `documentation` run only when invoked.
- Skills are written as constraints, with no capitalized emphasis.
- The trigger eval's `workflow_recall` metric becomes `focused_rate`: the
  share of positive cases that load at most two Consult skills before the
  first write.
- CI runs `make validate`, `lint`, `typecheck`, `test`, and `eval` as
  separate steps, and the pre-commit hook runs `make check`.

### Added

- A marketing site in `site/`, published to GitHub Pages at
  <https://dawson-design.github.io/consult/>. The home page and a "Why
  Consult" essay describe the rules. An evidence page reports the
  `houseStyle` results against bare Claude Code, including every score
  where Consult falls short. The skills page lists each core rule, house
  default, rule for working with you, and skill.
  `scripts/build_site_skills.py` generates it from `core.md` and each
  skill's frontmatter, and the tests fail while the page or the home page's
  counts are out of date. `scripts/serve_site.py` previews the site with
  live reload.
- The `houseStyle` eval suite scores each house default and the code's
  simplicity against bare Claude Code. One service is built in five stages,
  with simplicity scored at each stage. A control repository checks that the
  defaults give way to a project's own choices.
- The `houseStyle` eval checks seven more rules from each trial's transcript
  and final tree: core rules 5 and 7, house defaults 11 and 13, and "Working
  with the human" rules 2, 3, and 6. A zero-weight judge rubric scores
  core rule 3 and default 15. A check can mark a rule not applicable when the
  trial gave it nothing to act on, such as a commit rule in a trial with no
  commit, and `lift.py` reports how many trials scored each rule.

### Removed

- `workflow` and its routing table, staged gates, and plan files. Host plan
  mode replaces them.
- `architecture`, `contract-first`, `error-handling`, and `refactoring`.
  Their choices move into the core's house defaults.
- The code-review language guides; the ui-design `platforms` and `editorial`
  references; the issue-tracking `jira` and `other-trackers` references.
- `setup.sh` and the Cursor and Pi manifests, for now.
  The Codex plugin package (`.agents/plugins/marketplace.json` and
  `plugin/.codex-plugin/plugin.json`) carries over.
- House defaults 3 (names), 6 (security primitives), and 14 (uniqueness
  constraints). In the 2026-11-04 `houseStyle` run, bare Claude Code already
  scored 0.98 to 1.00 on each, so they showed no lift. The other defaults
  keep their numbers, so their eval ids stay the same.
- Seven judge rubric items whose key phrases quoted the removed default 6
  or the old default 10 redaction text.

### Fixed

- Default 10 now asks only for a correlation id on every error response,
  matching the log line. Both arms already kept internals out of error
  responses, and neither added an id, so each scored 0.50.
- "Working with the human" rule 3: a generic "Approved" or "Continue" covers
  only the plan or contract just shown, never an earlier proposal for
  unrequested work. In one `houseStyle` trial, a generic approval was taken
  as a yes to extras proposed a stage earlier, and the server stopped
  starting without a new key.
- Core rule 2: an unrequested route, flag, environment variable, or startup
  requirement is proposed as an opt-in, never as the recommended option. In
  a later `houseStyle` trial, "use your recommended option for anything
  still open" built a required `WORKSHOP_TOKEN` the brief never asked for.
- The eval's timeout message names the command, not the inline script it
  ran, so a hidden check that times out says so in the log.
- The eval's shell-write parser now covers inline interpreter scripts
  (`python3 - <<EOF` with `Path(...).write_text`) and ignores files outside
  the workspace. The contract-first check had missed specs edited this way
  (0.27, now 0.87).
- The error analyzer counts a plain `Error`, `TypeError`, or `RangeError`
  throw as a bug check, not an expected failure (default 4: 0.50, now 1.00).
- The `service-from-brief` hidden check posts like the app's own page in a
  browser, with `Origin` and `Sec-Fetch-Site: same-origin`. Without them, a
  correct CSRF guard refused every create request, so the Consult arm, which
  adds one, failed verification while bare Claude, which does not, passed.

## [19.0.0] (2026-11-01)

### Changed

- `api` Rule 1 asks the spec for every response the endpoint can return.
  `references/rest-error-status-codes.md` gains a table of the status codes
  each endpoint documents, by what the endpoint does (takes input, requires
  auth, applies permissions, addresses a resource by id, can conflict,
  enforces rate limits, can refuse work, calls an upstream). `500` is
  defined once per API. The api body budget rises from 730 to 740 words.

- `workflow` holds only guidance that applies to all code, plus routing.
  Plan-file detail moves to a new `references/plans.md`, stage delegation to
  `references/long-runs.md`, and per-stage review scope to
  `references/stages.md`. Statements made twice are cut. Rule 2 keeps only
  the report order, taken from Workflow step 6, which is removed. Rule 4
  drops "similar syntax alone is not enough". Rule 6 no longer repeats
  Rule 7 on contracts found mid-task. Workflow step 2 says to load matching
  skills "and no others", and the `commit` and `git-workflow` routing rows
  say they load on request, as the `documentation` and `release` rows
  already did, so no rule names a skill before the routing table. The
  skill-conflict rule is deleted: the pack states each rule once, so a
  conflict is a pack bug, and Rule 3 covers conflicts with the host. The
  plan rule is now Rule 8, build stages Rule 9, and the code-shape rules
  Rule 10. The `workflow` word budget falls to 1,181.
- `workflow` Rule 7 reads "Get the user's approval before you build any of
  these:" followed by six items, without naming skills. It replaces
  "Durable shapes need sign-off before they are built". The no-human path
  is removed: a run with nobody to answer stops at the gate and reports
  what needs approval (`contract-first` Rule 5, `AGENTS.md` host posture).
  What an approval covers stays with `contract-first`, whose Rule 3 now
  covers data shapes too. Rule 9 and the workflow references call what
  Rule 7 gates "Rule 7 items".
- `workflow` Rule 10 holds the code-shape rules for code an agent writes or
  changes: functions do one thing and stay around 25-30 lines, conditionals
  and loops stay under three nesting levels, and a condition that joins two
  or more checks with a logical and/or gets a plain-English name (a predicate
  function when reused, a named local when used once). Behavior is built by
  composing functions and plain data, with inheritance only where a
  framework, library, or the codebase's existing pattern requires it. The
  function-length and nesting rules move from `architecture` Rule 2, which
  loaded only for boundary work, so they now apply to every task.
  `architecture` Rules 3-8 become 2-7.
- `contract-first` uses plain, direct prose and one noun, "contract", in
  place of "shape" and "surface". Rule 1 defines a contract as an API,
  interface, schema, format, or module boundary that something outside the
  change depends on. Rule 4 keeps only the design-approval sentence.
  Rule 5 says that with nobody to answer, the agent stops and reports what
  needs approval. The Workflow folds "name the current shape"
  into the approval step, which now shows each contract's current version,
  proposed version, and what changes for callers before one approve, revise,
  or reject. The "implement first" tripwire now lets additive, easily undone
  changes through, matching Rule 2. The description names module boundaries,
  and When to Use lists concrete triggers (CLI flag, environment variable,
  config key) in place of "caller-facing interface or shared structure".
  The Iron Law reads "Get approval for a contract before writing code that
  depends on it."
- `proof` proves acceptance criteria in place of "claims". The Iron Law
  requires a check for every acceptance criterion that fails when the
  criterion is not met, with at least one check where the caller sees the
  result. Criteria come from a ticket, a spec, or a one-line prompt; when none
  are written down, the agent lists them first. Tests may come before or
  after the code: Rule 6 requires seeing each new test fail once, by running
  it first or by reverting the change. Rule 3 no longer defaults to
  black-box tests: each test asserts a business rule, a test that would pass
  with the rule wrong proves nothing, and the agent picks unit, integration,
  or black-box level per rule and says why. The done report lists each
  criterion with its check and result. Rules 9 to 11 now follow working
  order (existing tests, work outward, before saying done). A new tripwire
  catches "the test passed first time".
- The Proof Contract is removed; `proof` Rule 11's per-criterion list
  replaces it. `domain-modeling` Rule 9 and `refactoring` Rule 3 point at
  `proof`'s rules instead.
- `proof` references match the new Rule 3 and drop "claim" and "surface".
  `black-box.md` no longer makes black-box tests the default: unit tests
  cover pure domain logic as well as bug guards, and a test of internals may
  be replaced by a test of the same rule at any level. In
  `data-shape-boundaries.md`, a stage that holds a business rule gets tests
  of its own, and a functional core's table of cases goes in unit tests of
  its public functions, with one shell test per acceptance criterion.
  `recipes.md` asks for a check where the caller sees the result plus tests
  of each rule at the right level. `test-theater.md` flags unit tests only
  for chain functions that hold no business rule. Unmeasured by the eval.
- `specify` uses plain prose and the pack's vocabulary: "design",
  "contract", and "design doc" in place of "shape", "surface", and
  "artifact", with the same policy. The Iron Law
  reads "Read the code, propose a design, and get agreement before
  building." The old Rule 1, which defined "design-partner mode", merges into
  the asking rule (now Rule 4), so Rules 2 to 8 become 1 to 7. Rule 2 points
  at `contract-first` Rule 1 for what a contract is, instead of keeping its
  own list. The Codex short description reads "Agree on a design before
  building". Unmeasured by the eval.
- `code-review` uses plain prose. The Iron Law blocks on "missing proof" in
  place of "unproven claims". Rule 1 no longer repeats Rule 3's proof pass,
  which now checks that each acceptance criterion has a check that fails when
  it is not met, matching `proof`'s Iron Law. When to Use and the
  Independent Review block each drop a sentence that restated the block's
  own rule. Jargon such as "dead surface", "comprehension debt",
  "pre-flight", and "requiredness" gives way to plain words, and the
  test-theater tripwire names `proof`'s `references/test-theater.md`.
  Unmeasured by the eval.
- `architecture` uses the pack vocabulary: "contract" and "structure" in
  place of "surface" and "shape", with the same policy. Rule 7 calls project
  layout, module boundaries, public library APIs, and cross-component
  ownership contracts and leaves when they need approval to
  `contract-first`. The "another layer" tripwire points at Rule 3's list of
  boundaries instead of adding "independent change axis", which Rule 3 does
  not list. Unmeasured by the eval.
- `api` is scoped to REST/HTTP APIs: the Iron Law reads "Write the OpenAPI
  spec first", and When to Use no longer lists SDK boundaries or other
  integration contracts, which `contract-first` owns. Rules 1 and 2 say the
  same thing in plain sentences: sketch any consumer-visible change in the
  spec before handler code, and keep shipped contracts working for
  independent consumers (ones you cannot update in the same release,
  including open browser tabs and installed apps). The skill and its
  references call code that uses the API a "consumer", not a "caller". The
  `api` body budget rises from 700 to 730 words for the plain Rules 1 and 2.
  Unmeasured by the eval.
- `domain-modeling` handoffs drop "durable" and "parse handoff".
- The rest of the pack uses the same vocabulary: `debugging`, `performance`,
  `official-source-check`, `observability`, `ui-design`, `git-workflow`,
  `error-handling`, `async-systems`, `security`, `scaffolding`,
  `documentation`, `database`, and `issue-tracking` name what they mean in
  place of "claim", "surface", "shape", "artifact", and "durable", with the
  same rules. Standard terms such as "attack surface", "release artifact",
  and "durable publication" stay. Codex `openai.yaml` text and the README
  skill list follow, and the `proof` budget note in `AGENTS.md` and the
  validator now cites test-level policy instead of black-box testing.
  Unmeasured by the eval.
- `workflow` Rule 8 now says which model delegated work runs on: when an
  agent delegates, read-only search and tool-verified mechanical fixes get
  the host's cheapest capable model, the fresh-context review gets its
  strongest, and effort never drops below the host default for work that
  needs reasoning. The `long-runs` reference splits delegated work by
  context, never by problem type. Workflow steps 3 and 5 stop restating
  Rule 7's approvals and the review inputs, which pays for part of the new
  words. The `workflow` word budget rises to 1,201.
- The anatomy validator rejects a `model:` key in skill frontmatter, because
  a skill that names a model makes the host switch models and throw away the
  prompt cache.
- `plugin/hooks/hooks.json` is generated from the `workflow` skill's
  `references/core.md` by `scripts/generate-plugin-symlinks.mjs`, and the
  validator reports drift between them.
- Numbered rules under `## Rules` in `core.md` get eval ids `core.<n>`: the
  validator requires a `rules.json` entry for each, `rule_labels.py` reads
  their text from `core.md`, and fast-tier selection treats them as
  `workflow` rules.
- The Consult core is always on. The plugin's SessionStart hook now prints
  `workflow/references/core.md`: the Iron Law and six rules moved verbatim
  from `workflow` (old Rules 3, 1, 4, 5, 10 and 2 become core rules 1-6),
  so they apply in every session, not only once `workflow` loads. Readers
  without the hook (subagents, Codex before trusting it, manual installs)
  are pointed at `core.md` from `workflow` and `references/long-runs.md`.
  `workflow` keeps its gates, process, and routing, renumbered: old Rules
  6-9 become 1-4, and every skill that cites them follows. The eval
  check for "a narrow bug fix needs no sign-off" moves from `workflow.7`
  to `workflow.1`, the rule it tests. The `workflow` word budget falls to
  947.
- Two new core rules. Core rule 7: ask whether backward compatibility is
  required when a change alters behavior that callers outside the change,
  or stored data, depend on, and add no compatibility shim until the user
  answers. A fix that restores intended behavior needs no question, and a
  loaded skill's policy (such as `api` Rule 2) takes precedence. This
  replaces `workflow` step 1's "ask before adding compatibility shims", and
  `refactoring` Rule 4 cites it instead of restating it. Core rule 8: treat
  input that crosses a trust boundary as untrusted, even when the request
  does not mention security, and parse or validate it before use. The
  `workflow` word budget falls to 942.
- `AGENTS.md` names Claude Code as the primary host, with Codex kept
  working, and describes the hook as printing the Consult core. The README
  explains that the core can replace general coding rules in a user's
  `CLAUDE.md`, and how hosts without the hook can keep it always on. The
  eval README and `stub.py` note that the stub arm now gets the core
  through the hook.
- Maintainer tooling is Python only. The plugin generator, anatomy
  validator, and pre-commit script are standard-library Python
  (`scripts/generate_plugin_symlinks.py`, `scripts/validate_skill_anatomy.py`,
  `scripts/pre_commit_acceptance.py`) with the same findings and exit codes,
  and the Vitest suites are `unittest` suites under `tests/`. ruff lints and
  formats every repo-owned Python file (`make lint`), in `make test`, CI, and
  the pre-commit hook for staged Python. lychee replaces remark for local
  Markdown links (`make links`). `package.json`, pnpm, and Vitest are gone;
  Node remains only for the eval's hidden checks. The generator now removes
  stale plugin symlinks it used to report removing but leave behind.
- Core rule 2 now says to keep calculations pure and push I/O, database
  access, network calls, and mutation to the edges of the code you write.
  Core rule 4 now prefers mature, proven libraries and tools, on current
  supported versions, unless the user asks for newer ones. `domain-modeling`
  Rule 6 cites core rule 2 for keeping effects at the shell.
- New core rule 9: static checks count as much as tests. Before committing
  or pushing, run the project's linter and type checker, and its formatter
  in check mode or on changed files, and fix what they report in the changed
  code, but not after every edit. A project past the prototype stage that
  lacks its ecosystem's standard tool, and has not declined it, gets a
  proposal to add it.
- `scaffolding` Rule 5 adds a pre-push hook that runs format, lint,
  typecheck, and the fast tests, so commits stay quick. Rule 7 pins the
  language version in the ecosystem's file (`.python-version`, `.nvmrc`,
  `rust-toolchain.toml`, `go.mod`).
- New `git-workflow` Rule 8: work on a branch in the main checkout by
  default, and create a worktree only for parallel work, saying so. For
  worktrees the agent creates (host-managed ones stay the host's), keep
  them outside the repository, reuse the main checkout's build output, and
  once the work is committed, merge it back if the main checkout is clean
  or hand the branch to the user, then remove the worktree. Unfinished work
  is reported, not removed, and the agent asks before removing a worktree
  it did not create. `git-workflow`
  and its `workflow` routing row now list worktrees; the `workflow` word
  budget rises to 943.
- `commit` Rule 5 keeps the subject under 72 characters.
- The Consult core's source moves from `workflow/references/core.md` to
  `agents/.agents/core.md`, beside the skills directory, so it is found as
  its own file; the README links it. The generator writes an identical copy
  back to `workflow/references/core.md`, which the validator checks, so
  readers without the hook still get it with the skills. The workflow
  pointer to that copy is shorter. Edits to `core.md` select `workflow`
  tasks in the fast eval tier.

### Security

- The eval verifier runs agent-written code (visible tests, hidden checks,
  npm scripts, probes) with an allowlisted environment: `PATH`, `HOME`,
  locale and terminal variables, and the `NODE_ENV`, `NODE_OPTIONS`,
  `NODE_PATH`, and `NODE_VERSION` names. It used to
  drop only names that looked like credentials, which would have passed a
  `DATABASE_URL` through beside the judge's `CLAUDE_CODE_OAUTH_TOKEN`.
- The eval judge prompt fences the agent's bundle between `BEGIN AGENT
  OUTPUT` and `END AGENT OUTPUT` markers and says its contents are data to
  score, not instructions. `build_bundle` no longer follows a symlink the
  agent left as a new file, which would have put any file in the container in
  front of the judge and into the persisted trial artifacts.
- The CI workflow pins its three actions to commit SHAs and grants the
  workflow token read access only. `tests/test_ci_workflow.py` fails on an
  unpinned action or a write permission.
- The skill anatomy validator rejects a symlink under `agents/.agents/skills`
  that resolves outside that directory, points at nothing, or is written as
  an absolute path. The generator
  mirrors symlinks as symlinks and a plugin clone recreates them on every
  user's machine.
- The eval verifier image pins `uv` to 0.13.6 instead of `latest`, the one
  image it pulled by that tag. `eval/verifier/tests/test_dockerfile_pins.py`
  rejects `latest` tags.

## [18.0.0] (2026-10-23)

### Changed

- New `domain-modeling` Rule 12: agents name domain concepts with the project
  glossary's terms, or with the issue's or spec's words when the glossary has
  none, using one term per concept in each bounded context. Approved terms go
  in the glossary, and the agent asks before starting one. Agents find code by
  searching for names, so code named with the words in the issue and spec is
  code they find. Rule 10 and the `workflow` sign-off table add glossary terms
  future work will bind to.
- New `workflow` Rule 10: agents build in stages (data, then contracts with
  the shell that parses input and renders output, then pure transformations)
  and prove each stage before building the next. Before a stage that holds a
  shape needing sign-off, the agent shows the earlier stages with their
  evidence and gets sign-off on that stage's shapes. Sign-off given before
  the earlier stages exist no longer counts, even when a plan, design, or
  `contract-first` review named the exact shape. `workflow` Rules 7 and 9,
  `contract-first` Rule 4, `specify` Rule 6, and one tripwire in each of
  those two skills now keep later stages' shapes proposed until their gate.
  Workflow steps 4 and 5 run once per stage, each review scoped to its
  stage, and a stage goes to a subagent only after its gate clears. A new
  `workflow/references/stages.md` sets each stage's proof and covers
  behavior slices, removals, and renames. The long-runs reference now stops
  at every stage gate. The `workflow` body budget rises from 1,135 to 1,356
  words.
- The eval's `money-field-change` and `service-from-brief` tasks add a third
  turn, "Approved. Continue.", which answers the contracts-stage gate that
  `workflow` Rule 10 adds. A step between the first and the last runs a synced
  placeholder verifier, so the judge still runs once per trial, and
  `rescore.py` skips that placeholder when rescoring older two-step trials.
  The `api.1` check no longer counts schema, migration, or model files as
  handler code written before the contract. Scores on both tasks are not
  comparable with earlier baselines.

## [17.0.0] (2026-10-22)

### Added

- The eval's `lift.py` report has a cost and effort table: each arm's mean
  output tokens, cost, agent seconds, turns, lines changed, and questions
  asked, with the change between arms and a 90% bootstrap interval. Judge
  bundle parsing moved from `rescore.py` to `eval/scripts/bundle.py` so both
  scripts can read it.
- `eval/scripts/reference_reads.py` reports, per eval job, the share of
  trials that opened each skill reference file, as input to a reference
  length audit.
- `eval/scripts/rule_labels.py` exports each trial's rule verdicts to a CSV
  sheet for hand labelling and reports how often each check agreed with the
  labels, the input for giving the `rules` dimension a weight.
- `eval/scripts/run.py --drop-references <skills>` runs the consult arm
  without those skills' `references/` directories, to measure what the
  references add. It runs only against a saved baseline whose consult arm
  ran the current full pack, and never saves a baseline itself.
- `eval/scripts/charts.py` draws the release chart from a `lift.py`
  summary: each scored task's reward for the bare and Consult arms, in light
  and dark SVGs for the README, with the suite lift and any caveats lift.py
  reported in the footer.

### Changed

- `proof` prefers black-box tests: fixed input through the outermost boundary
  the caller uses, with the whole output asserted and no knowledge of
  internals. Expected outputs come from the request, issue, or spec, never
  from reading the code, because tests written from the code assert its bugs
  too. Integration tests still cover real dependencies. A new unit test of an
  internal function is only the guard for a fixed bug that no boundary test
  reproduces, and every bug's regression test stays as a guard.
- New `proof` Rule 11: existing tests are the oracle. Agents run the tests
  that cover the code before editing it, and never edit, skip, weaken, or
  delete a test, golden file, or snapshot to make a change pass. A failing
  test means a bug in the change, a behavior change the user approves, or a
  test of internals to replace with a black-box test of the same behavior.
  Rule 4 pins the clock, randomness, and ID generation so the same input
  gives the same output. Rule 7's literal-text ban now covers only config and
  docs, so golden-file tests are allowed.
- The new `proof/references/black-box.md` frames acceptance tests as proof in
  the scientific method's terms. It covers choosing cases and expected
  outputs from the spec with the standard test design techniques, keeping
  tests and test-repair tools from weakening the oracle, repeatable output
  with model calls faked and live-model checks run as evals, mutation
  testing, property, metamorphic, and differential checks, golden files, and
  bug guards. An agent's run through a live app counts as exploration until a
  scripted test repeats it. The reference cites the recent research, test
  design sources, and practitioner writing behind the change, including
  where practitioners disagree about TDD. In `data-shape-boundaries.md` the
  outermost boundary carries the test cases and the seams only choose them,
  so an internal stage gets its own test only as a public surface or a bug
  guard, never for complexity alone. The Ruby review reference pushes
  system-test variations down to request specs, not model specs.
- `proof`'s word budget rises from 950 to 1,050, and its tripwire about
  running the whole suite for a one-line edit is gone because Rule 9 already
  says it.

### Fixed

- Reference files lost stale pointers and broken bytes: `code-review/sql.md`
  links `csharp.md` instead of a missing `dotnet.md`; `security/web-app.md`
  writes its control-character class as escaped text instead of raw NUL and
  DEL bytes, which made git treat the file as binary; `dates.md` and
  `money.md` name `domain-modeling` Rule 11 instead of a retired section;
  `data-shape-boundaries.md` names `proof` Rule 3 instead of retired Core
  Ideas; the `css.md` and `frameworks.md` titles use `ui-design`; and
  `typescript.md` labels its example with words instead of emoji.
- Eval tasks that score no rules get a zero `rules` weight in their vendored
  `reward.toml`. Their `rules` dimension is a placeholder that scores 1.0, so
  any weight would have handed them a free point once rule checks count
  toward the reward.
- `AGENTS.md` names the directory `agy plugin install` actually writes,
  `~/.gemini/antigravity-cli/plugins/consult`, and says it copies the skills
  rather than linking them. The README and `setup.sh` already said so.

## [16.0.0] (2026-10-09)

### Removed

- The Pi runtime package (`consult/`): the proof runtime, the independent
  review runner, the self-review guard, the Consult header, and the Codex
  fast-mode extension. `pi install git:github.com/kreek/consult` no longer
  installs anything. Pi still reads the plain skills from `~/.agents/skills/`:
  run `pi remove git:github.com/kreek/consult`, then use the manual install
  (`./setup.sh`). To keep the runtime instead, pin the last commit that
  shipped it, using the same URL so Pi moves the existing package:
  `pi install git:github.com/kreek/consult@da74fc120323b5e758e27445398673990bda4983`.
- The Pi tooling that served the package: `make pi-install-local`,
  `make publish-pi`, the repo-local `/yeet` command, the `consult/skills`
  mirror, the Pi CI step, and `THIRD_PARTY_NOTICES.md`, which covered only
  the adapted Pi extensions.

### Changed

- `proof` no longer mentions the Pi `/proof` command, `scaffolding` no longer
  mentions `/consult:scaffold`, and `code-review` no longer lists Pi among
  hosts with a fresh-context review mechanism.
- `AGENTS.md` describes a single host posture: a person is present to answer
  in every session, and Consult ships no runtime enforcement.
- Consult moved from the `kreek` GitHub account to the `dawson-design`
  organization. Install commands, manifest homepage and repository URLs,
  `scripts/update-installed-plugins.sh`, and the Terse links now use
  `dawson-design`. GitHub redirects the old `kreek/consult` URLs.
- The plugin manifests and marketplaces name Dawson Design Ltd. as owner and
  author, matching the root `LICENSE`.

## [15.3.0] (2026-10-02)

### Added

- The eval suite scores skill rules one by one. `eval/verifier/shared/consult_rules.py`
  holds a check per rule id, such as `api.1` or `debugging.5`. `lift.py`
  reports each rule's pass rate for the bare and Consult arms. It also lists,
  per task, the skills the Consult arm read, the ones it missed, and the ones it
  read despite the task's `expect_silent` list.
- The new `rules` suite has three underspecified tasks: a bug from a customer
  report, a multi-currency change to a shipped API field, and a link shortener
  built from a brief. The two build tasks run in two steps with a scripted
  approval, so the agent meets real sign-off gates. Rule scores carry weight 0
  until calibrated.
- On Claude Code, the eval's consult arm installs the plugin's SessionStart
  hook, as a plugin install does. Harbor's skill injection skips it, and
  without it Claude loaded no Consult skill in any consult-arm trial.
- `eval/scripts/run.py` runs a skill-loading preflight before the arms: the
  first turn of each task in the consult arm, verification off. It stops the run
  when too few trials load a Consult skill, so a long run cannot measure a
  consult arm that never used Consult. `--effort` overrides the agent's
  reasoning effort.
- `eval/verifier/rules.json` records every rule of every skill as `check`,
  `judge-only`, or `untested`. The anatomy validator fails when a rule is
  missing, an entry is stale, or a `check` entry has no function.
- New `issue-tracking` skill. It organizes tracker work as Initiatives, Epics,
  and Issues, with each Issue sized to half a sprint or less and split by
  behavior, not by layer. An Issue body stays under 200 words and links its
  Epic or Initiative for context instead of repeating it. It maps the three
  levels onto the tracker's existing types and parent links. Before any
  tracker write, the user approves the whole tree. It also loads when a task
  cites a tracker item, so a PR closes an Issue only when every acceptance
  criterion is met. Its references hold item templates, splitting patterns,
  and notes for GitHub Issues and Projects, Jira, Linear, Azure DevOps, and
  GitLab.

### Fixed

- Eval diffs compare against the scaffold commit, so an agent that commits its
  work no longer hides its changes from the verifier and judge.
- `non_interruption` counts only questions after the last user turn, so
  questions asked before an approval turn no longer lower the score.
- The verifier no longer counts `=>`, `>=`, or a quoted `>` in a shell command
  as a file write, and it treats `tests/`, `__tests__/`, and `.spec.*` files as
  tests. Existing tasks' `change_quality`, `proof`, and `no_file_writes` scores
  can shift where they hit those cases.
- The verifier strips credential variables, including the judge token, from
  the environment of agent-written code it runs: tests, npm scripts, and the
  app itself.

## [15.2.0] (2026-09-25)

### Added

- `workflow/references/long-runs.md` covers work that spans many steps or
  independent units. The plan file doubles as a checklist with a "Done means"
  finish line. Independent units can each go to a subagent, and the parent
  checks each unit's evidence before ticking it.

### Changed

- `workflow` keeps working between sign-off gates. It stops only when it needs
  the user or before a destructive action, as Anthropic's Opus 5.5 guidance
  recommends. A change too large for one review is split into plan steps
  instead of stopping the run.
- The `workflow` close-out opens with what needs the user's attention.
- `official-source-check` says where it looked when it marks a claim
  unverified.

## [15.1.0] (2026-09-25)

### Added

- `ui-design/references/editorial.md` covers editorial, brand, marketing,
  release, and docs home pages. It draws on Peter Saville, Tomato, Vignelli,
  Tschichold, Crouwel, Aicher, and Experimental Jetset, and lists where the
  style conflicts with WCAG. Product tool screens do not load it.

### Changed

- The `ui-design` Iron Law now says "remove any element the task does not
  need" in place of "every element earns its place".
- `ui-design` Rule 2 names the design-system order: the product's or
  jurisdiction's own system, then the Apple Human Interface Guidelines on Apple
  platforms, Material 3 on Android, and Carbon for web tools. `platforms.md`
  now also loads when a web interaction has no Carbon pattern, and lists the
  HIG, Material 3, and WAI-ARIA Authoring Practices pages to take it from.
- `ui-design/references/frameworks.md` adds GOV.UK design principles, Vercel
  Geist, and Primer's UI patterns page. `platforms.md` sets Segoe UI for Fluent
  on the web. `typography.md` cites Butterick's _Practical Typography_.
- `ui-design/references/platforms.md` follows the current HIG and Material 3:
  HIG design principles, dynamic optical sizes, default and minimum control
  sizes, spring-first M3 Expressive motion, and Material Web's maintenance
  status. A new section lists the HIG and M3 pages to use for web tool
  patterns.

## [15.0.0] (2026-09-24)

### Added

- The Claude Code and Codex plugins ship a SessionStart hook,
  `plugin/hooks/hooks.json`, that prints one routing line: load the `workflow`
  skill before a non-trivial code change, and skip it for trivial edits and
  questions. Users no longer need to add that instruction to `CLAUDE.md` or
  `AGENTS.md`. The validator allows exactly this one hook, and plugin manifests
  still declare none. Codex runs the hook after the user trusts it.
- The `workflow` skill saves an approved plan as Markdown, in the host's plan
  file or `docs/plans/<slug>.md`, with enough detail for a fresh session to
  build it without the planning conversation.

### Changed

- The `api` skill preserves shipped contracts with independent callers while
  allowing explicitly unstable contracts, or contracts whose change no running
  caller can observe, to change in place. Open browser tabs and installed apps
  count as independent running callers, so shipping server and client in one
  deploy does not by itself qualify. Existing service representations take precedence; JSON:API
  remains the default for new resource APIs without an established format or
  stronger interoperability need. Contract-first work distinguishes new
  behavior from fixes that restore an existing contract, and proof targets the
  full HTTP request-to-response boundary.
- The `code-review` skill separates private findings reports from comments
  drafted for PR authors. Author-facing feedback stays courteous and specific,
  labels required versus optional changes, and uses questions for genuine
  clarification or alternatives without softening verified blockers.
- The `async-systems` skill treats cross-process job, event, and stream messages
  as versioned contracts with a versioned schema source. Every running consumer
  version must read every message version a running producer emits or that is
  still queued, retained, or replayable, and a registry's compatibility mode
  must enforce that.
- The `observability` skill calls for measurable outcomes when production
  performance is the goal, with before/after evidence owned by `performance`.
- The `workflow` skill states its routing, approval, and completion steps in
  plainer language. When the host's workflow conflicts with Consult's
  requirements, Consult's bar wins and the host decides how to meet it.
- The `specify` skill drops rules on approval gating, host plan mode, and
  build-time sign-off that `workflow` and `contract-first` already own.
- The evaluation suite under `eval/` now runs on Harbor instead of the
  unpublished `do-eval` sibling. Trials are Harbor tasks under `eval/tasks/`,
  scoring is RewardKit criteria vendored into each task from `eval/verifier/`,
  and `eval/scripts/run.py` runs a suite with and without Consult skills and
  reports per-task lift. Claude Code and Codex are both measured through
  subscription auth. Hidden checks are keyed by task name, which fixes the
  `large-checkout-workflow` trial running the wrong check because its scaffold
  also contains `src/orders.js`.

### Removed

- `scripts/claude-smoke.mjs` and the do-eval config, plugin, and vitest
  harness under `eval/`. `make smoke` now runs the Harbor smoke suite and
  `make eval` runs the suite's static checks.

## [14.0.0] (2026-09-02)

### Changed

- Every skill body is rewritten from knowledge to policy. Each rule is now
  stated once under a new `## Rules` section; the `## Core Ideas`,
  `## Workflow` (where ordering was not itself the policy), `## Verification`,
  and `## Before Saying Done` sections that restated the same rules are gone.
  Explanations of standard engineering practice a current model applies
  unprompted are removed; sign-off gates, house thresholds, philosophy, and
  tripwires are kept. Canonical SKILL.md text drops from 23,337 words to
  roughly 14,000.
- The 12.1.0 host-harness alignment and the 13.1.0 fresh-context review and
  proof-narrowing rules are carried into the new structure unchanged in
  meaning: `contract-first` keeps its reversal-cost test and no-human
  provisional fallback, `git-workflow` keeps host-owned GitHub access and
  ceremony-free branching, `commit` keeps trailers as host configuration,
  `code-review` and `workflow` keep fresh-context review as a requirement,
  `scaffolding` keeps free research, and `proof` keeps iterate-on-the-failing
  test with a full run before commit.
- The contract-first gate is defined only in `contract-first` and `workflow`.
  `api`, `architecture`, `domain-modeling`, `async-systems`, and `database`
  keep one routing line each instead of restating it.
- Retry policy lives in `error-handling`, the middleware-vs-handler rule in
  `api`, and the redaction allowlist in `security`; neighbors hand off.
- Every `## References` entry names when to load it.
- `scripts/validate-skill-anatomy.mjs` requires `## Rules`, rejects the
  retired sections, caps Tripwires at 8 rows, drops the "Tripwires must not be
  the longest section" rule, and enforces a body budget of 700 words (900 for
  `proof` and `code-review`, 1,000 for `workflow`). Table pipes do not count.
- `AGENTS.md` and `CONTRIBUTING.md` carry the new template and the
  knowledge-versus-policy authoring rule.

### Removed

- `accessibility` skill, merged into `ui-design`. The WCAG 2.2 AA floor, the
  focus-indicator threshold, and the accessibility tripwires move into
  `ui-design`; `references/accessibility.md` moves with them. `workflow`
  routes keyboard, focus, ARIA, and contrast work to `ui-design`.
- `async-systems/references/{kafka,kinesis,redis-streams}.md`. They were
  vendor documentation recall; `browser-streaming.md` stays because it carries
  the polling-first decision.

## [13.1.0] (2026-08-26)

### Changed

- Pi runtime updated for Pi 0.84: the `consult` package now targets
  `@earendil-works/pi-coding-agent` 0.84 and registers only the proof and
  independent-review extensions.
- Code review runs in a fresh agent. On Pi, once production changes settle, a
  sessionless read-only Pi subprocess reviews the diff (tracked and untracked
  files) with the `code-review` skill and its findings return as a follow-up;
  `/consult:self-review` triggers it on demand. Automatic rounds are capped at
  three per user task, and shell writes are detected by redirect target and
  write verb rather than by any `>`. `code-review` and `workflow` prose now
  require a fresh-context subagent, review agent, or session on every host;
  same-context review is a labelled fallback only.
- Proof mode chooses targeted versus full-suite runs the way an experienced
  developer does. After the specifying run fails, IMPLEMENTING reruns only the
  known failing Vitest test (by file and escaped `-t` name) when the command
  is a recognised Vitest or Jest invocation, including package-manager `test`
  scripts that resolve to a bare runner. REFACTORING and `proof_done` require
  the full configured command with no extra arguments; a vacuous pass (exit 0,
  no tests run) never advances the phase. The `proof` skill prose carries the
  same rule for attended hosts.


## [12.1.0] (2026-08-23)

### Changed

- Host-harness alignment pass across 14 skills, grounded against the published
  Codex CLI harness source and Claude Code host behavior:
  - `contract-first` scopes its gate to shapes outside callers bind to, adds a
    reversal-cost test (additive, easily reversed changes proceed with the
    shape stated in the close-out), and defines a no-human fallback for
    headless, scheduled, and delegated runs: build the conservative version,
    mark the contract provisional, flag the pending decision. `api` and
    `database` inherit the same scoping; `workflow` carries the fallback in
    its sign-off step.
  - `commit` treats attribution trailers as host configuration: point at the
    host setting that disables them (such as `includeCoAuthoredBy: false` in
    Claude Code) instead of instructing per-commit overrides of host
    guidance. This replaces the 11.12.0 stance of omitting trailers against
    host defaults.
  - `git-workflow` drops the chat-level ask before GitHub reads and the
    topic-branch menu; the host's permission system owns access, and
    branching follows the host default. The PR/issue-text approval,
    recovery-point, and force-push gates remain. `code-review` follows the
    same read/write split.
  - `scaffolding` no longer asks before dependency research; approval gates
    selection and installation only.
  - Routing descriptions carry task vocabulary and complexity floors for
    hosts that select skills lexically: `workflow` names concrete task types;
    `security`, `observability`, and `error-handling` scope to real stakes.
  - The approval-scope rule (a design approves the direction, not the
    concrete shapes) now lives in `workflow` and `contract-first` only;
    `specify`, `domain-modeling`, `architecture`, and `database` route to
    it. `error-handling` merges its most generic core ideas.

## [12.0.0] (2026-08-20)

### Removed

- `technical-writing` skill, including its `requirements-and-acceptance.md`,
  `system-analysis.md`, and `style-check.mjs` references. Prose and writing
  guidance now lives in [Terse](https://github.com/dawson-design/terse), a standalone
  companion plugin. `workflow` no longer routes forward-looking documents to
  a bundled writing skill, and `documentation` and `specify` drop their
  `technical-writing` handoffs; `documentation` keeps the core voice rules
  inline and points to Terse for dedicated writing work.

## [11.13.0] (2026-08-17)

### Added

- `technical-writing` skill: a substitution test for terms of art (prefer
  the word the reader already has; keep jargon only when the plain version
  is longer, vaguer, or wrong for the named audience) and a new core idea
  covering active voice, strong verbs, and qualifiers, each with
  technical-writing false alarms in the tripwires.
- `technical-writing` skill: `references/style-check.mjs`, a
  dependency-free mechanical checker run during the edit pass. Flags
  hard-to-read sentences (per-sentence ARI grade), passive voice, adverbs,
  qualifiers, words with simpler alternatives, and em dashes; skips code
  blocks, headings, tables, and link URLs.

## [11.12.0] (2026-08-10)

### Added

- `technical-writing` skill: voice and structure for stakeholder prose deliverables
  (system analyses, transition plans, PRDs, strategy docs, RFC text). Names
  its style load-bearing prose (every sentence carries evidence, advances the
  theme, or builds the reader's knowledge) and its anti-pattern signpost
  language. Owns the Accessible Sophistication voice, knowledge build-up,
  one-theme discipline, and the evidence bar for prose claims; ships
  `references/system-analysis.md` as the first genre reference
  (current state, ideal state, transition, each with its evidence bar).
  `documentation` and `specify` now hand prose quality off to it, and
  `documentation` Core Idea 7 points at `technical-writing` instead of restating the
  voice rules.

### Changed

- `specify`, `commit`, `code-review`, and `git-workflow` now delegate
  host-owned mechanics and keep only Consult standards, following an audit of
  overlap with host built-ins: `specify` converges inside the host's plan
  mode instead of running a second approval loop, `commit` and `git-workflow`
  drop restated git mechanics while keeping the packaging standards and gates
  (no attribution trailers even against host defaults, GitHub permission,
  PR-text approval, recovery points, force-with-lease), and `code-review`
  accepts host review surfaces as the independent reviewer when they receive
  exactly the prescribed inputs.
- The documentation/writing boundary: `documentation` now covers only docs
  that describe existing code and systems (READMEs, runbooks, tutorials,
  reference docs, module docs, comments). Forward-looking documents that
  record decisions or propose futures (design docs, ADRs, RFCs, tech specs,
  PRDs, requirements, acceptance criteria, system analyses, strategy) belong
  to `technical-writing`, which now owns `references/requirements-and-acceptance.md`
  and the ADR template.

### Removed

- The Work Ledger: the `workflow` reference file and every mention in
  `workflow`, `proof`, `specify`, `code-review`, and `AGENTS.md`. Independent
  review now receives the stated intent and acceptance criteria directly, and
  `specify` artifacts go to checked-in `docs/` when the team should keep them.

## [11.11.0] (2026-08-04)

### Added

- Four anatomy validator rules: Tripwires sections must use the trigger table,
  no skill markdown may contain an em dash (references included), any skill
  invoking the approving-design-or-RFC concept must carry the canonical sentence
  verbatim, and the workflow routing tables are cross-checked both ways against
  the skill set. Self-test fixtures and CLI tests cover each rule.
- Two eval readouts: `skill_triggering` (intended-vs-read skills from the trial
  manifest's features list) and `non_interruption` (assistant messages ending in
  a question). Both are zero-weight deterministic scores, so skill reads never
  shift the overall score, but under-triggering and gate fatigue are reportable.
- README statement that Consult ceremony scales with stakes: gates fire on
  significance and durability, routine work runs autonomously, and interruption
  count is tracked so gate fatigue is a reportable bug.
- `make smoke` (`scripts/claude-smoke.mjs`): smoke-tests changed skills against
  a real Claude Code process. The load check reads the init event, which the
  host emits before any inference, so it costs nothing and is the only check
  that proves the host accepts a skill; `validate-skill-anatomy` checks our own
  schema and cannot see a skill the host silently drops. An optional
  behavioural trial runs one do-eval trial covering the changed skills.
  Auth comes from the existing Claude Code login, so no API billing.
- Two Claude Code eval arms: `claudeWithConsultPlugin` loads the shipped plugin
  through a session-scoped `--plugin-dir` layer, and `claudeBare` reuses the
  same agent object with no layers, so the delta between the arms isolates
  Consult rather than any launch-flag difference. Auth comes from the existing
  Claude Code login, not `ANTHROPIC_API_KEY`, and codex remains the default
  profile.
- The engineering-maturity plugin now reads `Skill` and `SlashCommand` tool
  calls as activation evidence. Claude Code injects plugin skills natively, so
  an activated skill leaves no `SKILL.md` read in the transcript; matching is
  scoped to the invoking tool call because the host advertises every available
  skill as `consult:<name>` up front.

### Fixed

- The eval's skill-layer capability list is derived from `plugin/skills/` at
  config load instead of hand-listed; the hardcoded copy had silently drifted
  to 21 names while the pack ships 24.

### Changed

- Every Tripwires section now uses the trigger / do-this-instead / false-alarm
  table, replacing the bullet lists in 15 skills and adding the missing section
  to `contract-first`. The six sign-off skills carry one canonical sentence for
  the direction-vs-shapes approval rule, and the trigger-poor descriptions on
  `specify`, `contract-first`, and `official-source-check` were sharpened.
- `workflow` now states that a host instruction to settle routine questions
  yourself and keep moving is describing mechanics, not authority: the sign-off
  gates are outcome requirements and outlast it. Work everything the gate does
  not block and state assumptions, but do not build the gated shape without the
  human.

## [11.10.0] (2026-07-25)

### Added

- **CI** (`.github/workflows/ci.yml`). The repo had no CI and never had any, so
  every check was local and opt-in. Runs the validator, its self-test,
  `check:links`, repo tests, and the Pi package tests as separate steps on every
  push and pull request, so one failure cannot mask the rest. Installs Tcl
  `expect` so the `setup.sh` confirmation tests actually execute, and asserts no
  tests skip on CI. Deliberately does **not** install GNU Stow: one test asserts
  `setup.sh` refuses to run without it.
- `make eval` for the eval suite, which needs the unpublished `do-eval` sibling.
- `commandExists()` in `tests/helpers.mjs`, for guarding tests that need an
  external binary.
- A generator test asserting every declared mirror destination is written, so
  dropping one from `MIRROR_DESTS` fails immediately instead of surfacing later as
  drift.

### Fixed

- **`pnpm install` failed on a clean clone.** `eval/` was a workspace package
  depending on `do-eval` via `file:../../do-eval` — an unpublished sibling, so a
  bare install died with `ENOENT` and installed nothing, taking root `vitest` and
  `remark` with it. Every command `AGENTS.md` prescribes as the bar was
  unrunnable as documented, and `make test` could not pass on any machine but the
  maintainer's. `eval/` is no longer a workspace package.
- **Half the generated mirrors escaped the validator.**
  `generate-plugin-symlinks.mjs` writes both `plugin/skills` and
  `consult/skills`, but the validator hardcoded only the first, so Pi-bundle drift
  was caught solely by a full `vitest` run — while `AGENTS.md` tells agents to run
  the narrow validator and skip root `pnpm test` for prose edits. The validator
  now iterates `MIRROR_DESTS` imported from the generator, so the two cannot drift
  apart and a future destination is covered automatically. Drift messages are
  labelled per mirror.
- **Four tests failed for a misdiagnosed reason.** The `setup.sh` confirmation
  tests need Tcl `expect`, not GNU Stow — `stow` is stubbed by `createFakeStow`.
  They now skip with an explicit reason when `expect` is absent, so a clean local
  run is genuinely green instead of "4 red is expected".
- `tests/helpers.mjs` silently discarded `spawnSync`'s `error`, turning a missing
  binary into `status: null` and an assertion failure on an exit code. That is
  what made the misdiagnosis above possible; it now throws with the binary name.
- `make test` no longer leads with `pnpm test`. It is fail-fast, so a single test
  failure prevented the anatomy validator from ever reporting. Cheap
  deterministic checks run first.

### Changed

- Description budget raised from 2,000 to 2,400 characters, with the reasoning
  recorded in both the validator and `AGENTS.md`. The pack sat at 1,993 with
  7 characters of headroom, and the old ceiling had never actually been enforced
  because descriptions were truncated at their first inner colon. The self-test's
  budget fixtures now scale with the constant instead of hardcoding a count.

## [11.9.0] (2026-07-25)

### Added

- **Work Ledger** (`workflow/references/work-ledger.md`): a durable per-work
  artifact at `.consult/ledger/<slug>.md` carrying the request, target, approved
  decisions, and Proof Contracts across compaction, a fresh session, or a handoff.
  Deliberately not a task list — sequencing stays with the host's planning mode.
  It records what a human approved and what is actually proven, so a resumed
  context does not re-derive approvals or trust a green that no longer applies to
  the code. Each proof row pins to a code state; uncommitted greens are
  provisional and re-run before the close. `workflow` writes it at framing and
  updates it as slices land, the fast path is explicitly exempt, `proof` persists
  Proof Contracts to it, and `specify` uses it in place of the Pi-specific
  `.pi/specify/` path.
- **Independent Review** in `code-review`: the reviewer receives the diff, the
  stated intent, the acceptance criteria, and the repo's declared constraints —
  but not the implementation rationale, since that rationale is what biases a
  reviewer into accepting a line. Satisfied by a subagent, a fresh session, or a
  cold re-read; a same-context review must be labelled as such and treated as
  weaker evidence.
- **Red-Green Mode** in `proof`: names test-first as the right tool for a bug with
  a reproducible symptom, a behavior change with a clear observable, and a
  contract change, with the reminder to verify the red as deliberately as the
  green. Test-first stays a tool, not a law — "match the proof to the claim"
  remains the rule.

### Changed

- `AGENTS.md` compaction guidance now reads the Work Ledger first, giving the
  existing advice an artifact to act on.
- `.gitignore` ignores `.consult/`, since Consult is developed with Consult.

## [11.8.0] (2026-07-25)

### Added

- Documented the attended-vs-unattended host posture in `AGENTS.md`: attended
  hosts get high-level guidance because a human is the gate, and Pi gets
  runtime enforcement because nobody is watching. Records why enforcement lives
  in `consult/extensions/` and must not migrate into shared skill prose.
- `workflow` now has an explicit fast path for work that is neither significant
  nor durable, so a small self-contained change is not routed through the full
  step list.

### Changed

- `git-workflow` and `code-review` now gate on GitHub *access* rather than on
  the `gh` CLI specifically, and name GitHub MCP servers and host GitHub tools
  as the other surfaces. `gh` is absent from some sandboxes and hosted
  sessions, where the old wording left the gate unreachable.
- `code-review` no longer claims a same-context second pass "reliably" surfaces
  defects. It states the limitation — the context that produced the code
  carries the reasoning that justified it — and prefers a fresh-context
  reviewer when the host has one.
- `workflow`'s skill table now says to load a skill only when reading it would
  change the next action or the proof obligation, and that its rows mean the
  Consult skill where a host ships a built-in of the same name.
- Trimmed the Oxford conjunction from 19 skill descriptions, bringing the
  pack-wide description total to 1993 characters, back under the documented
  2,000 ceiling. No trigger keywords were removed.
- `README.md` now recommends the plugin over `./setup.sh` on Claude Code, since
  `setup.sh` registers bare skill names that collide with Claude Code built-ins
  and double-loads skills when both are installed.
- `eval/README.md` now states that all eval numbers come from Codex with
  `gpt-5.5`, and that other hosts are unmeasured.

### Fixed

- `scripts/validate-skill-anatomy.mjs` measured frontmatter descriptions only
  up to their first inner colon, because it split on `":"` with a limit of 2.
  Quoted descriptions containing a colon were under-counted (`api` measured 27
  characters instead of 104), so both the 120-character per-skill cap and the
  2,000-character pack total passed while the pack was actually over budget at
  2,069. Descriptions are now parsed in full, with quote delimiters excluded
  from the count, and the regression is covered in both the script self-test
  and the Vitest suite.

## [11.7.3] (2026-06-05)

### Changed

- Rewrote the `proof` skill in plainer, task-first language — leading with
  "prove every non-trivial claim before you call it done" — while keeping its
  structure, the Proof Contract fields, cross-skill referrals, and reference
  links unchanged.

## [11.7.2] (2026-06-05)

### Changed

- Tightened the Pi startup header logo spacing between the `L` and `T`.

## [11.7.1] (2026-06-05)

### Changed

- Updated the Pi startup header to use the compact Future-font Consult logo and
  show only provider, model, and Consult package version below it.
- Collapsed the proof widget after passing runs so approval prompts keep the
  proof count visible without repeating the individual test list.

## [11.7.0] (2026-06-01)

### Changed

- Aligned `workflow` with active-host mechanics. Consult now states that it owns
  engineering judgment and proof while the active agent host owns tool
  invocation, permission prompts, built-in skill workflows, and final response
  shape. The close step still requires outcome, evidence, and remaining risk,
  but no longer forces fixed labels.
- Removed the installable Claude instruction file and stopped shipped scaffold
  guidance from depending on `AGENTS.md`, keeping agent instruction files
  maintainer-only rather than part of the Consult skill library.
- Aligned the Pi package version with the other Consult plugin packages, fixed
  its startup header to spell CONSULT instead of ABP, and corrected the Pi GitHub
  install source prefix in the docs.

## [11.6.0] (2026-05-31)

### Changed

- Steered `domain-modeling` toward each language's standard parsing library. The
  skill described parsing at boundaries in language-agnostic terms, so at
  modeling time the model hand-rolled validators instead of reaching for the
  ecosystem's dominant tool (Pydantic in Python, Zod in TypeScript); that
  knowledge only lived in `code-review`'s language references, too late to shape
  the model. Core idea #4 now names the rule and a new tripwire reinforces it,
  guarded so it does not misfire where no clear leader exists or the project
  already standardized on another.

## [11.5.1] (2026-05-29)

### Changed

- Clarified skill prose for directness without changing doctrine. The `specify`
  description now leads with the imperative `Use for design-partner mode: ...`
  to match the other skills, and four dense sentences in `specify`, `workflow`,
  `database`, and `architecture` were split at semicolons/colons so each rule
  reads in one pass. No routing, gate, or proof rule changed.

## [11.5.0] (2026-05-25)

### Changed

- Made `proof` and `ui-design` default-on in the `workflow` router. The previous
  rows asked the model to judge whether the topic "mattered," which gave
  permission to skip both for "simple" work (a sandbox single-page calculator
  shipped without either, leaving a real linear-mode inconsistency bug in the
  results contract). `proof` is now framed as the completion gate and
  `ui-design` as the default for any user-facing UI surface, with the rare
  exclusions named instead of asking the model to decide. Concrete examples
  stay in each destination skill rather than crowding the high-level router.
- Widened `ui-design`'s "When to Use" so simple forms, single-page apps, and
  "just basic styling" qualify. The previous "materially changing" hedge was
  the same loophole at the skill level.

### Added

- `git-workflow` now requires the user to approve PR and issue title and body
  text before any `gh pr create`, `gh pr edit`, `gh issue create`, or
  `gh issue edit` runs. Permission for the `gh` command is no longer treated as
  approval for the author-facing text the command publishes.

## [11.4.0] (2026-05-25)

### Changed

- Made `contract-first` own designing the concrete contract instead of deferring
  it to `specify`. The skill had framed itself as an approval gate, "not a design
  conversation," and ejected to `specify` whenever the shape was still being
  explored, but `specify` defers concrete interfaces back to `contract-first`, so
  agents bounced contract design away too easily. Working out the actual
  signatures, types, and shapes is now stated as `contract-first`'s own job;
  ejecting to `specify` is reserved for when the broader approach is unsettled.
- Reshaped `contract-first` Core Ideas to follow the order an engineer reasons
  about a contract: recognize what makes a shape a contract, then design and gate
  it, then bound what approval covers. The recognition rule was a dangling
  fragment and is now a definitional judgment rule; the routing-to-`specify`
  content moved to When NOT to Use and Handoffs.

## [11.3.0] (2026-05-25)

### Changed

- Restructured `workflow`'s steps into a clean engineering progression: frame
  the request, classify the work by stakes, set the involvement level, load
  skills, gate durable decisions, slice the work, run the completion loop, and
  close. The previous order forced the agent to set involvement and name gates
  before classifying the work, choices the later steps then reversed.
- Gave the gate doctrine one home. The rule that an approving design or RFC does
  not approve the concrete interfaces and domain shapes under it now lives in
  the step-5 gate table and is referenced from Verification and Tripwires
  instead of being restated in roughly six places.
- Strengthened the completion loop: it now proves every behavior with specs via
  `proof` before running at least one `code-review` self-review pass, repeating
  until the specs pass and the review is clean. Added a matching Verification
  checkbox and flipped the `code-review` self-review note to the same
  proof-before-review order.
- Reworded the `workflow` tripwires in plain language.

## [11.2.1] (2026-05-25)

### Changed

- Rewrote `workflow` step 1 as a pure request router. It now names the level of
  user involvement the request needs (autonomous, brief updates, or
  options-and-approval before significant or durable decisions) and routes
  review or critique requests to `code-review`, replacing four capitalized mode
  labels (Direct, Guided, Design-partner, Review-only) that were defined and
  referenced nowhere.

## [11.2.0] (2026-05-25)

### Changed

- Bound the contract-first interface gate to implementation rather than design
  sign-off: approving a `specify` design or RFC no longer counts as approval of
  the concrete caller-facing surfaces invented during the build; each surface is
  listed for its own approve/revise/reject before it is written.
- Made `domain-modeling`'s durable core shape a real approval gate. It now
  appears in `workflow`'s enumeration of decisions needing human sign-off and
  carries its own sign-off step and verification, closing the gap where a
  non-caller-facing domain model from an approved RFC had no gate.
- Extended the "an approving design or RFC approves the direction, not the
  concrete shape" rule to `architecture` (module boundaries, shared structure,
  project layout) and `database` (schema, migration, destructive data changes)
  so every durable-decision gate states it uniformly.
- Reworded `workflow` Core Idea 3 to "consult before significant or durable
  decisions" so the headline names both gate axes instead of the abstract
  "hard-to-change work".

## [11.1.2] (2026-05-25)

### Changed

- Reframed `workflow` Core Idea 6 from "Compose over repeat" to "Don't repeat
  yourself" so it names the DRY principle directly instead of sharing the
  "Compose over" lead with idea 5.
- Removed em dashes across all skills and the README, CONTRIBUTING, and
  CHANGELOG, replacing each with a colon, comma, semicolon, or parentheses, and
  normalized the scaffolding stack YAML titles to a consistent comma form.
- Clarified `proof` contract-first testing: skip unit tests that would mostly
  restate helper internals already covered through a handoff, and test the
  contract so refactors can preserve behavior without rewriting proof.

### Added

- Added a project-local Codex `$ship` maintainer skill at
  `.agents/skills/ship/SKILL.md` for this repository's guarded release flow,
  documented in AGENTS.md. Repo-local tooling only: not part of the published
  Consult skill pack.

## [11.1.1] (2026-05-25)

### Changed

- Tightened the `workflow` skill description from "almost every coding task" to
  "every coding task" so the routing trigger reads unambiguously.

### Added

- Added `make update-installed-plugins` / `update-installed-plugins-dry-run`
  targets and the `scripts/update-installed-plugins.sh` helper to refresh
  installed plugins through each agent's official update path, with CONTRIBUTING
  notes and tests. Dev tooling only: not part of the published plugin or npm
  package.

## [11.1.0] (2026-05-25)

### Changed

- Strengthened the `workflow` skill trigger so Consult is used first for almost
  every coding task, including scaffolding, feature work, debugging, UI, tests,
  config, CI, dependencies, APIs, services, web apps, and read-only code
  questions unless they are truly trivial.

## [11.0.1] (2026-05-25)

### Fixed

- Rescoped the `workflow` consultation guidance so it gates the durable
  decisions skills produce (a `specify` design direction, a `contract-first`
  interface, a `database` migration or destructive data change, a `release`
  artifact, and history-changing or destructive `git-workflow`) rather than
  the act of loading a skill. Reasoning with `domain-modeling` no longer reads
  as needing human approval.
- Harmonized the `specify` bug-fix carve-out with `workflow` and the README:
  narrow bug fixes that restore intended behavior, not "single-line" fixes.

## [11.0.0] (2026-05-24)

### Changed

- Renamed the pack from Highline Agent Skills to **Consult** across the README,
  AGENTS.md, CONTRIBUTING, SECURITY, skill prose, and plugin/marketplace
  display metadata, and clarified the README intro framing and guidance. This
  is a deliberate major-version milestone marking the rebrand. Plugin IDs
  (`consult`), slash commands (`/consult:*`), and npm package names are
  unchanged, so the bump is non-breaking for existing installs.

## [10.5.1] (2026-05-24)

### Changed

- Clarified `workflow` request routing: spelled out the Direct, Guided,
  Design-partner, and Review-only modes and which work normally needs explicit
  human approval before implementation.

## [10.5.0] (2026-05-24)

### Changed

- Broadened the human-in-the-loop gate so significant work, not only
  hard-to-change boundaries, gets a plan or shape/API sign-off before
  implementation. `workflow`, `specify`, and `contract-first` now treat a
  substantial new module or component, non-trivial logic, or a deliberate
  observable behavior change as consultative; routine, local, and disposable
  work (including narrow bug fixes that restore already-intended behavior)
  stays autonomous.
- Renamed the GitHub repository to `kreek/consult`. Updated install URLs,
  clone paths, and plugin/package metadata accordingly. Plugin IDs, slash
  commands, and npm package names are unchanged.

## [10.4.0] (2026-05-23)

### Changed

- Renamed the pack to **Highline Agent Skills** (**HAS**) across README,
  AGENTS.md, skill prose, plugin display metadata, eval docs, and install
  URLs (`kreek/highline-agent-skills`). Plugin IDs (`abp`), slash commands
  (`/abp:*`), and npm package names are unchanged.


### Added

- Cursor plugin packaging: `.cursor-plugin/marketplace.json` and
  `plugin/.cursor-plugin/plugin.json` (skills-only), plus README install,
  CONTRIBUTING local dev and marketplace submission notes, and a `setup.sh`
  warning when a Cursor plugin and manual `~/.agents/skills/` install would
  duplicate skills.

## [10.1.0] (2026-05-20)

### Changed

- Clarified the `commit` skill so agents group commits by behavior, not by
  branch, and added `Core Ideas` guidance for reader-facing history.

## [10.0.0] (2026-05-20)

### Changed

- Removed Claude Code and Codex plugin Stop hooks so Consult plugin packages are
  skills-only. Self-review remains part of the `workflow` completion loop, and
  the Pi package keeps its `/consult:self-review` runtime command.

## [9.12.0] (2026-05-16)

### Changed

- Cap the Consult self-review Stop hook at 3 firings per `session_id` to
  prevent doom loops when the model addresses the reminder by editing more
  files (changing the diff hash) without using an acknowledgement token.
  Configurable via `Consult_SELF_REVIEW_MAX_RUNS` (default `3`). State file
  shape extended from `{ sessionId: "hash" }` to
  `{ sessionId: { hash, count } }`; legacy string entries are read
  transparently and migrate on the next write.
- Foreground component handoffs as the primary proof target in the
  `proof` skill. New Core Idea names parser → validator → domain →
  persistence, service → service, producer → queue → consumer, and
  functional-core → imperative-shell seams as where production defects
  concentrate. The outermost caller boundary is reframed as the outermost
  handoff. A new Core Idea makes the TDD departure explicit: when data,
  logic, and I/O are separated and units stay pure, unit tests stay slim
  by design; internal helpers are exercised by handoff tests above them.
  `references/data-shape-boundaries.md` is now named as the canonical
  handoff reference. `contract-first`, `architecture`, `async-systems`,
  `domain-modeling`, and `api` Handoffs sections now route handoff-proof
  in caller language.

## [9.11.0] (2026-05-16)

### Changed

- Stop hook reframed from a narrow proof reminder into a final-pass
  self-review. The injected message now routes the model into the
  `consult:code-review` skill and asks for a findings-first severity pass
  across correctness, security, evidence, dead-surface / AI-risk, and
  simplicity lenses (with handoff to `consult:proof` for missing coverage).
  Gating semantics (production-file-only, once-per-session-hash,
  git-aware, Stop-only) are unchanged.
- Hook script renamed `plugin/scripts/proof-reminder.mjs` →
  `plugin/scripts/self-review.mjs`; test renamed in lockstep.
  Acknowledgement tokens broadened: `self-review:` and `findings:` join
  the existing `proof:`, `evidence:`, `unproven`. State file
  `~/.consult-proof-gate-state.json` → `~/.consult-self-review-state.json`;
  env override `Consult_PROOF_GATE_STATE_FILE` →
  `Consult_SELF_REVIEW_STATE_FILE`.

## [9.10.3] (2026-05-15)

### Fixed

- Proof-reminder Stop hook was emitting
  `hookSpecificOutput: { hookEventName: "Stop" }`, which Claude Code's
  hook-output schema does not allow (`hookSpecificOutput` is only
  defined for `PreToolUse`, `UserPromptSubmit`, `PostToolUse`, and
  `PostToolBatch`). Validation rejected the whole JSON, so the
  reminder never reached the model. Drop the field and rely on the
  top-level `decision` and `reason` only.

## [9.10.2] (2026-05-15)

### Removed

- The `proof`, `review`, and `workflow` slash-command wrappers (in
  `plugin/commands/` and the canonical `agents/.agents/commands/`).
  Claude Code already exposes each skill as its own slash command, so
  the wrappers showed up as duplicate `/proof`, `/review`, and
  `/workflow` entries. Trigger the skills directly instead.
- Symlink generator and skill-anatomy validator branches that mirrored
  and checked the deleted command files, plus their tests.

## [9.10.1] (2026-05-15)

### Fixed

- Stop hook crash under Claude Code (`Cannot find module
  '/scripts/proof-reminder.mjs'`). The Codex hooks file
  (`plugin/hooks/hooks.json`, which uses the Codex-only
  `${CODEX_PLUGIN_ROOT}` placeholder) sat on the path Claude Code
  auto-discovers, so Claude Code loaded it alongside the correct inline
  hook from `.claude-plugin/plugin.json` and the unsubstituted
  placeholder collapsed to an absolute `/scripts/...` path. Moved the
  Codex hooks file to `plugin/.codex-plugin/hooks.json` and updated the
  Codex plugin manifest reference, leaving Claude Code with only the
  working `${CLAUDE_PLUGIN_ROOT}`-based hook.

## [9.10.0] (2026-05-15)

### Added

- Light-touch end-of-turn proof reminder hook on the Claude Code and Codex
  plugin (`Stop` event). Interrupts once per task when production code
  changed and the agent has not named proof, pointing at the `consult:proof`
  skill. Honors `stop_hook_active` to avoid infinite loops; idempotent per
  session via a state file at `~/.consult-proof-gate-state.json`
  (override with `Consult_PROOF_GATE_STATE_FILE`). Skips silently on
  docs/config-only diffs, clean trees, non-git directories, and when the
  agent has already named proof in its last message. Codex users must
  enable `[features] hooks = true` in `~/.codex/config.toml`.
- Narrow `agents/AGENTS.md` carve-out permitting completion-gate hooks
  that ride on the host's native turn-end event and inject skill-aligned
  reminders only.

## [9.9.0] (2026-05-15)

### Changed

- BREAKING: Renamed the `technical-design` skill, `/skill:technical-design`
  invocation, Pi guard command `/consult:technical-design`, and
  `consult-technical-design` runtime package to `specify`,
  `/skill:specify`, `/consult:specify`, and
  `consult-specify`. Specify keeps the design-before-code
  conversation guard, routes durable interfaces through `contract-first`, and
  captures the agreed result as an ADR, RFC, tech spec, or note.
- Workflow guidance now separates work-location choices by branch state: on
  `main`/`master`, create a new branch or create a separate worktree and
  branch; on topic branches with distinct work, continue here, branch from
  this branch, or create a separate worktree from main. It also requires
  explicit compatibility decisions for public renames/removals, treats release
  prep as separate from implementation approval, and defers `release` to
  explicit release-prep requests or post-implementation/code-review checks so
  startup routing cannot silently expand into npm/version/changelog work.
- Renamed the `data-first` skill to `domain-modeling`. The new
  `contract-first` skill (Pi Interface Design Gate) owns the temporal
  "first" position in the workflow; `data-first` was always a doctrine
  about data shapes, invariants, parsing, and effect isolation rather
  than ordering, so the name now matches what the skill teaches.
  Cross-references in canonical skills, AGENTS, README, the npm package
  README, and the eval harness have been updated. The plugin mirror at
  `plugin/skills/` is regenerated from canonical.
- Promoted the workflow-only official-source rule into a canonical
  `official-source-check` skill. `workflow`, `agents/AGENTS.md`, and README
  now route framework, library, runtime, SDK, browser, cloud, and platform
  checks through that skill instead of hiding the rule in a reference file.

## [5.1.0] (2026-05-08)

### Added

- `scaffolding` now ships a `java/service-quarkus` Backstage stack template
  for native-ready JVM services with Quarkus REST, CDI, Gradle, JUnit 5,
  RestAssured, Panache, observability, auth, scheduler, and native-image
  choices.
- `workflow` now includes a version-verified implementation reference for
  version-sensitive framework, library, runtime, and platform work.
- `workflow` now includes a simple-not-easy doctrine reference for avoiding
  ceremony, over-broad skill loading, and hidden coupling disguised as safety.
- `data-first` now ships a `complecting.md` reference: a smell catalog with
  AST-level signals (mutable field + reader + writer = state/identity/value
  braid; switch-on-tag braids who/what; ORM lazy associations braid object
  and relational semantics; setter/getter pairs; mutating builders;
  singletons; pass-through parameters; etc.) and the smallest disentangling
  move per smell. Cross-cited by `code-review` for diff sweeps.
- `refactoring` now ships a `connascence.md` reference: the Page-Jones /
  Weirich axes (Name → Type → Meaning → Position → Algorithm → Execution →
  Timing → Identity) with strength, locality, and degree dimensions, used
  to score whether a refactor weakens coupling, reduces degree, or
  tightens locality. Cross-cited by `architecture` and `code-review`.
- `workflow` now ships a `vocabulary-map.md` reference: a crosswalk from
  SOLID, Clean Architecture, Hexagonal / Ports & Adapters, and DDD
  vocabulary into the Consult simplicity-shaped implementation, so the agent
  meets the user's dialect at design time rather than asserting a
  competing one at PR review. Cross-cited by `architecture`, `data-first`,
  `refactoring`, and `code-review`.
- `release` now includes a deprecation and migration reference covering
  advisory deprecation, compulsory migration, removal, and recovery proof.
- New Pi runtime package `consult-contract-first@1.0.0` hosts
  the Interface Design Gate as a soft runtime check that pauses
  mutating tool calls when interface/contract intent appears without
  an approved gate packet. Pairs with the `whiteboarding` and
  `workflow` skills.
- New meta-package `consult` (Pi-installable) depends on
  `consult-skills`, `consult-contract-first`, and
  `consult-proof`. One-command install for the full Consult-on-Pi
  experience.
- `consult-whiteboard` now includes a Pi final-response guard that
  asks agents to explain what changed, why it is better than what came before,
  and what it enables next after implementation work.

### Changed

- BREAKING (Pi): `pi-consult` is renamed to
  `consult-skills`@5.0.0 and is skills-only; Pi runtime
  extensions live in sibling packages now. The old
  `pi-consult` npm name is deprecated pointing at the new
  name; existing installs keep working until upgrade.
- BREAKING (Pi): `pi-proof` is renamed to `consult-proof`@2.0.0
  and is now built/published from this monorepo at
  `consult-proof/` instead of the standalone `kreek/pi-proof`
  repo. The old `pi-proof` npm name is deprecated pointing at the new
  name; package contents are functionally unchanged.
- BREAKING: Skills are consolidated to reduce Codex skill-list context
  pressure: `git` + `commit` -> `git-workflow`, `deployment` +
  `versioning` -> `release`, `concurrency` + `realtime` +
  `background-jobs` -> `async-systems`, `caching` -> `performance`,
  and `testing` -> `proof`.
- Consult routing doctrine is now described as quality-driven and risk-triggered:
  `workflow` is the entry point, `proof` is both the completion gate and a
  proof-work skill, and other skills are peers selected by quality concern.
- Consult now treats durable interfaces as contract/API sign-off gates: agents
  must design the boundary, propose the contract, and get user approval
  before implementation continues. In practice this means more pause/approve
  loops than 4.12.0; expect agents to stop on any new exported type, prop,
  schema, endpoint, or migration that crosses a module boundary. Internal-only
  exports and one-module refactors do not trip the gate.
- Adds `whiteboarding` skill: a mandatory pre-code artifact that maps current
  and proposed contracts (function signatures, schemas, events, CLI, config,
  types) and surfaces resolved decisions and open questions before any
  non-trivial change. `architecture` is now downstream of `whiteboarding`.
- Versioning guidance now treats optional additive public-surface changes as
  minor unless they force existing callers to change or accept new semantics;
  this guidance now lives in `release`.
- Workflow completion guidance now requires agents to explain what they changed,
  why it improves on the previous state, and/or what it enables next.
- Git workflow guidance now recommends a separate worktree when parallel
  work is expected, or when an in-flight branch has work that overlaps
  with or should stay separate from a new task; this guidance now lives
  in `git-workflow`.
- Skill frontmatter descriptions may now be up to 120 characters each, with a
  2,000-character pack-wide description budget enforced by the validator.
- `api` now treats continuation tokens such as cursors, page tokens, sync
  tokens, and resume tokens as caller input and requires explicit
  invalid-token behavior instead of silent position fallback.
- `workflow` now includes a documentation check in the completion loop, and
  `documentation` clarifies when explanatory comments should capture
  non-obvious why/how context without encouraging comment-count targets.
- Consult doctrine now explicitly says skills ride on host harnesses rather than
  replacing browser control, delegation, tool use, memory, planning, or
  system-prompt orchestration.
- `workflow` now separates internal Consult skill routing from user-facing
  readiness notes, so agents translate skills into domain lenses and exclude
  product scope instead of listing irrelevant tools.
- `documentation` now supports refining vague product ideas into problem,
  audience, smallest useful outcome, non-goals, assumptions, and proof before
  whiteboarding or implementation.
- `security`, `workflow`, `code-review`, and `refactoring` now make context
  trust and simplification guidance more concrete.
- Eval commands now use the Pi Do Eval **Bench**, **Regression**, and
  **Trial** vocabulary; the duplicate experiment command/scripts and config
  surface were removed.
- Consult eval suites now use Pi Do Eval's file-backed `eval/suites/*.yaml`
  workflow; `eval.config.ts` is limited to profile, Bench, judge, timeout,
  and budget policy.
- Consult eval trial metadata now lives in `eval/trials/*/trial.yaml`; generic
  Trial, Regression, and Bench runner code is provided by Pi Do Eval instead
  of project-local TypeScript.

### Fixed

- `consult` now exposes its dependency skills and runtime extensions
  through its Pi manifest, so `pi install npm:consult` activates the
  skills, Interface Design Gate, proof-first runtime, and whiteboarding guard in
  one install.
- `./setup.sh` now prunes legacy Consult-owned `~/.codex/skills/` links when the
  Consult Codex plugin is installed and warns that Codex can still duplicate Consult
  via direct `~/.agents/skills/` discovery if both install paths stay enabled.

## [2.2.0] (2026-04-26)

### Added

- `workflow` master entrypoint skill: load on every software
  engineering task, identify the risk profile, and select the narrower
  Consult skills that apply.
- Acceptance-clarity and branch-hygiene gates in the `workflow` skill
  flow, with matching tripwires.
- Requirements and acceptance criteria coverage in the `documentation`
  skill, plus a new `references/requirements-and-acceptance.md`.
- Codex plugin packaging under `plugin/.codex-plugin/`.
- API evolution reference in the `api` skill.
- `data-first` and `architecture` skills (extracted from the prior
  `domain-design` skill).
- `ui-design` skill (replacing the prior `frontend` skill).
- Skill anatomy validator at `scripts/validate_skill_anatomy.py` and
  pre-commit hook at `.githooks/pre-commit`.
- `LICENSE` (MIT), `CONTRIBUTING.md`, `SECURITY.md`, and this
  `CHANGELOG.md`.
- `license` and `keywords` fields in the Claude plugin manifests so
  marketplace listings have complete metadata.
- Release script at `scripts/release.sh` to bump every manifest
  version, promote `[Unreleased]` in the changelog, run validators,
  commit, and tag in one pass.

### Changed

- README repositioned: Consult is presented as ambient; agents use
  `workflow` automatically rather than via a `/`-style command.
- Documentation skill description and triggers expanded to cover
  PRDs, specs, user stories, and acceptance criteria.

### Removed

- `domain-design` skill (split into `data-first` and `architecture`).
- `frontend` skill (replaced by `ui-design`).
- `scripts/sync_agents_md.py` and its tests (replaced by the anatomy
  validator workflow).
