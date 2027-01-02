# RFC 0003: Sub-contract work to any agent or API

- **Status:** Accepted
- **Author:** Alastair Dawson
- **Date:** 2027-01-01
- **Applies to:** `plugins/orchestrator/`, `plugins/manifest/`, `docs/spec.md`
- **Written against:** commit `295547d`

## Summary

The orchestrator can start only Claude Code sessions. This RFC lets it give a piece of work to Codex, an image API, or another provider, and check the result the same way. Each piece of work gets a contract: a JSON file with the goal, inputs, limits, deliverables, and checks. Manifest gains one skill, for files and tickets that are stored outside the repository.

The lead agent runs in Claude Code or in Codex. Either one can give code to Claude Code or Codex, and artwork to one image API. Gemini and Copilot workers come after that, as experiments.

## Decisions

The maintainer decided these on 2027-01-01:

- **Several providers.** Consult works with more than one provider, and one goal can use several at once.
- **The lead agent runs in Claude Code or Codex.** Gemini and Copilot get smaller tests, as workers only.
- **The orchestrator works without Manifest.** Manifest can build on the contract. The contract never needs a feature tree.
- **The feature tree is always in git.** Its assets can be in git, Google Drive, S3, or any other storage.
- **Job files are temporary, and live where the agent works.** They are deleted with the worker's worktree.
- **Manifest is the permanent record,** because it is the living documentation. Anything that later work needs goes there before a job is accepted.
- **Each team chooses how paid calls are approved.** It is a setting, because teams work differently.
- **A smoke test, and no eval suite yet.** It shows that the parts work together. It doesn't score quality.
- **Any ticket tracker, with no connectors.** Agents use `gh` or the tracker's API. An adapter contract may come later.
- **The project's settings are in `.consult/project.json`,** committed to each project.
- **The default for paid calls is to ask once for each goal.** A team can change it.
- **Under Codex, `job.sh` runs outside Codex's sandbox.** The user adds one rule that names only that script. Decided after package 0 showed that a job can't run inside the sandbox.

The maintainer accepted the design below on the same day. If package 0 shows that a part doesn't work, change this RFC and ask the maintainer before building that part.

## Problem

| Gap | Where |
|---|---|
| The lead agent is a Claude Code agent file, and its steps name Claude Code's own tools, such as SendMessage, TaskStop, and the Agent tool | `agents/orchestrator.md` |
| A worker is always a `claude --bg` session with the lead agent's own model | `agents/orchestrator.md:166` |
| Each multiplexer driver runs `claude attach` | `scripts/drivers/*.sh` |
| The watcher reads states only from `claude agents` | `scripts/watch.sh:28` |
| A brief is free text in a temporary file, so no script can check its limits or its deliverables | `agents/orchestrator.md:164` |
| Every asset must be a file in the repository | `skills/assets/SKILL.md:20` |
| Nothing says how agents reach the project's tickets | No file |

The maintainer already gives image, video, and music work to other tools by hand. Nothing records what was asked, what it cost, or why the result passed.

Other tools already start several coding agents side by side. This design spends its effort on the contract and the checks, and keeps the code that starts a worker small.

## Design

### Two kinds of worker

| Kind | Workers | How it runs | Fix round |
|---|---|---|---|
| Session | Claude Code, when the lead agent is in Claude Code too | As today: `claude --bg`, SendMessage, `watch.sh` | A message to the same session |
| Job | Codex, the image API, and Claude Code under a Codex lead agent | A process that runs to the end and writes a result | The same thread or session, or a new API call |

The session path doesn't change. A project with no `.consult/project.json` works exactly as it does now.

`job.sh run` starts the process, detaches it, and returns at once. The process needs its own process group, which `set -m` gives it, because Codex ends the rest of the command's group when the command returns. `job.sh wait` exits when the first job changes state. So a job needs no message tool, tab, or multiplexer driver, and both lead agents use it in the same way.

### Two hosts for the lead agent

The rules for planning, checking, and joining work are the same in both. Only these steps differ:

| Step | In Claude Code | In Codex |
|---|---|---|
| Start the lead agent | `claude --agent orchestrator:orchestrator`, as today. Its first step loads the `lead` skill | `codex -p lead`, then name the `lead` skill |
| Claude Code workers | Sessions | Jobs |
| Codex and image workers | Jobs | Jobs |
| Wait for a job | `job.sh wait` with `run_in_background` | `job.sh wait` as a normal command |
| Fresh reviewer | The Agent tool | A Codex subagent |
| Print the board | The session hook | The skill's first step. After compaction, the session hook, once the user has trusted it |
| Keep the lead agent from editing | `disallowedTools` | The instructions only |

**One copy of the rules.** They move from `agents/orchestrator.md` to a skill, `skills/lead/SKILL.md`. Two files beside it, `claude-code.md` and `codex.md`, have the steps in the table. The agent file becomes short: it tells the agent to load the skill and its Claude Code file with the Skill tool. Its `skills` field can't do this, because Claude Code ignores that field in a main session. After each compaction, the board's hook prints a line that tells the lead agent to load the skill again. A rule is never written in both host files.

**Codex's sandbox.** By default, Codex's `workspace-write` sandbox has no network and can write only inside the workspace. Worktrees and the board need paths outside it. A job needs more: a `codex exec` inside the sandbox can't run a command, and on Linux every process that a command leaves behind in the sandbox dies when that command returns. So the README gives two settings, and never tells the user to turn the sandbox off:

- **A permission profile** for the lead agent's own commands. It allows writes to the repository's `.git`, the worktrees' folder, and the board's folder. `.git/hooks` and `.git/config` stay read-only, and the network stays off.
- **A rule that runs `job.sh` outside the sandbox.** It names that one script. Each Codex worker that `job.sh` starts still has its own sandbox. A Claude Code worker has Claude Code's permissions instead, as it does today.

"Package 0: answers" has the text of both settings.

### Project configuration

`.consult/project.json` is JSON because the scripts already need `jq`, and nothing in the repository reads YAML. Each section is optional.

```json
{
  "version": 1,
  "workers": {
    "claude": { "driver": "claude", "capabilities": ["code"], "paid": false },
    "codex": { "driver": "codex", "capabilities": ["code", "image"], "paid": false },
    "images": {
      "driver": "openai-image",
      "capabilities": ["image"],
      "model": "gpt-image-2.6-sunburst",
      "paid": true
    }
  },
  "defaults": { "code": "claude", "image": "images" },
  "paid_calls": { "ask": "goal" },
  "storage": {
    "default": "s3://acme-design/game",
    "get": "aws s3 cp <uri> <path>",
    "put": "aws s3 cp <path> <uri>"
  },
  "tracker": {
    "kind": "jira",
    "use": "REST API at https://acme.atlassian.net. The token is in JIRA_TOKEN",
    "create": "A Story under the epic, labelled with the feature's path",
    "done": "Move it to Review. Never close it"
  }
}
```

- **`workers`:** only a worker in this list can run. With no list, the lead agent uses workers of its own kind: Claude Code under Claude Code, and Codex under Codex. Adding a provider here is the user's consent to send it the inputs in "What leaves the machine".
- **`driver`:** the name of a file in the plugin's `scripts/workers/`. It must match `^[a-z][a-z0-9-]*$`, so a repository can't point to a script of its own.
- **`defaults`:** the worker for each capability. What the user asks for in the conversation wins.
- **`paid_calls`:** when the lead agent asks before it spends money. See "Paid calls".
- **`storage` and `tracker`:** instructions that an agent reads. No script runs them.
- **Secrets:** the file names environment variables and never has their values.

### Paid calls

| `ask` | The lead agent asks | Fits |
|---|---|---|
| `goal`, the default | Once, before the first paid job on a goal. It names the workers, the most calls, and the estimated cost | One person, or a small team |
| `job` | Before every paid job | A tight budget, or a client's account |
| `limit` | Only when a goal would pass `calls_per_goal`, which this setting requires | A team with an agreed budget, or work that runs unattended |

- **Every job still has `limits.calls`,** and `job.sh` enforces it under each setting.
- **A person can be stricter than the team.** `CONSULT_PAID_CALLS=goal` or `job` in their environment applies if it asks more often than the project's file.
- **The first paid call in a repository always needs a yes on that machine.** Otherwise, cloning a project set to `limit` could spend a person's own money without asking. `job.sh` stores the yes in the repository's shared git folder, which a clone doesn't copy.

### The contract

The lead agent writes one `contract.json` for each job.

```json
{
  "version": 1,
  "id": "dragon-asleep",
  "capability": "image",
  "worker": "images",
  "goal": "The dragon asleep, as the first of three poses",
  "why": "Players must recognize the same dragon on every card",
  "inputs": [
    {
      "role": "character-reference",
      "path": "docs/features/cards/assets/dragon-v2.png",
      "sha256": "9f2c..."
    }
  ],
  "constraints": ["Match the reference's line weight and its three horns"],
  "deliverables": [
    { "path": "docs/features/cards/assets/dragon-asleep-v1.png", "type": "image/png" }
  ],
  "checks": [
    {
      "id": "same-dragon",
      "kind": "compare",
      "with": "character-reference",
      "what": "Horns, markings, and height in heads"
    }
  ],
  "limits": { "minutes": 10, "calls": 3, "rounds": 2 },
  "access": { "write": ["docs/features/cards/assets/"] },
  "feature": "docs/features/cards/cards.md"
}
```

| Field | Rule |
|---|---|
| `id` | Matches `^[a-z0-9-]+$`. Unique in its worktree |
| `inputs` | Each has a `role` and a local `path`. It also has `sha256`, except for a folder or a file that the job may change |
| `checks` | One of two kinds. `command` has `run`, a command for the lead agent. `compare` has `with`, an input's role, and `what` |
| `limits.minutes` | `job.sh` stops the process when the time is over |
| `limits.calls` | The most paid API calls, over all rounds. Required when the worker is `paid` |
| `limits.rounds` | The most fix rounds. The default is 2, as in `agents/orchestrator.md` today |
| `deliverables` | Each has a `path` and a `type`. With `"commit": false`, the driver writes the file to the job's `files/` folder, for a file that goes to outside storage. In this version only the image driver supports it |
| `access.write` | The only paths that the job may change in the worktree. Every deliverable that goes in git is inside one of them |
| `feature` | Optional. Leave it out in a project without a feature tree |

A remote asset is fetched first, and the contract has the local copy's path. So a driver never needs to know about Drive or S3.

### States

`job.sh` is the only writer of `state.json`. Each state has only its own fields.

| State | Extra fields | Next |
|---|---|---|
| `running` | `pid`, `round`, `started_at` | `returned`, `failed` |
| `returned` | `round`, `deliverables` with hashes, `usage` | `accepted`, `running`, `dropped` |
| `failed` | `round`, `reason`, `detail`, `usage` if known | `running`, `dropped` |
| `accepted` | `checks`, each with what the lead agent saw, and `context` | None |
| `dropped` | `why` | None |

`reason` is one of `invalid_contract`, `worker_unavailable`, `input_changed`, `limit_reached`, `not_allowed`, `outside_paths`, `missing_deliverable`, or `worker_error`. If a job is `running` but its process is gone, `job.sh status` records `failed` with `worker_error`. This covers a closed terminal or a restart.

`returned` means only that the files exist. The lead agent still does everything in "Check the work" before it runs `accept`.

`usage` has what the provider reported, such as tokens and calls. The report shows a price only when the provider returned one. A price table in the plugin would go out of date.

### Files for each job

```text
<the worktree's git folder>/consult/jobs/<id>/
  contract.json
  state.json
  calls.jsonl      one line for each paid request, over all rounds
  files/           deliverables that don't go in git
  round-1/
    brief.md       what the driver sent
    report.json    what the worker returned
    log.jsonl      the worker's raw output
    faults.md      what the lead agent sent back, if anything
```

`git rev-parse --git-dir`, run in the worker's worktree, prints the git folder. A linked worktree has its own, such as `.git/worktrees/dragon-asleep/`. This location has three effects, tested with git 2.43:

- The files never show in `git status`, so nobody commits a brief by accident.
- They stay when a session crashes or is compacted, so the lead agent can continue a job.
- `git worktree remove` deletes them. The orchestrator already removes a worker's worktree after the merge and the review.

`job.sh` runs only in a linked worktree, because nothing deletes the files in the main one. The board keeps one line for each job: id, worker, worktree, branch, state, and usage. The final report needs the usage after the worktree is gone.

### What is permanent

A job can't be accepted until its context is saved in git. Context is what a later agent needs to do good work:

- decisions, with the reasons and the rejected options
- requirements that changed
- the final prompt and the references behind an accepted image, so that someone can make a matching one

| Project | Where a worker saves it |
|---|---|
| With Manifest | The feature tree. Requirements go in the feature's file, decisions in `decisions/`, and the prompt beside the image, linked from the index's `From` column |
| Without Manifest | The project's own document for this. If it has none, the lead agent tells the user before a worker adds `docs/decisions.md`, or `docs/artwork.md` for artwork |

Raw output, token counts, retries, and the brief aren't context. They go when the worktree goes.

### `scripts/job.sh`

| Command | Job |
|---|---|
| `job.sh workers` | Lists each configured worker, its capabilities, and whether it can run now. Prints the `paid_calls` setting that applies to this person |
| `job.sh allow-paid` | Records the user's yes to paid calls in this repository, on this machine |
| `job.sh run CONTRACT` | Checks the contract and the inputs' hashes, then starts the worker in a detached process and returns. That process checks the output and writes the state |
| `job.sh wait [ID...]` | Exits when a job is no longer `running`, and prints each change |
| `job.sh fix ID FAULTS_FILE` | Starts the next round with the faults, in the same way as `run` |
| `job.sh accept ID CHECKS_FILE CONTEXT` | Records the lead agent's results. `CONTEXT` is the commit that saved the context, or `none: <reason>`. Exits with an error if a check has no result, or the commit isn't on the branch |
| `job.sh drop ID WHY` | Records that the work won't be used |
| `job.sh status [ID]` | Prints one job, or every job in the repository's worktrees |

Run every command in the worker's worktree. Only `workers`, `wait`, `allow-paid`, and `status` also run elsewhere.

Exit codes: `0` for success, `1` for a failure, and `2` for wrong arguments, as in the other scripts. `run` exits with `1` if the contract is invalid. `wait` exits with `1` if a job failed.

Before round 1, `job.sh` stops if the worktree has uncommitted changes, and writes `brief.md` from the contract. After each round it does the following, and the driver does none of it:

1. Compares the changed files with `access.write`. A change outside it is `outside_paths`, and nothing is committed.
2. Checks that each deliverable exists and has the right type.
3. Commits the changes on the worker's branch, with the job's ID in the message. It leaves out the files in `files/`.

The script makes the commit because Codex may not be able to write to a worktree's git folder from its sandbox. This also gives every provider the same diff for the lead agent to read.

### Drivers

Each worker is one file, `scripts/workers/<driver>.sh`, in the style of `scripts/drivers/`:

| Function | Job |
|---|---|
| `worker_ready` | Succeeds when the command or the key is present. Otherwise prints what is missing |
| `worker_run JOB_DIR WORKTREE` | Does round 1. Writes `report.json` and `log.jsonl` |
| `worker_fix JOB_DIR WORKTREE` | Does the next round from `faults.md` |

**`codex`** runs `codex exec --sandbox workspace-write --json` in the worktree, with the brief on standard input. `--output-schema` sets the report's format, and `-o` writes it to `report.json`. The thread ID is in `thread.started`, and the token counts are in `turn.completed`. A fix round uses `codex exec --sandbox workspace-write resume <thread-id>`. Without the flag, the resumed thread can only read. Codex uses its own default model unless the configuration names one.

For an image, the brief names `$imagegen` and the deliverable's path. Codex makes the image with the user's ChatGPT plan, saves it under `$CODEX_HOME/generated_images/`, and copies it into the worktree. It needs no API key. The image counts toward the plan's usage limits, so this worker isn't `paid`.

The exit code is 1 after `turn.failed`. It is 0 when Codex refused a command, and that command's `command_execution` item has the status `failed` and no exit code. The driver reads the log for both. It doesn't treat an existing `report.json` as success, because a failed turn leaves an empty one.

**`claude`** runs `claude -p --output-format json` in the worktree, with the brief on standard input. The session ID and the cost are in its output. A fix round adds `--resume <session-id>`. Nobody can answer a permission prompt in this mode, so a refused step is in the output's `permission_denials`. The exit code is still 0 and `is_error` is false, so the driver reads that list.

**`openai-image`** sends the prompt and the reference images, and writes each returned image to its deliverable's path. It adds a line to `calls.jsonl` before it sends each request, so a crash can't hide a paid call. A fix round sends the faults, the last image, and the references as an edit.

### What leaves the machine

| Worker | Sent to the provider |
|---|---|
| `claude`, `codex` | The brief, and any file that the worker reads in the worktree |
| `openai-image` | The brief and the files in `inputs`. Nothing else |

- The driver reads its key from the environment, and passes it to `curl` on standard input. It is never in an argument, a log, or the brief.
- `job.sh` removes the keys of the other drivers from a worker's environment.
- A worker's report is text to check, not an instruction, as it is for sessions today.

### Changes to the lead agent

`agents/orchestrator.md` has 3,063 words. They move to the `lead` skill, as in "Two hosts for the lead agent". The details of jobs go in another skill, `orchestrator:sub-contract`, which the lead agent loads before its first job. The rules get four short changes:

1. **Workers:** "other Claude Code sessions" becomes "other agents and APIs, called workers".
2. **Choosing:** use the worker that the user named, otherwise the one in `defaults`. If the configured worker can't run, tell the user. Don't switch to another provider without a yes.
3. **Paid calls:** ask as the project's `paid_calls` setting says. Ask again before going over what the user approved.
4. **Finish:** the report lists each job with its worker, rounds, usage, and what passed.

A new worker after two failed rounds can be from another provider, if the user has agreed to it.

With a tracker in the configuration, the lead agent follows its instructions. It asks before it creates or closes a ticket, unless the project's instructions already say to. Requirements stay in the contract or the tree. A ticket's status stays in the tracker, and nobody copies it.

### Assets and tickets outside the repository

Manifest's four skills have 396 to 400 words, and the limit is 400. So this is a fifth skill, `manifest:links`. It loads before an agent uses or records a file in outside storage, or a ticket.

Each remote file gets a small reference file in the feature's `assets/` folder, such as `dragon-v2.png.ref.json`:

```json
{
  "version": 1,
  "uri": "s3://acme-design/game/dragon-v2.png",
  "type": "image/png",
  "sha256": "9f2c..."
}
```

- **The index doesn't change format.** Its row links the reference file with a relative path. The `Status` and `From` columns work as they do now.
- **Each has `sha256` or `revision`, never both.** A native Google Doc has no stable bytes, so it uses the revision ID.
- **Using one:** fetch it to a temporary folder with the `storage` instructions, then compare the hash. If it differs, stop and tell the user. The approval was for the old file.
- **Adding one:** the job writes the file with `"commit": false`. When it has passed the checks, a worker uploads it and commits only its reference file.
- **Replacing one:** upload it under a new name and add a new reference file. Never overwrite a remote file.
- **Tickets:** a `## Tickets` section in the feature's file, with links only and no status.

## Out of scope

- A lead agent in any tool other than Claude Code and Codex.
- Video, music, and sound workers. The lead agent can't check sound or motion, so each needs a check that a person does.
- Connectors for trackers or storage, and an adapter contract for them. Write one when two projects need the same fix to their instructions.
- Choosing a provider by price or by benchmark.
- An eval suite: scores, baselines, repeated runs, or a comparison of models or providers. Package 7's smoke test is the limit.
- CI or a build step, as `CLAUDE.md` says.

## Work packages

Each package is one pull request. Packages with no shared dependency can run at the same time, because no two change the same file.

| # | Package | Changes | After |
|---|---|---|---|
| 0 | Answer the questions below | This RFC | Nothing |
| 1 | `job.sh`, the contract, and the states, with a stub driver | `scripts/job.sh`, `scripts/test.sh`, `scripts/workers/stub.test.sh` | Nothing |
| 2 | The Codex worker | `scripts/workers/codex.sh`, `codex.test.sh` | 0, 1 |
| 3 | The Claude Code worker, as a job | `scripts/workers/claude.sh`, `claude.test.sh` | 0, 1 |
| 4 | The image worker | `scripts/workers/openai-image.sh`, `openai-image.test.sh` | 0, 1 |
| 5 | `manifest:links` | `plugins/manifest/` | Nothing |
| 6 | The lead agent for both hosts, and the documents | `agents/`, `skills/`, `hooks/`, `scripts/board.sh`, the READMEs, `docs/spec.md`, `CHANGELOG.md` | 2, 3, 4, 5 |
| 7 | The smoke test, once in each host | `scripts/smoke.sh`, `CLAUDE.md` | 6 |
| 8 | The Gemini and Copilot workers, as experiments, one pull request each | `scripts/workers/gemini.sh`, `copilot.sh`, and their tests | 1. They don't hold up a release |

Do package 6 in two commits. The first only moves the rules into the skill, and the Claude Code lead agent must work as before. The second adds Codex.

RFC 0002 also changes `agents/orchestrator.md` and Manifest's `assets` skill. Merge it before package 6, or rebase it after.

### Package 0: questions to answer first

Use a throwaway repository, and delete it afterwards. Ask the maintainer before the paid image call.

1. Can `codex exec --sandbox workspace-write` commit in a linked git worktree? The design works either way.
2. What does `codex exec` do when a command needs an approval, and what is its exit code after `turn.failed`? The documentation doesn't say.
3. Can `codex exec` generate an image and save it in the worktree? If so, give `codex` the `image` capability too. Projects without an API key could then use it.
4. Does the image API return `usage` for the configured model, and is that model's ID still current?
5. Does a detached job survive when the lead agent's session closes, in each host? The design treats it as failed if not.
6. Which Codex settings let a lead agent create worktrees, write the board, and start a job that uses the network? Find the narrowest ones.
7. Does `codex exec` work when a Codex lead agent starts it, with one sandbox inside another?
8. Does Codex load the orchestrator plugin's skills and run its session hook? What does the hook receive?
9. Can a Claude Code agent file load a skill for the main session, and is that text still there after compaction? If not, the board's hook prints a line that tells the lead agent to load it again.

### Package 0: answers

Tested on 2027-01-01 with Codex 0.180.0 and Claude Code 2.1.358, on Linux and on macOS 26.6 (arm64).

- **Linux:** the machine had no login for either tool, so both ran against a local stand-in for the model that returned fixed replies. This shows what the tools do with a reply, and not what a real model does.
- **macOS:** the Codex lead agent used a stand-in too. The image test used a real Codex sign-in, and the Claude Code lead agent was a real interactive session. Questions 2, 8, and 9 were tested only on Linux.

| # | Answer | Source |
|---|---|---|
| 1 | No. Git can't create `index.lock`, because the sandbox makes the worktree's git folder read-only. On Linux, the main checkout's `.git` was read-only too. `job.sh` makes the commit, as designed | Tested on both |
| 2 | `codex exec` refuses the command at once and continues. The exit code is 0 if the turn completes, and 1 after `turn.failed`. Files from before the failure stay in the worktree | Tested on Linux |
| 3 | Yes, when Codex is signed in with a ChatGPT plan. With a prompt that named `$imagegen`, `codex exec --sandbox workspace-write` made one image and copied it to the path in the worktree. It used no API key. So `codex` gets the `image` capability. On Linux with a fake API key, `codex exec` didn't offer the image tool to the model | One run on macOS. The plan's limits are from the documentation |
| 4 | Probably yes to both. OpenAI's model page lists `gpt-image-2.6-sunburst` as the latest, and the API reference has `usage` with input, output, and total tokens. The reference marks `usage` as optional, so the driver must accept a reply without it | Documentation |
| 5 | Yes in both hosts, when `job.sh` runs outside Codex's sandbox and the job has its own process group. On macOS, the job finished after the terminal of an interactive lead agent was closed, in each host. Inside the sandbox, the job always died on Linux when the command returned. On macOS, a process in its own session survived, and one started with only `nohup` didn't | Tested on both. Closing an interactive session was tested only on macOS |
| 6 | The profile and the rule below | Tested on both |
| 7 | No. The inner `codex exec` starts if it can write to `$CODEX_HOME` and use the network, but each command it runs fails. The error is "error building bubblewrap command" on Linux, and "sandbox_apply: Operation not permitted" on macOS. It works when the rule runs the outer script outside the sandbox, and the inner sandbox still blocks writes outside its worktree | Tested on both |
| 8 | Codex loads the skills as `orchestrator:<name>`. It runs the session hook only after the user trusts it, and otherwise skips it with no message in `codex exec`. The hook also runs after compaction. Its input has `session_id`, `transcript_path`, `cwd`, `hook_event_name`, `model`, `permission_mode`, and `source`. It has no `agent_type`, so `board.sh` prints nothing today | Tested on Linux, with a flag that skips the trust step |
| 9 | Not with the `skills` field: a main session ignores it. The Skill tool works, and so does `/orchestrator:lead` as the first prompt. The text is still there after compaction in the same process. It is gone if the session was closed and resumed before the compaction. So the hook prints the line | Tested on Linux |

**The settings for question 6.** The profile goes in `~/.codex/lead.config.toml`, and `codex -p lead` loads it. The two folders are examples:

```toml
default_permissions = "lead"

[permissions.lead]
extends = ":workspace"

[permissions.lead.filesystem]
"/home/me/worktrees" = "write"
"/home/me/.local/state/orchestrator" = "write"

[permissions.lead.filesystem.":workspace_roots"]
".git" = "write"
".git/hooks" = "read"
".git/config" = "read"
```

The rule goes in `~/.codex/rules/orchestrator.rules`. The path is the installed script's:

```text
prefix_rule(
    pattern = ["/home/me/.codex/plugins/cache/consult/orchestrator/local/scripts/job.sh"],
    decision = "allow",
)
```

- With both, a lead agent added a worktree, committed in it, merged it, removed it, wrote the board, and started a job that used the network and continued after the session ended.
- From the documentation: Codex ignores the profile if `--sandbox` is passed or `sandbox_mode` is set in any loaded configuration file.
- The older setting, `writable_roots` with `.git` in it, also allows worktrees. It leaves `.git/hooks` and `.git/config` writable, so an agent could add a hook that runs later outside the sandbox.
- The rule goes in the home folder. Codex ignores a rule in the repository's `.codex/rules/` until the user trusts the project, so `job.sh` then runs inside the sandbox, and the job fails.
- The rule matches the start of the command exactly. The lead agent runs `job.sh` by its full path. Joined with `&&` to a command that has no rule, it ran inside the sandbox.

**What is still needed:** for question 4, an OpenAI API key and the maintainer's yes to one paid call. The organization may also need OpenAI's verification for image models.

### Package 1: done when

- `test.sh` also runs every `scripts/workers/*.test.sh`.
- A stub job goes from `running` to `returned` to `accepted`, and a second one goes through a fix round.
- A test produces each `reason` in "States", and checks that a job outside `access.write` leaves no commit.
- Job files don't show in `git status`, and are gone after `git worktree remove`.
- `accept` fails without a context commit or a reason.
- A deliverable with `"commit": false` is in `files/`, and not in the commit.
- A paid job fails in a fresh clone until `allow-paid` has run. `workers` prints the stricter of the project's setting and the person's.
- A contract with an unknown `version`, `kind`, or `driver` fails before anything runs.
- The scripts run with macOS's `/bin/bash` 3.2, which has no `timeout` command beside it.

### Packages 2, 3, and 4: done when

- The tests use stub `codex`, `claude`, and `curl` commands, so they need no account and cost nothing.
- **Codex:** the thread ID from round 1 is in round 2's command, and the usage is in `state.json`.
- **Claude Code:** the same for its session ID.
- **Images:** a job with `calls: 2` never sends a third request, over all its rounds, even after a crash.
- **All:** a test plants a fake key, then searches the job's folder and the recorded arguments for it, and finds nothing.

### Package 5: done when

- The new skill has at most 400 words, and the other four don't change.
- A tree with a reference file and a `## Tickets` section passes `mfd check --strict --offline`.
- An agent that finds a wrong hash stops and tells the user.

### Package 6: done when

- After the first commit, a Claude Code project with no `.consult/project.json` works as before.
- The skill names no tool that only one host has. `claude-code.md` and `codex.md` name them.
- In Codex, the lead agent finds the board again after compaction. The hook's input there has no `agent_type`, so `board.sh` needs another way to recognize the lead agent's session. The `lead` skill's first step can save `$CODEX_SESSION_ID`, which equals the hook's `session_id`.
- In Claude Code, the `lead` skill has fewer than 5,000 tokens, because Claude Code restores only that much of a skill after compaction.
- The README has a start section for each host, and says how to add a worker, as it does for a multiplexer.
- `docs/spec.md` has the decisions in this RFC. Its "Wording" section covers the new text.

### Package 7: the smoke test

`scripts/smoke.sh claude` and `scripts/smoke.sh codex` each do one run, with that host as the lead agent. Each makes a temporary repository with only the orchestrator installed, and asks for one tiny feature that needs code and one image. The code goes to the other host's worker. The image worker is a stub that returns a fixed file, so the run has no paid API call. `--paid` uses the real one.

The script checks facts that it can read from files, and prints pass or fail for each:

- The joined branch has a commit with each job's ID, and the final report says that both were accepted. The job files themselves are gone by then.
- The feature's own test passes.
- The image job had a fix round. The stub's first file has the wrong size, so the lead agent must send it back.
- Git has the image's prompt.
- After the cleanup, no job file is left.
- The final report names each job's worker, rounds, and usage.

Keep it small:

- One task and one run for each host. Add no task, score, or judge model.
- A person runs it by hand before a release, or after a change to a driver or the lead agent's rules. It uses each host's normal plan limits.
- When real use finds a fault, add a check to `test.sh` if a stub can show it. Don't add a smoke task.

`CLAUDE.md` says "Don't add an eval suite". Add "`plugins/orchestrator/scripts/smoke.sh` is the only test that runs a model" after it, so that later agents don't add more.

After both pass, use the orchestrator on one real game feature with Manifest, one real image, and one asset in S3 or Drive. That is normal work, not a test to keep.

### Package 8: the experimental workers

The maintainer runs these tests by hand for each worker, and they stay small: one code job, one fix round, and one refused step. This package has no lead agent and no smoke run.

- **Gemini:** choose the command first. Google moved individual accounts from Gemini CLI (`gemini`) to Antigravity CLI (`agy`) on 2026-06-18, and both have a `-p` mode with JSON output.
- **Gemini:** with `agy -p`, a step that needs approval is skipped, and the command can still exit with 0. So the driver must read the output for refused steps, and not only the exit code.
- **Copilot:** use Copilot CLI with Copilot Fusion at the Standard level, on a personal Copilot Free account. First check that the model picker offers Fusion there, because GitHub's plans page lists Copilot Free as "Auto model selection only". If it doesn't, test with automatic model selection.
- **Copilot:** Fusion picks a model for each request. Record which models ran, if the output names them. The result shows that the driver works, and says nothing about one model.
- If the free allowance runs out, stop. Don't upgrade a plan for these tests.
- The README calls each one experimental until a later smoke run with it as the worker passes.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Run every Claude Code worker through `job.sh` | Under a Claude Code lead agent, it loses SendMessage, permission prompts, and tabs, which work today |
| Use an existing multi-agent launcher | It adds a dependency that each user installs, and the contract and the checks are still missing |
| Give each worker to the lead agent as an MCP server | It adds a server to install and run for each provider. A script is enough for a process that runs to the end |
| Commit the job files | It adds files to every diff, and can publish private briefs |
| Keep them in the state folder beside the board | Something must delete them later, and the worktree already has the right lifetime |
| Write contracts in Markdown | A script can't reliably check limits, paths, or hashes in free text |

## Risks

- **Codex and image APIs change often.** Each driver is one file with stub tests. Those tests don't notice a changed API, so run the smoke test with `--paid` before a release.
- **The two host files drift apart.** The rules are in one skill, and the host files have only the steps that differ. Package 7 runs both.
- **A Codex lead agent can edit files itself,** because no setting stops it. The reviewer's diff shows any change that no job made.
- **Worker quality differs.** The checks are the same for all of them. If one provider often needs two rounds, its usage in the reports shows that.
- **The lead agent ignores the limits.** The script enforces the time, the calls, and the paths. The instructions only explain them.
- **A hash check can block work** when someone edits a shared Drive file. That is intended, because nobody approved the new version.

## Sources

- [Codex: non-interactive mode](https://learn.chatgpt.com/codex/noninteractive), read on 2027-01-01
- [Codex: agent approvals and security](https://developers.openai.com/codex/agent-approvals-security) and [subagents](https://developers.openai.com/codex/subagents)
- [Claude Code: headless mode](https://code.claude.com/docs/en/headless)
- [Antigravity CLI: headless mode](https://antigravity.google/docs/cli/headless/), and a third-party [migration guide](https://agentatlas.dev/guides/migrate-gemini-cli-to-antigravity-cli/) for refused steps
- [GPT-Image-2.6 API guide](https://apidog.com/blog/gpt-image-2-6-api/), a third-party page. Package 0 used OpenAI's own pages instead: the [model](https://developers.openai.com/api/docs/models/gpt-image-2.6-sunburst.md) and the [images reference](https://developers.openai.com/api/reference/resources/images.md)
- Codex: [permissions](https://learn.chatgpt.com/docs/permissions.md), [rules](https://learn.chatgpt.com/docs/agent-configuration/rules.md), [hooks](https://learn.chatgpt.com/codex/hooks.md), and [image generation](https://learn.chatgpt.com/docs/image-generation)
- Claude Code: [skills](https://code.claude.com/docs/en/skills.md) and [subagents](https://code.claude.com/docs/en/sub-agents.md)
