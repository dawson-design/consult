# shellcheck shell=bash disable=SC2034,SC2154
# Paths and steps that the other scripts share. Source it; don't run it.
#
# check-draft.sh, approve.sh, and publish.sh each copy the draft once with
# take_snapshot, and then read only the copy. What a script checks is therefore
# what it approves or publishes.
#
# Exit codes: 1 when the draft must change, 2 when the check couldn't run.

consult_home=$HOME/.consult
corrections=$consult_home/corrections
checkout=$consult_home/consult
destination=dawson-design/consult
scripts=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# These would point git at another repository.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR

fail() { echo "$1" >&2; exit "${2:-2}"; }

need() {
    local tool
    for tool in "$@"; do
        command -v "$tool" > /dev/null || fail "$tool isn't installed, so this can't run."
    done
}

# Succeeds when folder $1 is the top folder of a git working tree.
is_repository() {
    [ -d "$1" ] && [ "$(git -C "$1" rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$1" && pwd -P)" ]
}

# The source is the repository where the mistake happened. Compared with Consult's
# own checkout, every private name would pass.
require_source() {
    is_repository "$1" || fail "The source repository, $1, isn't there. The check needs it."
    [ ! "$1" -ef "$checkout" ] ||
        fail "$1 is the Consult checkout. Run new-draft.sh in the repository where the mistake happened."
}

# The check passes a word that is in the checkout, so the checkout must be
# Consult's published files and nothing else.
require_checkout() {
    require_clean_checkout
    [ "$(git -C "$checkout" rev-parse HEAD)" = "$(git -C "$checkout" rev-parse refs/remotes/origin/main)" ] ||
        fail "$checkout isn't at the commit of origin/main. Run checkout.sh. If it has a local commit, delete the folder first."
}

require_clean_checkout() {
    local url changes
    is_repository "$checkout" || fail "There is no Consult checkout in $checkout. Run checkout.sh."
    url=$(git -C "$checkout" config --get remote.origin.url)
    echo "$url" | grep -qE "github\.com[:/]$destination(\.git)?$" ||
        fail "$checkout is a checkout of $url, not of $destination."
    [ -f "$checkout/docs/spec.md" ] || fail "$checkout has no docs/spec.md. Run checkout.sh."
    changes=$(git -C "$checkout" status --porcelain) || fail "git can't read $checkout."
    [ -z "$changes" ] || fail "$checkout has local changes. It is only for reading: remove them."
}

# take_snapshot DRAFT_FOLDER: copies the draft's files into $snapshot.
take_snapshot() {
    local file
    [ -f "$1/draft.md" ] || fail "There is no draft.md in $1."
    [ -s "$1/source" ] || fail "$1/source is missing, so there is no source repository to check against."
    snapshot=$(mktemp -d) || fail "Can't make a temporary folder."
    trap 'rm -rf "$snapshot"' EXIT
    for file in draft.md source allowed-terms evidence.md; do
        if [ -e "$1/$file" ]; then
            cp "$1/$file" "$snapshot/$file" || fail "Can't read $1/$file."
        else
            : > "$snapshot/$file"
        fi
    done
}

sha256() {
    if command -v sha256sum > /dev/null; then sha256sum; else shasum -a 256; fi | cut -d ' ' -f 1
}

# The fingerprint covers the text to publish, and what the check compared it with.
fingerprint() {
    local file
    command -v sha256sum > /dev/null || need shasum
    for file in draft.md source allowed-terms; do sha256 < "$snapshot/$file"; done | sha256
}

# Prints each private name in the snapshot, and exits unless there is none.
check_snapshot() {
    local source status
    need git perl
    source=$(cat "$snapshot/source")
    require_source "$source"
    require_checkout
    perl "$scripts/find-private.pl" "$snapshot" "$source" "$checkout" "$consult_home/private-terms"
    status=$?
    case $status in
        0) ;;
        1) fail "Blocked. Change each line above, or put a term that the user allows in allowed-terms in the draft's folder." 1 ;;
        *) fail "The check didn't finish, so the draft hasn't passed." ;;
    esac
}
