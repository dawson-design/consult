#!/bin/bash
# Waits until a background Claude Code worker changes state, then prints every
# change and exits. The orchestrator runs it in the background, so the exit
# starts its next turn. Idle notices don't cover a worker that waits on a prompt.
#
#   watch.sh WORKER_ID=STATE...    such as watch.sh 4ddce905=working
#
# States come from claude agents: working, blocked, done, failed, stopped. A
# worker that is no longer listed prints as "gone".
set -euo pipefail

# A short wait, because a worker can go from one prompt through working to the
# next prompt, and both prompts read as blocked.
seconds=${WATCH_SECONDS:-2}

[ $# -gt 0 ] || { echo "usage: watch.sh WORKER_ID=STATE..." >&2; exit 2; }
for pair in "$@"; do
    [[ "$pair" =~ ^[A-Za-z0-9-]+=[a-z]+$ ]] || { echo "invalid argument: $pair" >&2; exit 2; }
done

# Prints one line for each worker whose state differs from the given one.
changes() {
    claude agents --json --all | jq -r '
        (map(select(.id) | {key: .id, value: .}) | from_entries) as $now
        | $ARGS.positional[] | split("=") as [$id, $before]
        | ($now[$id] // {state: "gone"}) as $worker
        | select($worker.state != $before)
        | "\($worker.name // $id) (\($id)): \($before) -> \($worker.state)"
          + (if $worker.waitingFor then ", waiting for \($worker.waitingFor)" else "" end)
    ' --args "$@"
}

failures=0
while true; do
    if changed=$(changes "$@"); then
        failures=0
        if [ -n "$changed" ]; then echo "$changed"; exit 0; fi
    else
        failures=$((failures + 1))
        [ "$failures" -lt 5 ] || { echo "can't read worker states" >&2; exit 1; }
    fi
    sleep "$seconds"
done
