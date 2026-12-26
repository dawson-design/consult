#!/bin/bash
# The board is one Markdown file per repository. It stores the orchestrator's
# goal, decisions, and workers outside the repository, so a new session and a
# compacted one can read them.
#
#   board.sh path    prints the file's path, the same from every worktree
#   board.sh hook    SessionStart hook: prints the board to an orchestrator
set -euo pipefail

board_path() {
    local common root
    common=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null) || common=""
    root=${common:-$PWD}
    root=${root%/.git}
    echo "${XDG_STATE_HOME:-$HOME/.local/state}/orchestrator/$(echo "${root#/}" | tr '/ ' '--').md"
}

print_board() {
    local agent path
    agent=$(jq -r '.agent_type // ""')
    [ "$agent" = "orchestrator:orchestrator" ] || return 0
    path=$(board_path)
    mkdir -p "$(dirname "$path")"
    echo "Board file: $path"
    if [ -s "$path" ]; then cat "$path"; else echo "The board is empty. No work is in progress."; fi
}

case "${1:-}" in
    path) board_path ;;
    hook) print_board ;;
    *) echo "usage: board.sh path|hook" >&2; exit 2 ;;
esac
