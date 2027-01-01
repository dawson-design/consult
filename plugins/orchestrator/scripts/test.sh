#!/bin/bash
# Checks pane.sh, board.sh, and watch.sh with stub commands, then runs each
# workers/*.test.sh. Run by hand: test.sh
set -uo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
stubs=$(mktemp -d)
trap 'rm -rf "$stubs"' EXIT
failures=0

# stub NAME JSON: a command that records its arguments and prints JSON.
stub() {
    printf '#!/bin/bash\necho "%s $*" >> "%s/calls"\ncat <<"OUT"\n%s\nOUT\n' "$1" "$stubs" "$2" > "$stubs/$1"
    chmod +x "$stubs/$1"
}

# claude_answers JSON...: a claude command that prints the next JSON at each call, and
# repeats the last one. Up to nine.
claude_answers() {
    local number=0 json
    rm -f "$stubs"/answer.*
    for json in "$@"; do number=$((number + 1)); echo "$json" > "$stubs/answer.$number"; done
    cat > "$stubs/claude" <<OUT
#!/bin/bash
answers=("$stubs"/answer.*)
cat "\${answers[0]}"
[ "\${#answers[@]}" -eq 1 ] || rm "\${answers[0]}"
OUT
    chmod +x "$stubs/claude"
}

pane() { env -u REX_BLOCK -u HERDR_PANE_ID -u TERN_PANE -u TMUX -u TMUX_PANE \
    PATH="$stubs:$PATH" "${vars[@]}" "$here/pane.sh" "$@" 2>&1; }

check() {
    if [ "$2" = "$3" ]; then echo "ok   $1"; return; fi
    echo "FAIL $1"; echo "     expected: $3"; echo "     actual:   $2"
    failures=$((failures + 1))
}

called() { grep -qF -- "$1" "$stubs/calls" && echo yes || echo no; }

stub rex '{"block_ids":["block:1"]}'
stub herdr '{"result":{"root_pane":{"pane_id":"w1:p2"},"pane":{"tab_id":"w1:t2"}}}'
stub tern '{"block":9,"sessions":[{"id":4,"tabs":[{"blocks":[{"id":7}]}]}]}'
stub tmux '%5'

vars=(A=1)
check "no multiplexer: which" "$(pane which)" none
check "no multiplexer: open prints the attach command" "$(pane open api /tmp ab12)" "claude attach ab12"
pane open api /tmp ab12 >/dev/null; check "no multiplexer: open exits 3" $? 3
pane close x >/dev/null; check "no multiplexer: close exits 3" $? 3

vars=(REX_BLOCK=block:0)
check "rex: which" "$(pane which)" rex
check "rex: open" "$(pane open "my api" /tmp ab12)" block:1
check "rex: opens unfocused in the caller's session" \
    "$(called 'rex window new my api -s block:0 -c /tmp --focus=false --json -- claude attach ab12')" yes

pane focus block:1 >/dev/null; pane close block:1 >/dev/null
check "rex: focuses and closes" "$(called 'rex focus -s block:0 block:1')$(called 'rex block close block:1')" yesyes

vars=(HERDR_PANE_ID=w1:p1 HERDR_WORKSPACE_ID=w1 REX_BLOCK=block:0)
check "herdr inside rex: which" "$(pane which)" herdr
check "herdr: open" "$(pane open api /tmp ab12)" w1:p2
check "herdr: opens unfocused" "$(called 'tab create --workspace w1 --label api --cwd /tmp --no-focus')" yes
pane focus w1:p2 >/dev/null
check "herdr: focuses the pane's tab" "$(called 'herdr tab focus w1:t2')" yes

pane close w1:p2 >/dev/null; check "herdr: closes" "$(called 'herdr pane close w1:p2')" yes

vars=(TERN_PANE=7)
check "tern: open" "$(pane open api /tmp ab12)" 9
check "tern: opens in the caller's session" "$(called 'tern new tab 4 --cwd /tmp --json -- claude attach ab12')" yes

pane focus 9 >/dev/null; pane close 9 >/dev/null
check "tern: focuses and closes" "$(called 'tern focus 9')$(called 'tern close 9')" yesyes

vars=("TMUX=/tmp/s,1,0" TMUX_PANE=%1 REX_BLOCK=block:0)
check "tmux inside rex: which" "$(pane which)" tmux
check "tmux: open" "$(pane open api /tmp ab12)" %5

pane focus %5 >/dev/null; pane close %5 >/dev/null
check "tmux: focuses and closes" "$(called 'tmux select-window -t %5')$(called 'tmux kill-pane -t %5')" yesyes

vars=(REX_BLOCK=block:0)
pane open api /tmp 'ab; rm -rf x' >/dev/null; check "rejects an unsafe worker id" $? 2
pane open api /tmp >/dev/null; check "rejects missing arguments" $? 2

mkdir -p "$stubs/a/b" "$stubs/a-b" "$stubs/state"
board() { (cd "$1" && XDG_STATE_HOME="$stubs/state" GIT_CEILING_DIRECTORIES="$stubs" "$here/board.sh" "${@:2}"); }
lead='{"agent_type":"orchestrator:orchestrator"}'
check "board: similar paths get their own files" \
    "$([ "$(board "$stubs/a/b" path)" != "$(board "$stubs/a-b" path)" ] && echo yes)" yes
check "board: silent for other agents" "$(echo '{"agent_type":"x"}' | board "$stubs/a/b" hook)" ""
check "board: says when it is empty" "$(echo "$lead" | board "$stubs/a/b" hook | grep -c 'board is empty')" 1
echo "# Goal: ratings" > "$(board "$stubs/a/b" path)"
check "board: prints its content" "$(echo "$lead" | board "$stubs/a/b" hook | tail -1)" "# Goal: ratings"
printf '%09600d' 0 > "$(board "$stubs/a/b" path)"
check "board: asks to read a long file" "$(echo "$lead" | board "$stubs/a/b" hook | grep -c 'Read the whole file')" 1

stub claude '[{"id":"ab","name":"api","state":"blocked","waitingFor":"permission prompt"}]'
check "watch: reports a change" "$(PATH="$stubs:$PATH" "$here/watch.sh" ab=working)" \
    "api (ab): working -> blocked, waiting for permission prompt"
check "watch: reports a missing worker" "$(PATH="$stubs:$PATH" "$here/watch.sh" cd=working)" "cd (cd): working -> gone"

watch() { PATH="$stubs:$PATH" WATCH_SECONDS=0.1 "$here/watch.sh" "$@" 2>&1; }
question='[{"id":"ab","name":"api","state":"blocked"}]'
prompt='[{"id":"ab","name":"api","state":"blocked","waitingFor":"permission prompt"}]'
other='[{"id":"ab","name":"api","state":"blocked","waitingFor":"a=b: c"}]'
finished='[{"id":"ab","name":"api","state":"done"}]'

claude_answers "$question" "$prompt" "$finished"
check "watch: reports a new prompt while the worker stays blocked" "$(watch ab=blocked)" \
    "api (ab): blocked -> blocked, waiting for permission prompt"
claude_answers "$prompt" "$prompt" "$question" "$finished"
check "watch: reports a cleared prompt while the worker stays blocked" "$(watch 'ab=blocked:permission prompt')" \
    "api (ab): blocked -> blocked, no longer waiting for permission prompt"
claude_answers "$prompt" "$prompt" "$prompt" "$finished"
check "watch: an unchanged prompt doesn't end the wait" "$(watch 'ab=blocked:permission prompt')" \
    "api (ab): blocked -> done"
claude_answers "$other" "$other" "$prompt" "$finished"
check "watch: reports a different prompt, and accepts = and : in the text" "$(watch 'ab=blocked:a=b: c')" \
    "api (ab): blocked -> blocked, waiting for permission prompt"
check "watch: rejects an empty WAITING_FOR" "$(watch ab=blocked:; echo $?)" $'invalid argument: ab=blocked:\n2'
check "watch: rejects a missing state" "$(watch 'ab=:permission prompt'; echo $?)" $'invalid argument: ab=:permission prompt\n2'

for suite in "$here"/workers/*.test.sh; do
    echo "--- $(basename "$suite")"
    "$suite" || failures=$((failures + 1))
done

if [ "$failures" -gt 0 ]; then echo "$failures failed"; exit 1; fi
echo "all passed"
