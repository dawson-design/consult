#!/bin/bash
# SessionStart hook: prints an outline of the project's feature tree, or nothing
# when the project has none. The output goes into an agent's context, so it has
# only each feature's title, ID, status, and path, on one short line.
#
# It looks for manifestdocs.yaml in this order: this folder and the ones above
# it, the repository's pointer file (.manifestdocs/config.yaml), the rest of the
# repository, and a pointer file above the repository.
#
# It always exits 0, so a problem here never stops a session.
set -uo pipefail
export LC_ALL=C

scripts=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# Claude Code cuts a hook's output at 10,000 characters.
output_limit=9000
max_trees=5

# Drops paths in folders that can contain other projects or copies of this one.
keep_own_files() { grep -vE '(^|/)(\.git|node_modules|\.claude/worktrees)/'; }

# git_files DIR PATTERN: tracked and new files under DIR, one relative path a
# line. A line break in a name becomes "?".
git_files() {
    git -C "$1" ls-files -z --cached --others --exclude-standard -- ":(glob)**/$2" 2>/dev/null |
        tr '\n\0' '?\n' | keep_own_files
}

# find_files DIR PATTERN [FIND_OPTION...]: the same, without git.
find_files() {
    local dir=$1 pattern=$2
    shift 2
    (cd "$dir" && find . "$@" \( -name .git -o -name node_modules -o -path '*/.claude/worktrees' \) -prune \
        -o -type f -name "$pattern" -print 2>/dev/null) | sed 's|^\./||'
}

# Trees below DIR, one folder a line.
trees_below() {
    if [ "$in_git" = yes ]; then
        git_files "$1" manifestdocs.yaml
    elif [ "$1" != / ] && [ "$1" != "${HOME%/}" ]; then
        find_files "$1" manifestdocs.yaml -maxdepth 4
    fi | sort -u | sed -e 's|^|/|' -e 's|/manifestdocs\.yaml$||' | while IFS= read -r folder; do
        echo "$1$folder"
    done
}

# Prints the nearest folder from $1 up to $2 that contains the file $3.
nearest_with() {
    local dir=$1
    while :; do
        if [ -f "${dir%/}/$3" ]; then echo "$dir"; return 0; fi
        if [ "$dir" = "$2" ] || [ "$dir" = / ]; then return 1; fi
        dir=$(dirname "$dir")
    done
}

# Prints the tree that the pointer file in folder $1 names.
pointed_tree() {
    local tree
    tree=$(sed -n -e 's/[[:space:]]*$//' -e 's/^tree:[[:space:]]*//p' "$1/.manifestdocs/config.yaml" |
        head -n 1 | sed -e 's/[[:space:]]#.*$//' -e "s/^[\"']\(.*\)[\"']\$/\1/")
    [ -n "$tree" ] || return 1
    tree=$(CDPATH='' cd -- "$1" && CDPATH='' cd -- "$tree" 2>/dev/null && pwd -P) || return 1
    [ -f "$tree/manifestdocs.yaml" ] && echo "$tree"
}

find_trees() {
    local here=$1 top=$2 found
    nearest_with "$here" "$top" manifestdocs.yaml && return
    if found=$(nearest_with "$here" "$top" .manifestdocs/config.yaml); then
        pointed_tree "$found" && return
    fi
    found=$(trees_below "$top")
    if [ -n "$found" ]; then echo "$found"; return; fi
    # A pointer above this repository can be in a folder that contains several
    # repositories. One in another checkout, such as the checkout that a worktree
    # is in, isn't for this one.
    found=$(nearest_with "$(dirname "$top")" / .manifestdocs/config.yaml) || return
    if [ ! -e "$found/.git" ]; then pointed_tree "$found"; fi
}

# print_outline TREE TOP LIMIT: LIMIT is the most bytes for the feature lines.
print_outline() {
    local files
    files=$(git_files "$1" '*.md'; git_files "$1" manifestdocs.yaml)
    # Git leaves out an ignored tree, which some people keep on purpose.
    [ -n "$files" ] || files=$(find_files "$1" '*.md'; find_files "$1" manifestdocs.yaml)
    echo "$files" | awk -f "$scripts/candidates.awk" | sort -u -t "$(printf '\t')" -k 1,1 |
        TREE=$1 TOP=$2 LIMIT=$3 awk -f "$scripts/outline.awk"
}

main() {
    local here top trees count
    here=$(pwd -P)
    in_git=yes
    top=$(git rev-parse --show-toplevel 2>/dev/null) || { top=$here; in_git=no; }
    # Without git there is no repository root to stop at.
    trees=$(if [ "$in_git" = no ]; then nearest_with "$here" / manifestdocs.yaml; fi)
    [ -n "$trees" ] || trees=$(find_trees "$here" "$top")
    [ -n "$trees" ] || return 0

    echo "This project's feature tree is the source of truth for how the software works, its decisions, and its artwork. Load the manifest:context skill before you plan or change code for a feature, and use manifest:feature, manifest:decision, and manifest:assets to change the tree."
    count=$(echo "$trees" | wc -l | tr -d ' ')
    if [ "$count" -gt "$max_trees" ]; then
        echo "There are $count trees here. These are the first $max_trees. Each has a manifestdocs.yaml."
        count=$max_trees
    fi
    echo "$trees" | head -n "$max_trees" | while IFS= read -r tree; do
        echo
        print_outline "$tree" "$top" $((output_limit / count - 500))
    done
}

main 2>/dev/null
exit 0
