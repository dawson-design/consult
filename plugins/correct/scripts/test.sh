#!/bin/bash
# Checks the scripts with a temporary home folder, local repositories in place of
# GitHub, and a fake gh. Run by hand: test.sh
#
# The private names are invented words. This file is in the Consult repository, so
# find-private.pl passes the identifiers in it as public.
set -uo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
work=$(cd "$(mktemp -d)" && pwd -P)
trap 'rm -rf "$work"' EXIT
export HOME=$work/home GH_LOG=$work/gh PATH=$work/bin:$PATH
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset CLAUDE_CONFIG_DIR
mkdir -p "$HOME" "$work/bin" "$GH_LOG"
consult=$HOME/.consult source=$work/quibble-ledger
failures=0

check() {
    if [ "$2" = "$3" ]; then echo "ok   $1"; return; fi
    echo "FAIL $1"; echo "     expected: $3"; echo "     actual:   $2"
    failures=$((failures + 1))
}
has() { case "$1" in *"$2"*) echo yes ;; *) echo no ;; esac; }
commit() { git -C "$1" add -A && git -C "$1" commit -qm "$2"; }

# The fake gh logs in as the account in $GH_LOG/login, and keeps what it receives.
cat > "$work/bin/gh" <<'GH'
#!/bin/bash
printf '%s\n' "$*" >> "$GH_LOG/calls"
case "$1 $2" in
    "api --hostname") cat "$GH_LOG/login" ;;
    "issue create")
        while [ $# -gt 0 ]; do
            case "$1" in --title) printf %s "$2" > "$GH_LOG/title" ;; --body-file) cat "$2" > "$GH_LOG/body" ;; esac
            shift
        done
        echo "https://github.com/dawson-design/consult/issues/7" ;;
    *) exit 1 ;;
esac
GH
chmod +x "$work/bin/gh"
echo Sender > "$GH_LOG/login"
created() { grep -c '^issue create' "$GH_LOG/calls" 2>/dev/null; }

# A small Consult repository. git uses it for the GitHub address.
git init -q -b main "$work/upstream"
mkdir "$work/upstream/docs"
echo 'TypeScript code calls getUser. CLAUDE.md has instructions.' > "$work/upstream/docs/spec.md"
commit "$work/upstream" x
git config --global "url.$work/upstream.insteadOf" https://github.com/dawson-design/consult.git

# The repository where the mistake happened.
mkdir -p "$source/src/plonkery"
git init -q -b main "$source"
git -C "$source" remote add origin git@git.snarfle.example:zorblet-labs/quibble-ledger.git
git -C "$source" remote add other https://token@code.example.com:8443/Frobnitz/tools/wumpusApp.git
git -C "$source" remote set-url --push other ssh://git@push.example.net/grizzop/wumpusApp.git
echo 'flumboxTotal(GrimbleStore, wuzzle_rate, SNORKEL_LIMIT, getUser)' > "$source/src/plonkery/vexil-map.ts"
echo '# x' > "$source/CLAUDE.md"
commit "$source" x
echo 'drizzleFlange()' > "$source/untracked.ts"
echo '{ "name": "@blorptek/gadget-core", "version": "2.1.358" }' > "$source/package.json"
echo 'package com.blorptek.widgets; // calls sprocket-router-svc' > "$source/Widgets.java"

draft() { (cd "$source" && "$here/new-draft.sh" "$1"); }
sections='Task|What went wrong|Example|Expected|Proposed change|Cause|Versions'

# fill FOLDER [PLACE TEXT]: writes a clean draft, with TEXT added in PLACE, which
# is "title" or a section.
fill() {
    local title='Correction: The agent caught an error and returned a default'
    [ "${2:-}" = title ] && title="$title $3"
    printf '# %s\n' "$title" > "$1/draft.md"
    echo "$sections" | tr '|' '\n' | while IFS= read -r section; do
        printf '\n## %s\n\nThe text of this section, about `getUser` in TypeScript.\n' "$section"
        if [ "${2:-}" = "$section" ]; then printf '%s\n' "$3"; fi
    done >> "$1/draft.md"
}
run() { "$here/$1" "${@:2}" 2>&1; }
status() { run "$@" > /dev/null; echo $?; }
print_of() { run check-draft.sh "$1" | sed -n 's/^Fingerprint: //p'; }
approve() { run approve.sh "$1" "$(print_of "$1")" > /dev/null; }

d=$(draft first)
check "no checkout: fails closed" "$(fill "$d"; status check-draft.sh "$d")" 2
check "checkout.sh: clones, and prints the folder" "$(run checkout.sh)" "$consult/consult"
echo more >> "$work/upstream/docs/spec.md"; commit "$work/upstream" y
check "checkout.sh: updates" "$(run checkout.sh > /dev/null; tail -n 1 "$consult/consult/docs/spec.md")" more
check "new-draft.sh: a second draft with the same topic is refused" "$(cd "$source" && status new-draft.sh first)" 2
check "clean draft: passes" "$(status check-draft.sh "$d")" 0
e=$(draft empty)
check "new draft: every section is empty, so it blocks" "$(run check-draft.sh "$e" | grep -c 'is empty$')" 7

# Each line is what the check must report, then the text to plant.
planted='name from a Git remote: Zorblet Labs|Zorblet Labs
name from a Git remote: QUIBBLE_LEDGER|QUIBBLE_LEDGER
name from a Git remote: quibbleLedger|quibbleLedger
name from a Git remote: git.snarfle.example|git.snarfle.example
name from a Git remote: frobnitz|frobnitz
name from a Git remote: wumpus-app|wumpus-app
name from a Git remote: Grizzop|the Grizzop team
word of a name from a Git remote: Zorblet|a Zorblet project
word of a name from a Git remote: snarfle|snarfle
file or folder name: vexil-map.ts|`vexil-map.ts`
file or folder name: vexil-map|the vexil-map file
file or folder name: plonkery|lib/plonkery/other
path: src/plonkery/vexil-map.ts|src/plonkery/vexil-map.ts:12
identifier: flumboxTotal|`flumboxTotal`
identifier: GrimbleStore|GrimbleStore
identifier: wuzzle_rate|wuzzle_rate
identifier: SNORKEL_LIMIT|SNORKEL_LIMIT
identifier: drizzleFlange|drizzleFlange
name with hyphens: sprocket-router-svc|sprocket-router-svc
package scope: @blorptek|`@blorptek/gadget-core`
name with hyphens: gadget-core|gadget-core
name with dots: com.blorptek.widgets|com.blorptek.widgets
identifier: revertedGizmo|revertedGizmo
name with hyphens: reverted-gizmo|reverted-gizmo
IP address: 10.0.4.12|10.0.4.12
URL: https://wiki.example.org/page|https://wiki.example.org/page
URL: github.com/dawson-design/other|github.com/dawson-design/other
URL: tracker.gronk.internal/browse|tracker.gronk.internal/browse
email address: someone@example.org|someone@example.org
ticket number: GRONK-123|GRONK-123
path in a home folder: /Users/someone|/Users/someone/x
path in a home folder: /home/someone|/home/someone/x
term in private-terms: Project Blivet|Project Blivet'
reverted='Code that is only in evidence.md: revertedGizmo() in reverted-gizmo'
echo 'project-blivet' > "$consult/private-terms"
places=$(printf 'title\n%s' "$(echo "$sections" | tr '|' '\n')")
# find_all_in PLACE N: plants everything in one place of its own draft.
find_all_in() {
    local folder output report text
    folder=$(draft "place-$2")
    echo "$reverted" > "$folder/evidence.md"
    fill "$folder" "$1" "$(echo "$planted" | cut -d '|' -f 2 | tr '\n' ' ')"
    output=$(run check-draft.sh "$folder" | sed 's/^draft.md:[0-9]* //')
    while IFS='|' read -r report text; do
        check "$1: finds $text" "$(echo "$output" | grep -xF "($1): $report")" "($1): $report"
    done <<< "$planted"
}
blocks_alone() {
    local folder report text
    folder=$(draft alone)
    echo "$reverted" > "$folder/evidence.md"
    while IFS='|' read -r report text; do
        fill "$folder" Example "$text"
        check "blocks on only: $text" "$(status check-draft.sh "$folder")" 1
    done <<< "$planted"
}
# These run at once, each with its own draft and output file.
n=0
while IFS= read -r place; do
    n=$((n + 1)); find_all_in "$place" $n > "$work/out.$n" &
done <<< "$places"
blocks_alone > "$work/out.alone" &
wait
cat "$work"/out.*
failures=$((failures + $(cat "$work"/out.* | grep -c '^FAIL')))

fill "$d" Example "Zorblet
Labs"
check "a name on two lines blocks" "$(status check-draft.sh "$d")" 1

while IFS= read -r section; do
    fill "$d"
    awk -v name="## $section" '/^## / { skip = ($0 == name) } !skip' "$d/draft.md" > "$work/cut" && cp "$work/cut" "$d/draft.md"
    check "without \"$section\": blocks" "$(run check-draft.sh "$d" | head -n 1)" "draft.md: section \"$section\" is missing"
done <<< "$(echo "$sections" | tr '|' '\n')"

fill "$d" Cause 'Consult, in dawson-design/consult on github.com: https://github.com/dawson-design/consult/issues/3.'
check "the destination's own names pass" "$(run check-draft.sh "$d" | head -n 1)" "Passed, against $source"
fill "$d" Cause 'UTF-8 and SHA-256, and CLAUDE.md'
check "UTF-8, SHA-256, and a file name that Consult has pass" "$(status check-draft.sh "$d")" 0

fill "$d" Versions 'Claude Code 2.1.358, with a read-only checkout'
check "a version number and an ordinary hyphenated word pass" "$(status check-draft.sh "$d")" 0

fill "$d" Example 'Project Blivet'; echo 'project blivet' > "$d/allowed-terms"
other=$(draft second); fill "$other" Example 'Project Blivet'
check "an allowed term: passes in its draft, and blocks in another" \
    "$(status check-draft.sh "$d")$(status check-draft.sh "$other")" 01
rm "$d/allowed-terms"

fill "$d"
mv "$source" "$work/moved"; check "missing source repository: fails closed" "$(status check-draft.sh "$d")" 2; mv "$work/moved" "$source"
mv "$d/source" "$work/moved"; check "missing source file: fails closed" "$(status check-draft.sh "$d")" 2; mv "$work/moved" "$d/source"
echo flumboxTotal > "$consult/consult/new.md"
check "a changed checkout: fails closed" "$(status check-draft.sh "$d")" 2; rm "$consult/consult/new.md"
mkdir "$work/few"; for tool in bash dirname git mktemp rm cp cat grep; do ln -s "$(command -v "$tool")" "$work/few/$tool"; done
check "missing tool: fails closed" "$(PATH=$work/few; run check-draft.sh "$d")" "perl isn't installed, so this can't run."

echo "the real example, flumboxTotal" > "$d/evidence.md"
check "publish without approval: blocks" "$(run publish.sh "$d")" "The user hasn't approved this draft."
old=$(print_of "$d"); echo 'One more line.' >> "$d/draft.md"
check "approve with the fingerprint of an older text: blocks" "$(status approve.sh "$d" "$old")" 1
approve "$d"
check "no configured account: blocks, and says how to set it" "$(has "$(run publish.sh "$d")" "echo YOUR-LOGIN > $consult/github-account")" yes
echo someone-else > "$consult/github-account"
check "another account: blocks" "$(has "$(run publish.sh "$d")" 'gh would publish as Sender')" yes
echo sender > "$consult/github-account"
cp "$d/draft.md" "$work/approved.md"; echo 'An edit.' >> "$d/draft.md"
check "an edit after approval: blocks" "$(has "$(run publish.sh "$d")" 'changed after the user approved')" yes
cp "$work/approved.md" "$d/draft.md"
echo 'default' >> "$consult/private-terms"
check "a term added after approval: blocks" "$(status publish.sh "$d")" 1
echo 'project-blivet' > "$consult/private-terms"
check "nothing was published so far" "$(created)" 0

check "publish: prints the issue's URL" "$(run publish.sh "$d")" https://github.com/dawson-design/consult/issues/7
check "publish: sends the exact title" "$(cat "$GH_LOG/title")" "$(head -n 1 "$work/approved.md" | cut -c 3-)"
check "publish: sends the exact body" "$(cat "$GH_LOG/body")" "$(tail -n +3 "$work/approved.md")"
check "publish: to the Consult repository" "$(grep -c '^issue create --repo github.com/dawson-design/consult ' "$GH_LOG/calls")" 1
check "publish again: blocks" "$(status publish.sh "$d")$(created)" 11
check "evidence.md never reaches gh" "$(cat "$GH_LOG"/* | grep -c 'real example')" 0

# Sessions of this repository, of its worktree, and of folders with similar names.
git -C "$source" worktree add -q "$work/quibble-ledger/.trees/w" 2>/dev/null
session() {
    local folder=$HOME/.claude/projects/$(printf %s "$1" | sed 's/[^A-Za-z0-9]/-/g')
    mkdir -p "$folder"; echo "{\"cwd\":\"$1\"}" > "$folder/$2.jsonl"; echo "$folder/$2.jsonl"
}
expected=$(session "$source" a; session "$source/.trees/w" b)
session "$source-admin" c > /dev/null; session "$work/quibble/ledger" d > /dev/null
check "sessions.sh: only this repository's" "$(cd "$source" && run sessions.sh)" "$expected"

if [ "$failures" -gt 0 ]; then echo "$failures failed"; exit 1; fi
echo "all passed"
