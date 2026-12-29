#!/bin/bash
# publish.sh DRAFT_FOLDER: opens an issue on the Consult repository with the title
# and body that the user approved, and prints its URL. It is the only script that
# sends anything, and an issue is the only thing that it sends.
#
# It creates the file "publishing" in the draft's folder just before it calls
# gh issue create, and never removes it. So only one run can post a draft, even
# when gh's answer or the URL is lost.
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

[ $# -eq 1 ] || fail "Usage: publish.sh DRAFT_FOLDER"
draft=$1
claim=$draft/publishing

# Exits when another run posted this draft, or may have. It reads the claim first,
# because a run that is still posting writes "published" after the claim.
stop_if_claimed() {
    local claimed=no
    [ ! -e "$claim" ] || claimed=yes
    [ ! -s "$draft/published" ] || fail "This draft is already published: $(cat "$draft/published")" 1
    [ "$claimed" = no ] ||
        fail "An earlier run may have posted this issue. Look for it on GitHub before you remove $claim." 1
}

take_snapshot "$draft"
need gh

stop_if_claimed
[ -s "$draft/approved" ] || fail "The user hasn't approved this draft." 1
[ "$(cat "$draft/approved")" = "$(fingerprint)" ] ||
    fail "The draft changed after the user approved it. It needs a new check and a new yes." 1
check_snapshot

account_file=$consult_home/github-account
account=$(tr -d '[:space:]' 2>/dev/null < "$account_file")
[ -n "$account" ] || fail "No GitHub account is set for publishing. Set it with: echo YOUR-LOGIN > $account_file"
active=$(gh api --hostname github.com user --jq .login) || fail "gh can't tell which account is active. Run: gh auth status"
[ "$(echo "$active" | tr '[:upper:]' '[:lower:]')" = "$(echo "$account" | tr '[:upper:]' '[:lower:]')" ] ||
    fail "gh would publish as $active, and $account_file names $account. Run: gh auth switch --user $account"

title=$(sed -n '1s/^# //p' "$snapshot/draft.md")
sed 1d "$snapshot/draft.md" | sed '/./,$!d' > "$snapshot/body"

# With noclobber, the shell creates the file only if it doesn't exist yet.
if ! (set -o noclobber; echo "$title" > "$claim") 2>/dev/null; then
    stop_if_claimed
    fail "Can't write $claim, so nothing was sent."
fi
url=$(gh issue create --repo "github.com/$destination" --title "$title" --body-file "$snapshot/body") ||
    fail "gh failed, and may have posted the issue. Look for it on GitHub before you remove $claim."
echo "$url" > "$draft/published" || fail "Published as $url, but can't write $draft/published. Put that URL in it."
echo "$url"
