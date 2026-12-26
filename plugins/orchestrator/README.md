# Orchestrator

A lead agent for Claude Code. You agree features and decisions with it. It
splits the work, runs other Claude Code sessions as workers, checks what they
return, and gives you one combined branch.

It answers for the workers' output as if it had written it: it reads every
diff, runs the checks itself, joins the branches, tests the result, and gets a
fresh review. It doesn't push, open a pull request, or merge into a shared
branch unless you or the project's instructions say to.

## Install

You need Claude Code with background sessions (`claude --bg`), `git`, and `jq`.
Inside Claude Code:

```
/plugin marketplace add dawson-design/consult
/plugin install orchestrator@consult
```

It works without the Consult plugin. With both installed, the workers follow
Consult's design choices.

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
| `hooks/hooks.json` | Prints the board to an orchestrator when its session starts, resumes, or is compacted |
| `scripts/board.sh` | Finds the board: one Markdown file per repository in `~/.local/state/orchestrator/`, with the goal, decisions, and workers |
| `scripts/pane.sh`, `scripts/drivers/` | Open, focus, and close worker tabs |
| `scripts/watch.sh` | Waits until a worker changes state, such as stopping at a permission prompt |
| `scripts/test.sh` | Tests the scripts with stub commands. Run it by hand |
