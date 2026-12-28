#!/bin/bash
# publish.sh DRAFT_FOLDER: opens an issue on the Consult repository with the title
# and body that the user approved, and prints its URL. It is the only script that
# sends anything, and an issue is the only thing that it sends.
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

[ $# -eq 1 ] || fail "Usage: publish.sh DRAFT_FOLDER"
draft=$1
take_snapshot "$draft"
need gh

[ ! -e "$draft/published" ] || fail "This draft is already published: $(cat "$draft/published")" 1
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

url=$(gh issue create --repo "github.com/$destination" --title "$title" --body-file "$snapshot/body") ||
    fail "gh failed. Look for the issue on GitHub before you try again."
echo "$url" > "$draft/published" || fail "Published as $url, but can't write $draft/published."
echo "$url"
