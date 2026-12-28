#!/bin/bash
# sessions.sh: prints the saved Claude Code sessions of this repository, one file
# a line. A scan reads only these.
#
# Claude Code names a session folder after the session's full path, with "-" for
# each character that isn't a letter or a digit. So /work/shop/admin and
# /work/shop-admin share a folder, and the "cwd" in each file tells them apart.
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

need git
projects=${CLAUDE_CONFIG_DIR:-$HOME/.claude}/projects
worktrees=$(git worktree list --porcelain 2>/dev/null) || fail "Run this in a git repository."
echo "$worktrees" | sed -n 's/^worktree //p' | while IFS= read -r path; do
    folder=$projects/$(printf %s "$path" | sed 's/[^A-Za-z0-9]/-/g')
    for file in "$folder"/*.jsonl; do
        [ -f "$file" ] || continue
        if grep -qF "\"cwd\":\"$path\"" "$file"; then echo "$file"; fi
    done
done
