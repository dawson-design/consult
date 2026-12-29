#!/bin/bash
# Checks outline.sh on small trees in a temporary folder. Run by hand: test.sh
set -uo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
work=$(cd "$(mktemp -d)" && pwd -P)
trap 'rm -rf "$work"' EXIT
export GIT_CEILING_DIRECTORIES=$work HOME=$work/home
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
failures=0

check() {
    if [ "$2" = "$3" ]; then echo "ok   $1"; return; fi
    echo "FAIL $1"; echo "     expected: $3"; echo "     actual:   $2"
    failures=$((failures + 1))
}

# outline FOLDER: what the hook prints for a session that starts in FOLDER.
outline() { (cd "$1" && "$here/outline.sh" 2>&1); }
features() { outline "$1" | grep -E '^ *- '; }
has() { case "$1" in *"$2"*) echo yes ;; *) echo no ;; esac; }

# feature FILE ID TITLE [STATUS]: TITLE goes into the file as it is written.
feature() {
    mkdir -p "$(dirname "$1")"
    printf -- '---\nid: %s\ntitle: %s\nstatus: %s\nsummary: "S."\n---\n\n# T\n' "$2" "$3" "${4:-draft}" > "$1"
}

# tree FOLDER: a tree named shop, with search, search/filters, and search-box.
tree() {
    mkdir -p "$1"
    echo 'name: shop' > "$1/manifestdocs.yaml"
    feature "$1/shop.md" fd-000001 '"Shop"' approved
    feature "$1/search/search.md" fd-000002 '"Search"'
    feature "$1/search/filters/filters.md" fd-000003 '"Filters"'
    feature "$1/search-box/search-box.md" fd-000004 '"Search box"'
}

repo() { mkdir -p "$1"; git -C "$1" init -q; }

expected() {
    printf -- '- Shop (fd-000001, approved) %sshop.md\n  - Search (fd-000002, draft) %ssearch/search.md\n    - Filters (fd-000003, draft) %ssearch/filters/filters.md\n  - Search box (fd-000004, draft) %ssearch-box/search-box.md' "$1" "$1" "$1" "$1"
}

repo "$work/none"; echo '# x' > "$work/none/README.md"
check "no tree: prints nothing" "$(outline "$work/none")" ""
outline "$work/none" > /dev/null; check "no tree: exits 0" $? 0

repo "$work/root"; tree "$work/root"
check "root tree: parents come before their children" "$(features "$work/root")" "$(expected '')"
check "root tree: names the skills" "$(outline "$work/root" | grep -c 'manifest:context')" 1
check "root tree: untracked, then committed" \
    "$(git -C "$work/root" add . && git -C "$work/root" commit -qm x && features "$work/root")" "$(expected '')"

repo "$work/docs"; tree "$work/docs/docs"; mkdir -p "$work/docs/src/deep"
check "docs tree: paths start at the repository" "$(features "$work/docs")" "$(expected docs/)"
check "starts in a folder beside the tree" "$(features "$work/docs/src/deep")" "$(expected docs/)"
check "starts in a feature's folder" "$(features "$work/docs/docs/search")" "$(expected docs/)"

git -C "$work/docs" add . && git -C "$work/docs" commit -qm x
git -C "$work/docs" worktree add -q "$work/docs/.claude/worktrees/w" 2>/dev/null
mkdir -p "$work/docs/.claude/worktrees/copy" "$work/docs/node_modules/pkg"
cp -R "$work/docs/docs" "$work/docs/.claude/worktrees/copy/docs"
tree "$work/docs/node_modules/pkg"
check "ignores worktrees and node_modules" "$(features "$work/docs")" "$(expected docs/)"
check "starts in a worktree: uses its own copy" \
    "$(outline "$work/docs/.claude/worktrees/w" | grep -c "in $work/docs/.claude/worktrees/w/docs/. Paths start at $work/docs/.claude/worktrees/w/.")" 1

tree "$work/plain/docs"; mkdir -p "$work/plain/.claude/worktrees" "$work/plain/src"
cp -R "$work/plain/docs" "$work/plain/.claude/worktrees/docs"
check "no git: finds a docs tree" "$(features "$work/plain")" "$(expected docs/)"
check "no git: starts in a feature's folder" "$(features "$work/plain/docs/search" | wc -l | tr -d ' ')" 4

repo "$work/ignored"; tree "$work/ignored/docs"; echo docs > "$work/ignored/.gitignore"
check "ignored tree: found from inside it" "$(features "$work/ignored/docs" | wc -l | tr -d ' ')" 4

repo "$work/text"; tree "$work/text"
feature "$work/text/a/a.md" fd-00000a '"The \"big\" \\ screen: it # works"'
feature "$work/text/b/b.md" fd-00000b "'It''s plain'"
feature "$work/text/c/c.md" fd-00000c 'Bare title # a comment'
feature "$work/text/d/d.md" fd-00000d "\"$(printf 'é%.0s' $(seq 80))\""
feature "$work/text/my feature=1/my feature=1.md" fd-00000e '"Spaces"'
printf -- '---\r\nid: fd-00000f\r\ntitle: "Windows \033[31mred"\r\nstatus: draft\r\n---\r\n' > "$work/text/b/x.md"
mkdir "$work/text/f"; mv "$work/text/b/x.md" "$work/text/f/f.md"
text=$(features "$work/text")
check "title with escaped quotes" "$(has "$text" '- The "big" \ screen: it # works (fd-00000a, draft)')" yes
check "title in single quotes" "$(has "$text" "- It's plain (fd-00000b")" yes
check "title without quotes" "$(has "$text" '- Bare title (fd-00000c')" yes
check "long title: cut between characters" "$(has "$text" "- $(printf 'é%.0s' $(seq 49))... (fd-00000d")$(has "$text" "$(printf 'é%.0s' $(seq 51))")" yesno
check "path with a space and an equals sign" "$(has "$text" 'my feature=1/my feature=1.md')" yes
check "Windows line endings and control characters" "$(has "$text" '- Windows  [31mred (fd-00000f, draft)')$(printf %s "$text" | tr -d '\n -~' | LC_ALL=C tr -d '\200-\377' | wc -c | tr -d ' ')" yes0

repo "$work/skip"; tree "$work/skip"
feature "$work/skip/decisions/decisions.md" fd-00000a '"D"'
feature "$work/skip/search/briefs/art/art.md" fd-00000b '"B"'
feature "$work/skip/search/notes.md" fd-00000c '"N"'
mkdir -p "$work/skip/guide"; echo '# No frontmatter' > "$work/skip/guide/guide.md"
tree "$work/skip/other"
git -C "$work/skip" add .
check "leaves out decisions, briefs, other files, and a tree inside the tree" "$(features "$work/skip")" "$(expected '')"
feature "$work/skip/assets/assets.md" fd-00000d '"A"'
feature "$work/skip/search/assets/art/art.md" fd-00000e '"R"'
check "leaves out assets at any depth" "$(features "$work/skip")" "$(expected '')"
feature "$work/skip/choice/choice.md" dc-0000001 '"C"' accepted
check "leaves out a page with a decision ID" "$(features "$work/skip" | grep -c 'dc-')" 0
rm "$work/skip/search/search.md"
check "a deleted feature: its child moves up" "$(features "$work/skip" | sed -n 2p)" "  - Filters (fd-000003, draft) search/filters/filters.md"

repo "$work/no-root"; tree "$work/no-root"
feature "$work/no-root/shop.md" dc-0000001 '"Shop"' accepted
check "a root page with a decision ID: its children move up" "$(features "$work/no-root")" \
    "$(expected '' | sed -e 1d -e 's/^  //')"

repo "$work/two"; tree "$work/two/a"; tree "$work/two/b"
check "two trees: prints both" "$(features "$work/two")" "$(expected a/; echo; expected b/)"

repo "$work/pointed"; tree "$work/pointed/design"; tree "$work/pointed/tests/sample"
mkdir "$work/pointed/.manifestdocs"; echo 'tree: design' > "$work/pointed/.manifestdocs/config.yaml"
check "pointer in the repository picks one of its trees" "$(features "$work/pointed")" "$(expected design/)"
echo 'tree: "the docs" # shared' > "$work/pointed/.manifestdocs/config.yaml"; tree "$work/pointed/the docs"
check "pointer with quotes, a space, and a comment" "$(features "$work/pointed")" "$(expected 'the docs/')"
echo 'tree: gone' > "$work/pointed/.manifestdocs/config.yaml"
check "pointer to a missing tree: prints nothing" "$(outline "$work/pointed")" ""
tree "$work/outside"; echo 'tree: ../outside' > "$work/pointed/.manifestdocs/config.yaml"
check "pointer that leads outside the repository: prints nothing" "$(outline "$work/pointed")" ""

mkdir -p "$work/space/.manifestdocs"; echo 'tree: one/docs' > "$work/space/.manifestdocs/config.yaml"
repo "$work/space/one"; tree "$work/space/one/docs"; repo "$work/space/two"
check "pointer above the repository: prints nothing" "$(outline "$work/space/two")" ""
rm -r "$work/space/.manifestdocs"
check "no git: ignores the repositories inside" "$(outline "$work/space")" ""
tree "$work/space/notes"
check "no git: finds its own tree beside them" "$(features "$work/space")" "$(expected notes/)"

repo "$work/large"; tree "$work/large/docs"
for i in $(seq 10 34); do
    feature "$work/large/docs/area-$i/area-$i.md" "fd-0000$i" "\"Area $i\""
    for j in $(seq 10 29); do
        feature "$work/large/docs/area-$i/part-$j/part-$j.md" "fd-00$i$j" "\"Part $j of area $i\""
    done
done
SECONDS=0
large=$(outline "$work/large"); seconds=$SECONDS
check "large tree: takes about a second at most" "$([ "$seconds" -le 1 ] && echo yes)" yes
check "large tree: under Claude Code's limit" "$([ "$(printf %s "$large" | wc -c)" -lt 10000 ] && echo yes)" yes
check "large tree: shows the upper levels, and says that it is cut" \
    "$(has "$large" 'Area 34')$(has "$large" 'Part 10')$(has "$large" 'it shows 28 of 529 features')" yesnoyes
for i in $(seq 100 399); do feature "$work/large/docs/wide-$i/wide-$i.md" "fd-000$i" "\"Wide $i\""; done
large=$(outline "$work/large")
check "wide tree: cut within a level" \
    "$([ "$(printf %s "$large" | wc -c)" -lt 10000 ] && echo yes)$(has "$large" 'This outline is cut')" yesyes

if [ "$failures" -gt 0 ]; then echo "$failures failed"; exit 1; fi
echo "all passed"
