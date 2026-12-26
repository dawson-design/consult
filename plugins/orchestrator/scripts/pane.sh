#!/bin/bash
# Shows background Claude Code workers in the terminal multiplexer that this
# shell runs in. Each file in drivers/ covers one multiplexer.
#
#   pane.sh which                      prints the multiplexer's name, or "none"
#   pane.sh open NAME CWD WORKER_ID    opens a background tab, prints its pane id
#   pane.sh focus PANE_ID              brings that tab to the front
#   pane.sh close PANE_ID              closes the tab; the worker keeps running
#
# Exits 3 when there is no supported multiplexer. open then prints the command
# that attaches to the worker by hand.
set -euo pipefail

scripts=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# Innermost first: tmux and Herdr run inside the other two.
drivers="tmux herdr tern rex"

usage() { sed -n '5,8s/^# *//p' "${BASH_SOURCE[0]}" >&2; exit 2; }

load_driver() {
    for driver in $drivers; do
        # shellcheck source=/dev/null
        source "$scripts/drivers/$driver.sh"
        if driver_active; then return 0; fi
    done
    driver=none
    return 1
}

require_driver() {
    load_driver || { echo "no supported multiplexer" >&2; exit 3; }
}

open_pane() {
    [[ "$3" =~ ^[A-Za-z0-9-]+$ ]] || { echo "invalid worker id: $3" >&2; exit 2; }
    load_driver || { echo "claude attach $3"; exit 3; }
    driver_open "$@"
}

case "${1:-}" in
    which) load_driver || true; echo "$driver" ;;
    open) [ $# -eq 4 ] || usage; shift; open_pane "$@" ;;
    focus) [ $# -eq 2 ] || usage; require_driver; driver_focus "$2" ;;
    close) [ $# -eq 2 ] || usage; require_driver; driver_close "$2" ;;
    *) usage ;;
esac
