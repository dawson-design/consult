#!/bin/bash
# Checks job.sh with a stub driver, in a copy of the scripts and a temporary
# repository. test.sh runs it.
# shellcheck disable=SC2016 # The stub driver expands the variables in STUB_DO.
set -uo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
temp=$(cd "$(mktemp -d)" && pwd -P)
trap 'rm -rf "$temp"' EXIT
failures=0
unset CONSULT_PAID_CALLS CLAUDECODE
export GIT_CONFIG_GLOBAL="$temp/gitconfig" GIT_CONFIG_NOSYSTEM=1
git config --global user.name Test
git config --global user.email test@example.com
git config --global init.defaultBranch main

check() {
    if [ "$2" = "$3" ]; then echo "ok   $1"; return; fi
    echo "FAIL $1"; echo "     expected: $3"; echo "     actual:   $2"
    failures=$((failures + 1))
}

# The stub driver runs the shell code in STUB_DO.
mkdir -p "$temp/scripts/workers"
cp "$here/job.sh" "$temp/scripts/"
cat > "$temp/scripts/workers/stub.sh" <<'OUT'
worker_keys="STUB_KEY SHARED_KEY"
worker_writes_files=yes
worker_ready() { [ -z "${STUB_MISSING:-}" ] || { echo "STUB_KEY is not set"; return 1; }; }
worker_run() { echo '{}' > "$round_dir/report.json"; eval "$STUB_DO"; }
worker_fix() { echo '{"usage":{"tokens":7}}' > "$round_dir/report.json"; eval "$STUB_DO"; }
OUT
cat > "$temp/scripts/workers/other.sh" <<'OUT'
worker_keys="OTHER_KEY SHARED_KEY"
worker_ready() { true; }
OUT

job() { "$temp/scripts/job.sh" "$@" 2>&1; }

# new_worktree NAME: adds a linked worktree and enters it.
new_worktree() {
    git -C "$temp/repo" worktree add -q --no-track "$temp/$1" -b "$1" main
    cd "$temp/$1" || exit 1
    jobs="$(git rev-parse --path-format=absolute --git-dir)/consult/jobs"
}

# contract ID [JQ_FILTER]: writes a valid contract, changed by the filter, and prints its path.
contract() {
    jq -n --arg id "$1" '{version: 1, id: $id, capability: "code", worker: "free",
        goal: "Add a greeting", why: "Players see it first",
        deliverables: [{path: "src/hello.txt", type: "text/plain"}],
        checks: [{id: "says-hello", kind: "command", run: "grep hello src/hello.txt"}],
        limits: {minutes: 1}, access: {write: ["src/"]}} | '"${2:-.}" > "$temp/contract-$1.json"
    echo "$temp/contract-$1.json"
}

# run_and_wait ID STUB_DO [JQ_FILTER]
run_and_wait() {
    local file
    file=$(contract "$1" "${3:-.}")
    STUB_DO=$2 job run "$file" >/dev/null && job wait "$1" >/dev/null
}
fix_and_wait() { STUB_DO=$2 job fix "$1" "$temp/faults" >/dev/null && job wait "$1" >/dev/null; }
state() { jq -c "$2" "$jobs/$1/state.json"; }
commits() { git rev-list --count main..HEAD; }
hello='mkdir -p src; echo hello > src/hello.txt'

mkdir "$temp/repo" && cd "$temp/repo" || exit 1
git init -q
mkdir .consult art
printf 'dragon' > art/dragon.txt
echo 'build/' > .gitignore
cat > .consult/project.json <<'OUT'
{"version": 1, "workers": {
    "free": {"driver": "stub", "capabilities": ["code"], "paid": false, "model": "small"},
    "paid": {"driver": "stub", "capabilities": ["code"], "paid": true},
    "other": {"driver": "other", "capabilities": ["code"], "paid": false},
    "unknown": {"driver": "nothing", "capabilities": ["code"], "paid": false}}}
OUT
git add -A && git commit -qm start
echo "Say hello twice" > "$temp/faults"
echo '{"says-hello": "grep printed hello"}' > "$temp/checks"

# The states, from running to accepted
new_worktree one
check "run: returns while the worker runs" \
    "$(STUB_DO="sleep 1; $hello" job run "$(contract first)" | cut -d. -f1; state first .state)" \
    $'first: running, round 1\n"running"'
check "running: has only its own fields" "$(state first 'keys')" '["pid","round","started_at","state"]'
check "run: refuses a second job in the same worktree" "$(job run "$(contract second)")" "another job is running in this worktree"
check "accept: refuses a running job" "$(job accept first "$temp/checks" 'none: x')" "the job is running, not returned"
check "wait: prints the change" "$(job wait first; echo $?)" $'first: returned\n0'
check "returned: has hashes and usage" "$(state first '[.state, .round, .deliverables[0], .usage]')" \
    "[\"returned\",1,{\"path\":\"src/hello.txt\",\"sha256\":\"$(shasum -a 256 < src/hello.txt | cut -c1-64)\"},{\"rounds\":[]}]"
check "returned: commits with the job's id" "$(git log -1 --format=%s) $(commits)" "Job first, round 1 1"
check "job files don't show in git status" "$(git status --porcelain --ignored)" ""
check "brief: has the goal, the paths, and the check" \
    "$(grep -c -e '^# Add a greeting' -e '^- `src/`' -e 'says-hello: run' "$jobs/first/round-1/brief.md")" 3
check "accept: fails with no context" "$(job accept first "$temp/checks" 'none: ')" \
    "the context must be a commit, or none: <reason>"
job accept first "$temp/checks" >/dev/null; check "accept: needs its context argument" $? 2
check "accept: fails for a commit on another branch" \
    "$(other=$(git commit-tree -m x 'HEAD^{tree}'); job accept first "$temp/checks" "$other" | grep -c "isn't on this branch")" 1
echo '{}' > "$temp/empty"
check "accept: fails when a check has no result" "$(job accept first "$temp/empty" HEAD >/dev/null; echo $?; state first .state)" $'1\n"returned"'
check "accept: records the checks and the commit" "$(job accept first "$temp/checks" HEAD; state first .)" \
    $'first: accepted\n'"{\"state\":\"accepted\",\"checks\":[{\"id\":\"says-hello\",\"saw\":\"grep printed hello\"}],\"context\":\"$(git rev-parse HEAD)\"}"
check "accepted: nothing follows it" "$(job fix first "$temp/faults"; job drop first x)" $'the job is accepted\nthe job is accepted'
check "run: refuses an id that is in use" "$(job run "$(contract first)")" "this worktree already has a job first"

# Codex kills a command's process group when the command ends.
file=$(contract detached)
set -m
STUB_DO="sleep 1; $hello again >> src/hello.txt" job run "$file" >/dev/null &
group=$!
set +m
wait "$group"
kill -KILL -- "-$group" 2>/dev/null
check "a job goes on when its command's process group is killed" "$(job wait detached)" "detached: returned"

# Fix rounds
run_and_wait again "$hello"
fix_and_wait again 'echo "hello hello" > src/hello.txt; cp "$round_dir/brief.md" "$1/seen" 2>/dev/null || cp "$round_dir/brief.md" "$job/seen"'
check "fix: returns in round 2 with the round's usage" "$(state again '[.state, .round, .usage]')" \
    '["returned",2,{"rounds":[{"round":2,"tokens":7}]}]'
check "fix: sends the faults and keeps them" \
    "$(tail -1 "$jobs/again/seen"; cat "$jobs/again/round-1/faults.md")" $'Say hello twice\nSay hello twice'
fix_and_wait again true
check "fix: a round that changes nothing still returns" "$(state again '[.state, .round]')" '["returned",3]'
check "fix: stops after two fix rounds, and keeps the result" \
    "$(job fix again "$temp/faults"; echo $?; state again .state)" \
    $'limit_reached: the job has used its 2 fix rounds\n1\n"returned"'
touch stray
check "fix: refuses changes that the job didn't make" "$(job fix again "$temp/faults")" \
    "the worktree has uncommitted changes. Commit or remove them first"
check "run: refuses uncommitted changes" "$(job run "$(contract dirty)")" \
    "the worktree has uncommitted changes. Commit or remove them first"
rm stray
check "drop: records why" "$(job drop again "The goal changed"; state again .)" \
    $'again: dropped\n{"state":"dropped","why":"The goal changed"}'

# Each reason for a failure
new_worktree reasons
# fails_with NAME REASON: the run fails at once, with no round and no commit.
refused() { job run "$1" >/dev/null; echo "$? $(state "$2" '[.round, .reason]')"; }
check "invalid_contract" "$(refused "$(contract no-goal 'del(.goal)')" no-goal)" '1 [0,"invalid_contract"]'
check "invalid_contract: a corrected contract can run" "$(run_and_wait no-goal "$hello"; state no-goal .state)" '"returned"'
git reset -q --hard main

# invalid NAME JQ_FILTER DETAIL
invalid() { check "invalid_contract: $1" "$(job run "$(contract bad "$2")")" "invalid_contract: $3"; }
invalid "unknown version" '.version = 2' "version must be 1"
invalid "unknown kind" '.checks[0].kind = "guess"' "a check has an unknown kind"
invalid "unknown driver" '.worker = "unknown"' "unknown driver nothing"
invalid "misspelled field" '.deliverables[0].comit = false' "a deliverable has an unknown field"
invalid "deliverable outside access.write" '.deliverables[0].path = "hello.txt"' "hello.txt is outside access.write"
invalid "path with a similar name" '.access.write = ["sr"]' "src/hello.txt is outside access.write"
invalid "path out of the worktree" '.access.write += ["src/../.."]' "access.write must be a list of paths in the worktree"
invalid "input without a hash" '.inputs = [{role: "r", path: "art/dragon.txt"}]' "the input r needs a sha256"
invalid "compare with no such input" '.checks[0] = {id: "c", kind: "compare", with: "r", what: "w"}' \
    "a compare check needs the role of an input in with"
invalid "capability that the worker lacks" '.capability = "image"' "the worker doesn't have the capability image"
invalid "paid worker with no limit" '.worker = "paid"' "a paid worker needs limits.calls"
invalid "no support for commit: false" '.worker = "other" | .deliverables[0].commit = false' \
    'the driver other doesn'"'"'t support "commit": false'
check "invalid id: makes no folder" "$(job run "$(contract x '.id = "../x"')"; ls -d "$jobs/../x" 2>/dev/null)" \
    'invalid_contract: id must match ^[a-z0-9-]+$'
check "invalid JSON" "$(echo '{' > "$temp/broken"; job run "$temp/broken")" "invalid_contract: the contract isn't a valid JSON object"

check "worker_unavailable" "$(STUB_MISSING=1 refused "$(contract missing)" missing)" '1 [0,"worker_unavailable"]'
check "worker_unavailable: says what is missing" "$(state missing .detail)" '"STUB_KEY is not set"'
check "not_allowed: a worker that isn't in the project" "$(refused "$(contract stranger '.worker = "codex"')" stranger)" \
    '1 [0,"not_allowed"]'
run_and_wait refused-step 'echo "no network"; return "$not_allowed"'
check "not_allowed: a step that the provider refused" "$(state refused-step '[.round, .reason, .detail]')" \
    '[1,"not_allowed","no network"]'

dragon=$(shasum -a 256 < art/dragon.txt | cut -c1-64)
with_input='.inputs = [{role: "r", path: "art/dragon.txt", sha256: "'$dragon'"}]'
check "input with the right hash" "$(run_and_wait same-input "$hello" "$with_input"; state same-input .state)" '"returned"'
git reset -q --hard main
check "input_changed" "$(refused "$(contract new-input "$with_input | .inputs[0].sha256 |= sub(\"^.\"; \"g\") | .inputs[0].sha256 |= sub(\"g\"; if \"$dragon\"[0:1] == \"0\" then \"1\" else \"0\" end)")" new-input)" \
    '1 [0,"input_changed"]'

run_and_wait slow 'sleep 60 & echo $! > "$job/child"; sleep 60' '.limits.minutes = 0.02'
check "limit_reached: the minutes" "$(state slow '[.round, .reason]')" '[1,"limit_reached"]'
check "limit_reached: stops what the worker started" \
    "$(kill -0 "$(cat "$jobs/slow/child")" 2>/dev/null && ps -o stat= -p "$(cat "$jobs/slow/child")" | grep -vc Z)" ""

run_and_wait outside "$hello; echo x > other.txt"
check "outside_paths" "$(state outside '[.reason, .detail]') $(commits)" '["outside_paths","other.txt"] 0'
fix_and_wait outside 'rm other.txt'
check "outside_paths: a fix round can correct it" "$(state outside .state) $(git diff --name-only main HEAD)" '"returned" src/hello.txt'
git reset -q --hard main
run_and_wait commits "$hello; echo x > other.txt; git checkout -q -b mine; git add -A; git commit -qm mine"
check "outside_paths: also when the worker commits on another branch" \
    "$(state commits .reason) $(git branch --show-current) $(commits)" '"outside_paths" reasons 0'
git reset -q --hard main
run_and_wait renames "mkdir -p src; git mv art/dragon.txt src/hello.txt"
check "outside_paths: a file moved from outside" "$(state renames .detail)" '"art/dragon.txt"'
git reset -q --hard main

run_and_wait nothing true
check "missing_deliverable" "$(state nothing .reason)" '"missing_deliverable"'
run_and_wait wrong-type "$hello" '.deliverables[0].type = "image/png"'
check "missing_deliverable: the wrong type" "$(state wrong-type '[.reason, .detail]') $(commits)" \
    '["missing_deliverable","src/hello.txt isn'"'"'t image/png. It is text/plain"] 0'
git clean -qfd
run_and_wait link 'mkdir -p src; ln -s ../art/dragon.txt src/hello.txt'
check "missing_deliverable: a link" "$(state link .reason)" '"missing_deliverable"'
git clean -qfd
run_and_wait ignored 'mkdir -p src/build; echo x > src/build/a' '.deliverables[0].path = "src/build/a"'
check "missing_deliverable: a file that git ignores" "$(state ignored .detail)" '"git ignores src/build/a"'
git clean -qfdx

run_and_wait broken 'echo "the provider is down"; return 1'
check "worker_error" "$(state broken '[.reason, .detail]')" '["worker_error","the provider is down"]'
run_and_wait no-report 'rm "$round_dir/report.json"'
check "worker_error: no report" "$(state no-report .reason)" '"worker_error"'
check "wait: exits with 1 for a failed job" "$(job wait broken; echo $?)" \
    $'broken: failed, worker_error: the provider is down\n1'

STUB_DO="$hello; git add -A; git commit -qm mine; echo x > other.txt; echo \$\$ > \"\$job/pid\"; sleep 60" job run "$(contract lost)" >/dev/null
until [ -s "$jobs/lost/pid" ]; do sleep 0.1; done
kill -KILL "$(state lost .pid)"
check "worker_error: a job whose process is gone" "$(job wait lost)" \
    "lost: failed, worker_error: the process ended without a result"
check "a worker stops when its supervisor is gone" \
    "$(ps -o stat= -p "$(cat "$jobs/lost/pid")" | grep -vc Z)" 0
fix_and_wait lost 'rm other.txt; echo bye >> src/hello.txt'
check "fix: starts from the commit before the lost round" "$(state lost .state) $(commits)" '"returned" 1'
git reset -q --hard main

# A deliverable that stays out of git
private='.deliverables += [{path: "art/big.txt", type: "text/plain", commit: false}]'
run_and_wait private "$hello; echo big > \"\$(deliverable_file art/big.txt)\"" "$private"
check "commit: false: in files/ and not in the commit" \
    "$(cat "$jobs/private/files/art/big.txt") $(git show --name-only --format= HEAD)" "big src/hello.txt"
git reset -q --hard main
run_and_wait leaked "$hello; echo big | tee art/big.txt > \"\$(deliverable_file art/big.txt)\"" "$private | .access.write += [\"art/\"]"
check "commit: false: a copy in the worktree isn't committed" "$(state leaked '[.reason, .detail]') $(commits)" \
    '["outside_paths","art/big.txt"] 0'
git reset -q --hard main; git clean -qfd

# Keys
export STUB_KEY=key-1 OTHER_KEY=key-2 SHARED_KEY=key-3
run_and_wait keys "$hello; "'echo "${STUB_KEY:-none} ${OTHER_KEY:-none} ${SHARED_KEY:-none} $(jq -r .model <<<"$worker_config")" > "$job/seen"'
check "a worker gets its own keys and settings, and no other driver's keys" "$(cat "$jobs/keys/seen")" "key-1 none key-3 small"
unset STUB_KEY OTHER_KEY SHARED_KEY
git reset -q --hard main

# Paid calls
git clone -q "$temp/repo" "$temp/clone"
temp_repo=$temp/repo
paid='.worker = "paid" | .limits.calls = 2'
call='record_call || return; echo sent >> "$job/sent";'
check "paid: fails until allow-paid" "$(refused "$(contract paid "$paid")" paid)" '1 [0,"not_allowed"]'
job allow-paid >/dev/null
run_and_wait paid "$call $hello; kill -KILL \$PPID; sleep 5" "$paid"
fix_and_wait paid "$call $call $call"
check "paid: never passes limits.calls, over all rounds and after a crash" \
    "$(wc -l < "$jobs/paid/sent" | tr -d ' ') $(state paid '[.round, .reason, .usage.calls]')" '2 [2,"limit_reached",2]'
check "paid: no round starts when the calls are used" "$(job fix paid "$temp/faults"; state paid .round)" \
    $'limit_reached: the job has used its 2 paid calls\n2'
git -C "$temp/clone" worktree add -q "$temp/clone-tree" -b clone-tree
check "paid: a clone needs its own yes" \
    "$( (cd "$temp/clone-tree" && job run "$(contract paid "$paid")" | cut -d: -f1); job workers | tail -1; cd "$temp/clone" && job workers | tail -1)" \
    $'not_allowed\npaid calls allowed on this machine: yes\npaid calls allowed on this machine: no'

# Workers and the paid_calls setting
cd "$temp/clone" || exit 1
check "workers: lists each one and whether it can run" "$(STUB_MISSING=1 job workers | head -4)" \
    "free: code, can't run: STUB_KEY is not set
other: code, ready
paid: code, paid, can't run: STUB_KEY is not set
unknown: code, can't run: unknown driver nothing"
# setting PROJECT_JSON [PERSON]
setting() {
    jq ".paid_calls = $1" "$temp_repo/.consult/project.json" > .consult/project.json
    CONSULT_PAID_CALLS=${2:-} job workers | grep -v ready | grep -v run
}
no='paid calls allowed on this machine: no'
check "paid_calls: goal is the default" "$(setting null)" "paid calls: goal"$'\n'"$no"
check "paid_calls: a stricter person" "$(setting '{"ask":"limit","calls_per_goal":9}' goal)" \
    "paid calls: goal (from CONSULT_PAID_CALLS; the project has limit)"$'\n'"$no"
check "paid_calls: a less strict person" "$(setting '{"ask":"job"}' goal)" "paid calls: job"$'\n'"$no"
check "paid_calls: limit needs calls_per_goal" "$(setting '{"ask":"limit"}')" \
    ".consult/project.json: paid_calls.ask limit needs calls_per_goal"
check "paid_calls: an unknown personal setting" "$(setting null never)" "CONSULT_PAID_CALLS must be goal or job, not never"
rm .consult/project.json
check "no configuration: only the host's own worker" "$(job workers | head -1; CLAUDECODE=1 job workers | head -1)" \
    $'codex: code, can\'t run: unknown driver codex\nclaude: code, can\'t run: unknown driver claude'

# Where the commands run
cd "$temp_repo" || exit 1
check "run: refuses the main worktree" "$(job run "$(contract main)" | cut -d. -f1)" "run this in the worker's linked worktree"
check "status: lists the jobs of every worktree" "$(job status | grep -c "^first: accepted, round 1, worker free, worktree $temp/one,")" 1
check "status: prints one job" "$(job status private | sed 1,2d | jq -r .state)" returned
check "status: no such job" "$(job status nothing-here; echo $?)" $'no job nothing-here\n1'
check "wait: nothing is running" "$(job wait)" "no job is running"
job status '../x' >/dev/null; check "rejects an invalid id" $? 2
job fix >/dev/null; check "rejects missing arguments" $? 2
mkdir "$temp/plain"
check "outside a repository" "$(cd "$temp/plain" && GIT_CEILING_DIRECTORIES=$temp job allow-paid; echo $?)" $'not in a git repository\n1'

folder=$temp_repo/.git/worktrees/one/consult
check "git worktree remove deletes the job files" \
    "$(ls -d "$folder"; git worktree remove "$temp/one"; ls -d "$folder" 2>/dev/null)" "$folder"

if [ "$failures" -gt 0 ]; then echo "$failures failed"; exit 1; fi
echo "all passed"
