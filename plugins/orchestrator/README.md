# Orchestrator

A lead agent for Claude Code. You agree features and decisions with it. It
splits the work, runs other Claude Code sessions as workers, checks what they
return, and gives you one combined branch.

It answers for the workers' output as if it had written it: it reads every
diff, runs the checks itself, joins the branches, tests the result, and gets a
fresh review. It doesn't push, open a pull request, or merge into a shared
branch unless you or the project's instructions say to.

While a question or a permission prompt waits for you, every message ends with
"Needs you". It lists each one, the older ones too, with a recommendation for each
question and what waits for it. Each question keeps its number until it is answered,
so you can reply "1 yes, 2 no" to an older message too. A reply to a quick question
ends with one line that counts and names them instead. If a question no longer
matters, the orchestrator tells you that it removed it.

For artwork, you approve one picture before a worker makes the rest of a set. The
orchestrator looks at each image before you do, and compares it with approved
artwork and with what it must show. It sends faults back to a worker, and tells you
the small differences and the doubts that are left. It can't check sound or motion.
A worker records your answer in the feature tree, or in a project document. If there
is neither, the orchestrator tells you before a worker adds `docs/artwork.md`.

## Install

You need Claude Code with background sessions (`claude --bg`), `git`, and `jq`.
Inside Claude Code:

```
/plugin marketplace add dawson-design/consult
/plugin install orchestrator@consult
```

It works alone. Two other plugins in this marketplace add to it.
`/plugin install all@consult` installs all of them, and
[Correct](../correct/README.md):

- **Consult:** the workers follow its design choices.
- **[Manifest](../manifest/README.md):** in a project with a feature tree, the
  orchestrator uses the feature's requirements as its acceptance checks. The
  workers update the tree before the code. At the end you accept or reject the
  requirements that they or the orchestrator added, the decisions that they proposed,
  and the artwork that they made. A feature is approved only when you agreed to its
  current requirements. The board then has only the work in progress.

If a project has a feature tree and you don't have Manifest, the orchestrator
reads the tree's Markdown files. If a project has no tree and you have Manifest, the
orchestrator can suggest one, and a worker starts it only if you say yes. To start a
tree without Manifest, install it first. The tree must be committed on the branch
that the work starts from.

### Plugins in the workers' sessions

Each worker is a new Claude Code session in a new git worktree. It loads your
plugins and runs their hooks, so Consult's rules reach it. What you need to do
depends on the scope that you installed the plugin in:

| Scope | Do workers get the plugin? |
|---|---|
| `user`, the default | Yes |
| `local` | Yes, in every worktree of the repository, with Claude Code 2.1.211 or later. A separate clone doesn't get it |
| `project` | Only when `.claude/settings.json` is committed in the commit that the workers start from. Commit it first |

For `project` scope, each person also does this once on their own machine:

```sh
claude plugin marketplace add dawson-design/consult
claude plugin install <name>@consult --scope project
```

The table was tested on 2026-12-26 with Claude Code 2.1.358 and a plugin whose
hook wrote a file. The sessions ran with `claude -p`, not `claude --bg`.

## Start

In the project's folder:

```sh
claude --agent orchestrator:orchestrator
```

Then describe a feature. Run `claude` in the project once before the first
use and accept the trust question. A background worker can't start in a folder
that isn't trusted.

Workers run in auto mode, whichever permission mode you started the orchestrator
in. To use another mode, tell the orchestrator.

Workers use the same model and effort as the orchestrator, and each is a full
session, so several at once use your plan's limits faster.

To see everything that waits for you, type `/orchestrator:what` at any time. Typing
`/what` works too. The orchestrator checks the conversation, its board, the workers'
reports, and their states again, so it also finds a question that it missed:

- It drops a question only if you settled it or it no longer matters, and tells you
  why. It answers a question itself when the goal and your decisions settle it.
- If a worker's report is no longer in the conversation, it asks the worker when the
  worker is idle. It doesn't wait for the reply, and tells you which workers it asked
  and which it couldn't check.
- It ends with one list. Permission prompts come first, with the tab to answer each
  one in and what it asks for. The questions are numbered, so you can reply "1 yes,
  2 no". If the list is empty but a worker's answer is missing, it names that worker,
  and doesn't say that nothing is open.

The command starts no new work, and only you can start it. In any other session, it
says that it works only in the orchestrator.

## Terminals

Workers are background sessions, so they run in any terminal and keep running
when you close their tab. In a supported multiplexer, each worker also gets a
background tab that you can watch or type in:

| Multiplexer | Detected by |
|---|---|
| Rex | `REX_BLOCK` |
| Herdr | `HERDR_PANE_ID` |
| Tern | `TERN_PANE` |
| tmux | `TMUX_PANE` |

When one runs inside another, the inner one gets the tabs. In any other
terminal, the orchestrator gives you the `claude attach` command.

The orchestrator closes a worker's tab when the work has passed its checks, when
the worker's report has a question for you, or when the worker gets no more work.
It passes your answer on. It opens the tab again for more work or a permission
prompt. After the merge and the review, it removes the worker, its worktree, and
its branch. If the work won't be merged, the worktree and branch stay, and the
final report names them. The feature branch and its worktree stay until you have
taken the work.

When a worker stops at a permission prompt, the orchestrator tells you which
tab has it. It never answers the prompt. Claude Code can decline a prompt that
nobody answers within a few minutes. The worker then reports what it couldn't do.

### Add a multiplexer

Write `scripts/drivers/<name>.sh` with four functions, and add the name to
`drivers` in `scripts/pane.sh`, with multiplexers that run inside others first:

| Function | Job |
|---|---|
| `driver_active` | Succeeds when this shell runs inside the multiplexer |
| `driver_open NAME CWD WORKER_ID` | Runs `claude attach WORKER_ID` in a new tab without taking focus, and prints the pane's id |
| `driver_focus PANE_ID` | Brings the pane's tab to the front |
| `driver_close PANE_ID` | Closes the pane |

Add a case to `scripts/test.sh`, which uses stub commands, then try it in
the real multiplexer.

## Files

| File | Job |
|---|---|
| `agents/orchestrator.md` | The agent's instructions |
| `skills/what/SKILL.md` | `/orchestrator:what`, which lists what waits for you |
| `hooks/hooks.json` | Prints the board to an orchestrator when its session starts, resumes, or is compacted |
| `scripts/board.sh` | Finds the board: one Markdown file per repository in `~/.local/state/orchestrator/`, with the goal, decisions, and workers |
| `scripts/pane.sh`, `scripts/drivers/` | Open, focus, and close worker tabs |
| `scripts/watch.sh` | Waits until a worker's state changes, or what it waits for, such as a permission prompt |
| `scripts/test.sh` | Tests the scripts with stub commands. Run it by hand |
