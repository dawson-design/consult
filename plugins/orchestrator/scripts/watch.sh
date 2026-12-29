#!/bin/bash
# Waits until the state or the waitingFor of a background Claude Code worker
# changes, then prints every change and exits. The orchestrator runs it in the
# background, so the exit starts its next turn. Idle notices don't cover a worker
# that waits on a prompt.
#
#   watch.sh WORKER_ID=STATE[:WAITING_FOR]...
#   such as watch.sh 4ddce905=working '7be1a2c4=blocked:permission prompt'
#
# Both values come from claude agents. The states are working, blocked, done,
# failed, and stopped. WAITING_FOR is the exact waitingFor text; leave it out for a
# worker that has none. A worker that is no longer listed prints as "gone".
set -euo pipefail

# A short wait, because a worker can go from one prompt through working to the
# next prompt. If that happens between two polls and both prompts have the same
# waitingFor, they look the same, and the script doesn't report the second one.
seconds=${WATCH_SECONDS:-2}

[ $# -gt 0 ] || { echo "usage: watch.sh WORKER_ID=STATE[:WAITING_FOR]..." >&2; exit 2; }
for pair in "$@"; do
    [[ "$pair" =~ ^[A-Za-z0-9-]+=[a-z]+(:.+)?$ ]] || { echo "invalid argument: $pair" >&2; exit 2; }
done

# Prints one line for each worker whose state or waitingFor differs from the
# given one.
changes() {
    claude agents --json --all | jq -r '
        (map(select(.id) | {key: .id, value: .}) | from_entries) as $now
        | $ARGS.positional[]
        | capture("^(?<id>[^=]+)=(?<state>[a-z]+)(:(?<waitingFor>.+))?$"; "p") as $before
        | $before.id as $id
        | ($now[$id] // {state: "gone"}) as $worker
        | select($worker.state != $before.state
            or ($worker.waitingFor // "") != ($before.waitingFor // ""))
        | "\($worker.name // $id) (\($id)): \($before.state) -> \($worker.state)"
          + (if ($worker.waitingFor // "") != "" then ", waiting for \($worker.waitingFor)"
             elif $worker.state == $before.state then ", no longer waiting for \($before.waitingFor)"
             else "" end)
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
