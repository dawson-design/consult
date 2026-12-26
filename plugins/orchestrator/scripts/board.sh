#!/bin/bash
# The board is one Markdown file per repository. It stores the orchestrator's
# goal, decisions, and workers outside the repository, so a new session and a
# compacted one can read them.
#
#   board.sh path    prints the file's path, the same from every worktree
#   board.sh hook    SessionStart hook: prints the board to an orchestrator
set -euo pipefail

# Claude Code cuts a hook's output at 10,000 characters.
hook_limit=9500

board_path() {
    local common root
    common=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null) || common=""
    root=${common:-$PWD}
    root=${root%/.git}
    # The checksum separates repositories that have the same folder name.
    echo "${XDG_STATE_HOME:-$HOME/.local/state}/orchestrator/$(basename "$root")-$(printf %s "$root" | shasum | cut -c1-8).md"
}

print_board() {
    local agent path
    agent=$(jq -r '.agent_type // ""')
    [ "$agent" = "orchestrator:orchestrator" ] || return 0
    path=$(board_path)
    mkdir -p "$(dirname "$path")"
    echo "Board file: $path"
    if [ ! -s "$path" ]; then
        echo "The board is empty. No work is in progress."
    elif [ "$(wc -c < "$path")" -gt "$hook_limit" ]; then
        echo "The board is too long to print here. Read the whole file before you do anything else, then shorten it."
    else
        cat "$path"
    fi
}

case "${1:-}" in
    path) board_path ;;
    hook) print_board ;;
    *) echo "usage: board.sh path|hook" >&2; exit 2 ;;
esac
