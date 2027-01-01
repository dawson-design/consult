#!/bin/bash
# Gives one piece of work to another agent or an API, and records what happened.
# The lead agent writes a contract, a JSON file. A driver in workers/ does the work
# in a detached process. This script checks the result and commits it.
#
#   job.sh workers                         lists the workers and the paid_calls setting
#   job.sh allow-paid                      records the user's yes to paid calls here
#   job.sh run CONTRACT                    checks the contract, starts round 1, returns
#   job.sh wait [ID...]                    exits when a running job changes state
#   job.sh fix ID FAULTS_FILE              starts the next round with the faults
#   job.sh accept ID CHECKS_FILE CONTEXT   records the lead agent's results
#   job.sh drop ID WHY                     records that the work won't be used
#   job.sh status [ID]                     prints one job, or all in the repository
#
# CHECKS_FILE is a JSON object: each check's id, and what the lead agent saw.
# CONTEXT is the commit that saved the context, or "none: <reason>".
# Run these in the worker's worktree. workers, allow-paid, wait, and status also run
# elsewhere in the repository.
#
# Exits 0 for success, 1 for a failure, and 2 for wrong arguments. wait exits 1 if a
# job failed.
#
# A job's files are in <the worktree's git folder>/consult/jobs/<id>/, so
# git worktree remove deletes them. Besides contract.json and state.json:
#
#   calls.jsonl           one line for each paid request, over all rounds
#   files/<path>          deliverables with "commit": false
#   round-N/brief.md      what the worker must do in this round
#   round-N/report.json   the worker's report, with "usage" if the provider gave it
#   round-N/log.jsonl     the worker's raw output
#   round-N/driver.log    what the driver printed
#   round-N/faults.md     what the lead agent sent back after this round
#   round-N/base          the branch and commit before the round, while it runs
#
# A driver, workers/<name>.sh, has two settings and three functions:
#
#   worker_keys="A B"              the environment variables that have its keys
#   worker_writes_files=yes        it supports "commit": false; otherwise "no"
#   worker_ready                   succeeds if it can run, or prints what is missing
#   worker_run JOB_DIR WORKTREE    does round 1
#   worker_fix JOB_DIR WORKTREE    does the next round
#
# worker_run and worker_fix start in the worktree, and can use:
#
#   $round_dir                     this round's folder, with brief.md. The driver writes
#                                  report.json and log.jsonl there
#   $worker_config                 the worker's entry in .consult/project.json
#   record_call [JSON_OBJECT]      call it before each paid request, one at a time. If
#                                  it fails, return its exit code and send nothing
#   deliverable_file PATH          prints where to write a deliverable
#
# They return 0 when the work is done, $limit_reached, $not_allowed when the provider
# refused a step, or any other code for an error. The last line that they print
# becomes the error's detail. They must never print a key.
set -euo pipefail

scripts=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
limit_reached=10
not_allowed=11

usage() { sed -n '6,13s/^# *//p' "${BASH_SOURCE[0]}" >&2; exit 2; }
# In a command substitution, this ends only the substitution, and bash turns set -e off
# there. So assign the output to a variable first, and check it inside a nested one.
fail() { echo "$1" >&2; exit 1; }

# --- The contract -----------------------------------------------------------

# Shared jq functions. need prints the message unless the condition is true, and a
# wrong type counts as false.
# shellcheck disable=SC2016 # jq's variables
jq_rules='
    def need(condition; $message): if (try condition catch false) then empty else $message end;
    def text: type == "string" and test("\\S");
    def one_line: text and (test("[\\x00-\\x1f]") | not);
    def positive: type == "number" and . > 0;
    def whole: type == "number" and . == floor;
    def only($fields): type == "object" and (keys - $fields == []);
    def list: if type == "array" then .[] else empty end;
    def unique_by_value: length == (unique | length);
    def in_worktree: one_line and (startswith("/") | not)
        and (rtrimstr("/") | split("/")
             | all(.[]; . != "" and . != "." and . != ".." and ascii_downcase != ".git"));
    def inside($folders): . as $path
        | any($folders[]; rtrimstr("/") as $folder
              | $path == $folder or ($path | startswith($folder + "/")));
'

# Prints one line for each fault in a contract. An unknown field is a fault, because a
# misspelled "commit" would put a private file in git.
# shellcheck disable=SC2016 # jq's variables
contract_faults='
    . as $contract
    | need(.version == 1; "version must be 1"),
      need(only(["version", "id", "capability", "worker", "goal", "why", "inputs",
          "constraints", "deliverables", "checks", "limits", "access", "feature"]);
          "the contract has an unknown field"),
      need(.capability | one_line; "capability is missing"),
      need(.worker | one_line; "worker is missing"),
      need(.goal | text; "goal is missing"),
      need(.why | text; "why is missing"),
      need(.constraints // [] | type == "array" and all(.[]; text); "constraints must be a list of text"),
      need((has("feature") | not) or (.feature | in_worktree); "feature must be a path in the worktree"),

      need(.limits | only(["minutes", "calls", "rounds"]); "limits has an unknown field"),
      need(.limits.minutes | positive; "limits.minutes must be more than 0"),
      need((.limits | has("calls") | not) or (.limits.calls | positive and whole);
          "limits.calls must be a whole number above 0"),
      need((.limits | has("rounds") | not) or (.limits.rounds | whole and . >= 0);
          "limits.rounds must be a whole number"),

      need(.access | only(["write"]); "access has an unknown field"),
      need(.access.write | type == "array" and all(.[]; in_worktree);
          "access.write must be a list of paths in the worktree"),

      need(.inputs // [] | type == "array"; "inputs must be a list"),
      need([.inputs // [] | .[].role] | unique_by_value; "two inputs have the same role"),
      (.inputs // [] | list
        | need(only(["role", "path", "sha256"]); "an input has an unknown field"),
          need(.role | one_line; "an input has no role"),
          need(.path | one_line; "an input has no path"),
          need((has("sha256") | not) or (.sha256 | test("^[0-9a-f]{64}$"));
              "the sha256 of an input is not a SHA-256 hash")),

      need(.deliverables | type == "array" and length > 0; "deliverables is empty"),
      need([.deliverables[].path] | unique_by_value; "two deliverables have the same path"),
      (.deliverables | list
        | need(only(["path", "type", "commit"]); "a deliverable has an unknown field"),
          need(.path | in_worktree and (endswith("/") | not); "a deliverable needs a file path in the worktree"),
          need(.type | test("^[a-z]+/[a-z0-9.+-]+$"); "a deliverable has no valid type"),
          need((has("commit") | not) or (.commit | type == "boolean"); "commit must be true or false"),
          need(.commit == false or (.path | inside($contract.access.write));
              "\(.path) is outside access.write")),

      need(.checks | type == "array" and length > 0; "checks is empty"),
      need([.checks[].id] | unique_by_value; "two checks have the same id"),
      (.checks | list
        | need(.id | one_line; "a check has no id"),
          (if .kind == "command" then
              need(only(["id", "kind", "run"]); "a command check has an unknown field"),
              need(.run | text; "a command check has no run")
           elif .kind == "compare" then
              need(only(["id", "kind", "with", "what"]); "a compare check has an unknown field"),
              need(.what | text; "a compare check has no what"),
              need(.with as $role | any($contract.inputs[]; .role == $role);
                  "a compare check needs the role of an input in with")
           else "a check has an unknown kind" end))
'

# shellcheck disable=SC2016 # jq's variables
brief_template='
    def section($title; $lines): if ($lines | length) > 0 then "\n## \($title)\n", $lines[] else empty end;
    "# \(.goal)", "", .why,
    section("Inputs"; [.inputs // [] | .[] | "- \(.role): `\(.path)`"]),
    section("Constraints"; [.constraints // [] | .[] | "- \(.)"]),
    section("Deliverables"; [.deliverables[]
        | "- `\(if .commit == false then $files + "/" + .path else .path end)` (\(.type))"]),
    section("Checks"; [.checks[] | if .kind == "command" then "- \(.id): run `\(.run)`"
        elif .kind == "compare" then "- \(.id): compare with \(.with). \(.what)"
        else error("unknown kind") end]),
    section("Paths that you may change"; [(.access.write[] | "- `\(.)`")]),
    section("Rules"; [
        (if .feature then "- Read `\(.feature)` first. It describes the feature." else empty end),
        "- Follow the repository'"'"'s instructions.",
        "- Change no other path. Leave your changes uncommitted: a script commits them.",
        "- Don'"'"'t push, merge, or change branches.",
        "- Another agent started you, so nobody can answer a question. Put questions and doubts in your report."])
'

contract_value() { jq -r "$2" "$1/contract.json"; }

# --- The project's configuration --------------------------------------------

# With no list of workers, a job can use only the host's own kind of worker.
project_config() {
    local file="$1/.consult/project.json" own=codex
    [ -z "${CLAUDECODE:-}" ] || own=claude
    if [ -f "$file" ]; then cat "$file"; else echo '{"version": 1}'; fi |
        jq --arg own "$own" 'if type == "object" and has("workers") == false then
            .workers = {($own): {driver: $own, capabilities: ["code"], paid: false}} else . end'
}

# shellcheck disable=SC2016 # jq's variables
config_faults='
    need(.version == 1; "version must be 1"),
    need(.workers | type == "object"; "workers must be an object"),
    (.workers | objects | to_entries[] | .key as $name | .value
      | need(.driver | test("^[a-z][a-z0-9-]*$"); "worker \($name) has no valid driver"),
        need(.capabilities | type == "array" and length > 0 and all(.[]; one_line);
            "worker \($name) has no capabilities"),
        need(.paid | type == "boolean"; "worker \($name) needs paid: true or false")),
    need(.paid_calls.ask // "goal" | IN("goal", "job", "limit"); "paid_calls.ask must be goal, job, or limit"),
    need(.paid_calls.ask != "limit" or (.paid_calls.calls_per_goal | positive and whole);
        "paid_calls.ask limit needs calls_per_goal")
'

# Prints the first fault in the configuration.
config_fault() {
    local faults
    faults=$(jq -er "$jq_rules [$config_faults] | .[0] // \"\"" <<<"$1" 2>/dev/null) || faults="it isn't valid JSON"
    [ -z "$faults" ] || echo ".consult/project.json: $faults"
}

# A person's setting applies only if it asks more often than the project's.
paid_calls_setting() {
    local person=${CONSULT_PAID_CALLS:-}
    case "$person" in
        ''|goal|job) ;;
        *) fail "CONSULT_PAID_CALLS must be goal or job, not $person" ;;
    esac
    jq -r --arg person "$person" '
        {limit: 0, goal: 1, job: 2} as $strictness
        | (.paid_calls.ask // "goal") as $project
        | if $person != "" and $strictness[$person] > $strictness[$project]
          then "\($person) (from CONSULT_PAID_CALLS; the project has \($project))"
          elif $project == "limit" then "limit (\(.paid_calls.calls_per_goal) calls for each goal)"
          else $project end' <<<"$1"
}

# --- Git --------------------------------------------------------------------

git_path() { git rev-parse --path-format=absolute "$1" 2>/dev/null || fail "not in a git repository"; }

# Sets worktree, git_dir, and jobs for the worker's worktree.
enter_worktree() {
    git_dir=$(git_path --git-dir)
    [ "$git_dir" != "$(git_path --git-common-dir)" ] ||
        fail "run this in the worker's linked worktree. Nothing deletes job files in the main one"
    worktree=$(git_path --show-toplevel)
    jobs="$git_dir/consult/jobs"
}

# Prints each changed path. A rename counts as two paths.
changed_paths() {
    git -C "$worktree" status --porcelain=v1 -z --untracked-files=all --no-renames |
        tr '\0' '\n' | cut -c4-
}

require_clean_worktree() {
    local changes
    changes=$(changed_paths)
    [ -z "$changes" ] || fail "the worktree has uncommitted changes. Commit or remove them first"
}

record_base() {
    local branch
    branch=$(git -C "$worktree" symbolic-ref -q HEAD) || fail "the worktree isn't on a branch"
    echo "$branch $(git -C "$worktree" rev-parse HEAD)" > "$1/base"
}

# Puts the branch back where the round started and keeps the files. A worker that
# committed or changed branches would otherwise avoid the check of its paths.
restore_branch() {
    local branch commit
    [ -f "$1/base" ] || return 0
    read -r branch commit < "$1/base"
    git -C "$worktree" symbolic-ref HEAD "$branch" &&
        git -C "$worktree" reset -q --soft "$commit" && rm "$1/base"
}

# --- States -----------------------------------------------------------------

job_state() { jq -r .state "$1/state.json" 2>/dev/null || echo missing; }
job_round() { jq -r '.round // empty' "$1/state.json"; }

write_state() {
    jq . > "$1/state.json.new"
    mv "$1/state.json.new" "$1/state.json"
}

rounds_started() {
    local number=0
    while [ -d "$1/round-$((number + 1))" ]; do number=$((number + 1)); done
    echo "$number"
}

# Prints what each round's provider reported, and the number of paid calls.
# Providers differ in whether a later round's numbers include the earlier ones, so
# this doesn't add them up.
job_usage() {
    local number=1 calls=null
    [ ! -f "$1/calls.jsonl" ] || calls=$(wc -l < "$1/calls.jsonl")
    while [ -d "$1/round-$number" ]; do
        jq -c --argjson round "$number" '.usage | objects | {round: $round} + .' \
            "$1/round-$number/report.json" 2>/dev/null || true
        number=$((number + 1))
    done | jq -s --argjson calls "$calls" '{calls: $calls, rounds: .} | with_entries(select(.value != null))'
}

# record_failure JOB_DIR ROUND REASON DETAIL. Round 0 means that none started.
record_failure() {
    jq -n --argjson round "$2" --arg reason "$3" --arg detail "$4" --argjson usage "$(job_usage "$1")" \
        '{state: "failed", round: $round, reason: $reason, detail: $detail}
         + if $usage.rounds == [] and $usage.calls == null then {} else {usage: $usage} end' |
        write_state "$1"
}

# take_lock GIT_DIR: one round runs at a time in a worktree. The lock is on file
# descriptor 9, and the supervisor inherits it. The system releases it when the
# supervisor ends for any reason, so a free lock shows that no job is running. A
# process ID can't show that, because a restart can give it to another process.
take_lock() {
    mkdir -p "$1/consult"
    exec 9>>"$1/consult/lock"
    perl -MFcntl=:flock -e 'open(my $lock, ">>&=", 9) or die; exit(flock($lock, LOCK_EX | LOCK_NB) ? 0 : 1)'
}

# Call it only with the lock.
mark_if_lost() {
    [ "$(job_state "$1")" = running ] || return 0
    record_failure "$1" "$(job_round "$1")" worker_error "the process ended without a result"
}

# Prints the job's state, after recording a failure if its process is gone.
current_state() {
    if [ "$(job_state "$1")" = running ]; then
        (if take_lock "${1%/consult/jobs/*}"; then mark_if_lost "$1"; fi)
    fi
    job_state "$1"
}

lock_worktree() {
    local job tries=0
    # wait can return just before the last supervisor exits, so try for a second.
    until take_lock "$git_dir"; do
        tries=$((tries + 1))
        [ "$tries" -lt 10 ] || fail "another job is running in this worktree"
        sleep 0.1
    done
    for job in "$jobs"/*/; do [ ! -d "$job" ] || mark_if_lost "${job%/}"; done
}

# --- Checks before a round --------------------------------------------------

# reject REASON DETAIL: stops before the round starts. Only run records it, because a
# fix that can't start leaves the last round's result as it was.
reject() {
    [ "$round" -ne 1 ] || record_failure "$job" 0 "$1" "$2"
    fail "$1: $2"
}

check_contract() {
    local faults
    faults=$(jq -r "$jq_rules $contract_faults" "$job/contract.json") || faults="the contract can't be checked"
    [ -z "$faults" ] || reject invalid_contract "$(paste -s -d ';' - <<<"$faults" | sed 's/;/; /g')"
}

# Sets worker_config and driver from the project's configuration.
load_worker() {
    local config fault name
    config=$(project_config "$worktree" 2>/dev/null) || reject invalid_contract ".consult/project.json: it isn't valid JSON"
    fault=$(config_fault "$config")
    [ -z "$fault" ] || reject invalid_contract "$fault"
    name=$(contract_value "$job" .worker)
    worker_config=$(jq -ce --arg name "$name" '.workers[$name] // empty' <<<"$config") ||
        reject not_allowed "the project's workers don't include $name"
    driver=$(jq -r .driver <<<"$worker_config")
    [ -f "$scripts/workers/$driver.sh" ] || reject invalid_contract "unknown driver $driver"
}

check_worker_fits() {
    local capability paid
    capability=$(contract_value "$job" .capability)
    jq -e --arg capability "$capability" '.capabilities | index([$capability])' <<<"$worker_config" >/dev/null ||
        reject invalid_contract "the worker doesn't have the capability $capability"
    if [ "$(contract_value "$job" 'any(.deliverables[]; .commit == false)')" = true ] &&
        [ "$(driver_setting "$driver" worker_writes_files)" != yes ]; then
        reject invalid_contract "the driver $driver doesn't support \"commit\": false"
    fi
    paid=$(jq -r .paid <<<"$worker_config")
    [ "$paid" = true ] || return 0
    [ "$(contract_value "$job" '.limits | has("calls")')" = true ] ||
        reject invalid_contract "a paid worker needs limits.calls"
    [ -f "$(paid_calls_file)" ] ||
        reject not_allowed "the user hasn't agreed to paid calls in this repository on this machine. After a yes, run job.sh allow-paid"
}

# An input without a hash must be a folder, or a file that the job may change.
check_inputs() {
    local role path hash may_change
    while IFS=$'\t' read -r may_change hash role path; do
        case "$path" in /*) ;; *) path="$worktree/$path" ;; esac
        if [ "$hash" = none ]; then
            [ -e "$path" ] || reject invalid_contract "the input $role doesn't exist"
            [ -d "$path" ] || [ "$may_change" = true ] || reject invalid_contract "the input $role needs a sha256"
        elif [ ! -f "$path" ]; then
            reject input_changed "the input $role is missing"
        elif [ "$(hash_file "$path")" != "$hash" ]; then
            reject input_changed "the input $role has another sha256"
        fi
    done < <(jq -r "$jq_rules"' .access.write as $write | .inputs // [] | .[]
        | "\(.path | inside($write))\t\(.sha256 // "none")\t\(.role)\t\(.path)"' "$job/contract.json")
}

check_worker_ready() {
    local missing
    missing=$( (use_driver; worker_ready) 2>&1 9>&-) || reject worker_unavailable "${missing:-$driver is not ready}"
}

check_before_round() {
    check_contract
    load_worker
    check_worker_fits
    check_inputs
    check_worker_ready
}

hash_file() { shasum -a 256 < "$1" | cut -d ' ' -f 1; }

paid_calls_file() {
    local shared
    shared=$(git_path --git-common-dir) || exit 1
    echo "$shared/consult/paid-calls-allowed"
}

# --- Drivers ----------------------------------------------------------------

driver_names() {
    local file name
    for file in "$scripts"/workers/*.sh; do
        name=$(basename "$file" .sh)
        [[ ! "$name" =~ ^[a-z][a-z0-9-]*$ ]] || echo "$name"
    done
}

# shellcheck source=/dev/null
driver_setting() { (source "$scripts/workers/$1.sh"; echo "${!2:-}"); }

# Loads the driver and removes the other drivers' keys from the environment.
use_driver() {
    local name key own
    own=$(driver_setting "$driver" worker_keys)
    for name in $(driver_names); do
        for key in $(driver_setting "$name" worker_keys); do
            case " $own " in *" $key "*) ;; *) unset "$key" ;; esac
        done
    done
    # shellcheck source=/dev/null
    source "$scripts/workers/$driver.sh"
}

record_call() {
    local extra=${1:-} limit made=0
    [ -n "$extra" ] || extra='{}'
    limit=$(contract_value "$job" '.limits.calls // 0')
    [ ! -f "$job/calls.jsonl" ] || made=$(wc -l < "$job/calls.jsonl")
    if [ "$made" -ge "$limit" ]; then
        echo "the job has used its $limit paid calls" >&2
        return "$limit_reached"
    fi
    jq -nc --argjson round "$round" --arg at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" --argjson extra "$extra" \
        '$extra + {round: $round, at: $at}' >> "$job/calls.jsonl"
}

deliverable_file() {
    local path=$1 folder=$worktree
    [ "$(jq -r --arg path "$path" 'any(.deliverables[]; .path == $path and .commit == false)' \
        "$job/contract.json")" = false ] || folder="$job/files"
    mkdir -p "$(dirname "$folder/$path")"
    echo "$folder/$path"
}

# The worker's own process, which leads a process group. If the supervisor dies, the
# guard stops the group, so no worker goes on after its job has failed. The guard
# keeps the lock until then.
work() {
    local supervisor=$PPID
    (while kill -0 "$supervisor" 2>/dev/null; do sleep 1; done; kill -KILL -- "-$$") &
    disown
    exec 9>&-
    use_driver
    cd "$worktree"
    if [ "$round" -eq 1 ]; then worker_run "$job" "$worktree"; else worker_fix "$job" "$worktree"; fi
}

# --- A round ----------------------------------------------------------------

# Replaces the current shell, so call it with &. Then $! is the new session's leader.
in_new_session() { exec perl -MPOSIX=setsid -e 'setsid() != -1 or die "setsid: $!"; exec @ARGV or die "exec: $!"' -- "$@"; }

# Starts the supervisor, and returns when it has recorded that the round is running.
start_round() {
    local pid
    record_base "$round_dir"
    export worker_config driver
    in_new_session "$BASH" "$scripts/job.sh" supervise "$job" "$round" </dev/null >>"$round_dir/driver.log" 2>&1 &
    pid=$!
    while kill -0 "$pid" 2>/dev/null && ! round_recorded; do sleep 0.1; done
    if ! round_recorded; then
        record_failure "$job" "$round" worker_error "the job didn't start. See $round_dir/driver.log"
        fail "$(describe_state "$job")"
    fi
    echo "$(basename "$job"): running, round $round. Files: $job"
}

round_recorded() { [ "$(job_round "$job" 2>/dev/null)" = "$round" ]; }

# Runs in its own session, so that it goes on when the lead agent's terminal closes.
supervise() {
    local code=0
    jq -n --argjson pid $$ --argjson round "$round" --arg at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
        '{state: "running", pid: $pid, round: $round, started_at: $at}' | write_state "$job"
    run_worker || code=$?
    restore_branch "$round_dir" || finish_failed worker_error "the branch can't go back to the commit before the round"
    case "$code" in
        0) check_result ;;
        "$limit_reached") finish_failed limit_reached "$(last_line)" ;;
        "$not_allowed") finish_failed not_allowed "$(last_line)" ;;
        *) finish_failed worker_error "$(last_line)" ;;
    esac
}

# Returns the worker's exit code. Stops the worker when its minutes are over, and
# whatever it left running when it ends.
run_worker() {
    local seconds started=$SECONDS pid code=0
    seconds=$(contract_value "$job" '.limits.minutes * 60 | ceil')
    in_new_session "$BASH" "$scripts/job.sh" work "$job" "$round" &
    pid=$!
    while kill -0 "$pid" 2>/dev/null; do
        if [ $((SECONDS - started)) -ge "$seconds" ]; then
            kill -TERM -- "-$pid" 2>/dev/null || true
            sleep 2
            kill -KILL -- "-$pid" 2>/dev/null || true
            echo "the worker used its $(contract_value "$job" .limits.minutes) minutes"
            return "$limit_reached"
        fi
        sleep 0.2
    done
    wait "$pid" || code=$?
    kill -KILL -- "-$pid" 2>/dev/null || true
    return "$code"
}

last_line() {
    local line
    line=$(grep -v '^[[:space:]]*$' "$round_dir/driver.log" | tail -1 | cut -c1-300) || true
    echo "${line:-the worker stopped and printed nothing}"
}

finish_failed() { record_failure "$job" "$round" "$1" "$2"; exit 0; }

check_result() {
    local outside
    jq -e 'type == "object"' "$round_dir/report.json" >/dev/null 2>&1 ||
        finish_failed worker_error "the worker wrote no valid report.json"
    outside=$(outside_paths)
    [ -z "$outside" ] || finish_failed outside_paths "$outside"
    check_deliverables
    commit_changes
    jq -n --argjson round "$round" --argjson usage "$(job_usage "$job")" \
        --slurpfile deliverables <(hash_deliverables) \
        '{state: "returned", round: $round, deliverables: $deliverables, usage: $usage}' | write_state "$job"
}

# Prints the changed paths that aren't in access.write, and any deliverable that must
# stay out of git.
outside_paths() {
    changed_paths | jq -Rrn --slurpfile contract "$job/contract.json" "$jq_rules"'
        $contract[0] as $contract
        | [$contract.deliverables[] | select(.commit == false) | .path] as $private
        | [inputs | select((inside($contract.access.write) | not) or IN($private[]))]
        | join(", ")'
}

check_deliverables() {
    local path type file
    while IFS=$'\t' read -r type path; do
        file=$(deliverable_file "$path")
        if [ -L "$file" ] || [ ! -f "$file" ] || [ ! -s "$file" ]; then
            finish_failed missing_deliverable "$path doesn't exist, is empty, or is a link"
        fi
        has_type "$file" "$type" ||
            finish_failed missing_deliverable "$path isn't $type. It is $(file -b --mime-type "$file")"
        if [ "$file" = "$worktree/$path" ] && git -C "$worktree" check-ignore -q -- "$path"; then
            finish_failed missing_deliverable "git ignores $path"
        fi
    done < <(contract_value "$job" '.deliverables[] | "\(.type)\t\(.path)"')
}

# file can't tell one text format from another, so any text passes for text/*.
has_type() {
    case "$2" in
        text/*) [ "$(file -b --mime-encoding "$1")" != binary ] ;;
        application/json) jq -e -n 'reduce inputs as $value (0; . + 1) > 0' "$1" >/dev/null 2>&1 ;;
        *) [ "$(file -b --mime-type "$1")" = "$2" ] ;;
    esac
}

commit_changes() {
    local changes
    changes=$(changed_paths)
    [ -n "$changes" ] || return 0
    { git -C "$worktree" add -A &&
        git -C "$worktree" commit -q -m "Job $(basename "$job"), round $round" -m "$(contract_value "$job" .goal)"; } 9>&- ||
        finish_failed worker_error "git commit failed: $(last_line)"
}

hash_deliverables() {
    local path
    while IFS= read -r path; do
        jq -n --arg path "$path" --arg hash "$(hash_file "$(deliverable_file "$path")")" '{path: $path, sha256: $hash}'
    done < <(contract_value "$job" '.deliverables[].path')
}

# --- Commands ---------------------------------------------------------------

require_id() { [[ "$1" =~ ^[a-z0-9-]+$ ]] || { echo "invalid job id: $1" >&2; exit 2; }; }

require_file() { [ -f "$1" ] || { echo "no such file: $1" >&2; exit 2; }; }

# Sets job for a command that changes an existing job.
open_job() {
    require_id "$1"
    enter_worktree
    job="$jobs/$1"
    [ -f "$job/state.json" ] || fail "this worktree has no job $1"
}

run_job() {
    local id
    require_file "$1"
    enter_worktree
    id=$(jq -r '.id | strings' "$1" 2>/dev/null) || fail "invalid_contract: the contract isn't a valid JSON object"
    [[ "$id" =~ ^[a-z0-9-]+$ ]] || fail "invalid_contract: id must match ^[a-z0-9-]+\$"
    lock_worktree
    job="$jobs/$id"
    round=1
    round_dir="$job/round-1"
    [ ! -d "$round_dir" ] || fail "this worktree already has a job $id"
    require_clean_worktree
    mkdir -p "$job"
    cat "$1" > "$job/contract.json"
    check_before_round
    mkdir "$round_dir"
    jq -r --arg files "$job/files" "$brief_template" "$job/contract.json" > "$round_dir/brief.md"
    start_round
}

fix_job() {
    local state last
    require_file "$2"
    open_job "$1"
    lock_worktree
    state=$(job_state "$job")
    last=$(rounds_started "$job")
    case "$state" in
        returned) require_clean_worktree ;;
        failed) [ "$last" -gt 0 ] || fail "the job has no round to fix. Correct its contract, then use job.sh run" ;;
        *) fail "the job is $state" ;;
    esac
    round=$((last + 1))
    round_dir="$job/round-$round"
    check_limits_left
    check_before_round
    restore_branch "$job/round-$last" || fail "the branch can't go back to the commit before round $last"
    cat "$2" > "$job/round-$last/faults.md"
    mkdir "$round_dir"
    write_fix_brief "$job/round-$last/faults.md" > "$round_dir/brief.md"
    start_round
}

check_limits_left() {
    local rounds calls
    rounds=$(contract_value "$job" '.limits.rounds // 2')
    [ "$round" -le $((rounds + 1)) ] || reject limit_reached "the job has used its $rounds fix rounds"
    calls=$(contract_value "$job" '.limits.calls // empty')
    if [ -n "$calls" ] && [ -f "$job/calls.jsonl" ] && [ "$(wc -l < "$job/calls.jsonl")" -ge "$calls" ]; then
        reject limit_reached "the job has used its $calls paid calls"
    fi
}

write_fix_brief() {
    echo "Your work on this job has the faults below. Correct them. The goal, the constraints,"
    echo "and the paths that you may change are the same as before."
    echo
    cat "$1"
}

accept_job() {
    local checks context
    require_file "$2"
    open_job "$1"
    [ "$(current_state "$job")" = returned ] || fail "the job is $(job_state "$job"), not returned"
    # shellcheck disable=SC2016 # jq's variables
    checks=$(jq -e --slurpfile contract "$job/contract.json" '
        . as $seen | [$contract[0].checks[].id] as $ids
        | if type == "object" and (keys - $ids) == []
              and all($ids[]; $seen[.] | type == "string" and test("\\S"))
          then [$ids[] | {id: ., saw: $seen[.]}] else empty end' "$2" 2>/dev/null) ||
        fail "$2 must be a JSON object that gives, for each of these checks and no other, what you saw: $(contract_value "$job" '[.checks[].id] | join(", ")')"
    context=$(saved_context "$3")
    jq -n --argjson checks "$checks" --arg context "$context" \
        '{state: "accepted", checks: $checks, context: $context}' | write_state "$job"
    echo "$1: accepted"
}

# Prints the full commit, or the reason that there is none.
saved_context() {
    local commit
    if [[ "$1" =~ ^none:[[:space:]]*[^[:space:]] ]]; then echo "$1"; return; fi
    commit=$(git -C "$worktree" rev-parse --verify --quiet --end-of-options "$1^{commit}") ||
        fail "the context must be a commit, or none: <reason>"
    git -C "$worktree" merge-base --is-ancestor "$commit" HEAD || fail "the commit $1 isn't on this branch"
    echo "$commit"
}

drop_job() {
    local state
    [[ "$2" =~ [^[:space:]] ]] || { echo "say why the work won't be used" >&2; exit 2; }
    open_job "$1"
    state=$(current_state "$job")
    case "$state" in
        returned|failed) ;;
        *) fail "the job is $state" ;;
    esac
    jq -n --arg why "$2" '{state: "dropped", why: $why}' | write_state "$job"
    echo "$1: dropped"
}

list_workers() {
    local root config fault setting name allowed=no
    root=$(git_path --show-toplevel)
    config=$(project_config "$root" 2>/dev/null) || fail ".consult/project.json: it isn't valid JSON"
    fault=$(config_fault "$config")
    [ -z "$fault" ] || fail "$fault"
    setting=$(paid_calls_setting "$config")
    while IFS= read -r name; do
        worker_config=$(jq -c --arg name "$name" '.workers[$name]' <<<"$config")
        echo "$name: $(jq -r '(.capabilities | join(", ")) + if .paid then ", paid" else "" end' <<<"$worker_config"), $(readiness)"
    done < <(jq -r '.workers | keys[]' <<<"$config")
    echo "paid calls: $setting"
    [ ! -f "$(paid_calls_file)" ] || allowed=yes
    echo "paid calls allowed on this machine: $allowed"
}

readiness() {
    local missing
    driver=$(jq -r .driver <<<"$worker_config")
    if [ ! -f "$scripts/workers/$driver.sh" ]; then
        echo "can't run: unknown driver $driver"
    elif missing=$( (use_driver; worker_ready) 2>&1); then
        echo "ready"
    else
        echo "can't run: $missing"
    fi
}

allow_paid() {
    local file
    file=$(paid_calls_file)
    mkdir -p "$(dirname "$file")"
    date -u +%Y-%m-%dT%H:%M:%SZ > "$file"
    echo "paid calls are allowed in this repository on this machine"
}

# Prints the folder of each job with this ID, or of every job. An ID is unique only in
# its worktree, so a job in the current worktree comes before the others.
find_jobs() {
    local common here folder
    common=$(git_path --git-common-dir) || exit 1
    here=$(git_path --git-dir) || exit 1
    if [ -n "${1:-}" ] && [ -f "$here/consult/jobs/$1/state.json" ]; then echo "$here/consult/jobs/$1"; return; fi
    # shellcheck disable=SC2231 # Without an ID, the * must expand.
    for folder in "$common"/worktrees/*/consult/jobs/${1:-*}/; do
        [ ! -f "$folder/state.json" ] || echo "${folder%/}"
    done
}

job_worktree() {
    local admin=${1%/consult/jobs/*} path
    path=$(cat "$admin/gitdir")
    case "$path" in /*) ;; *) path="$admin/$path" ;; esac
    dirname "$path"
}

print_job() {
    echo "$(basename "$1"): $(current_state "$1"), round $(rounds_started "$1"), worker $(contract_value "$1" '.worker // "none"'), worktree $(job_worktree "$1"), usage $(job_usage "$1" | jq -c .)"
}

print_status() {
    local found folder
    [ $# -eq 0 ] || require_id "$1"
    found=$(find_jobs "$@")
    if [ -z "$found" ]; then
        [ $# -eq 0 ] || fail "no job $1"
        echo "no jobs"
        return
    fi
    while IFS= read -r folder; do
        print_job "$folder"
        [ $# -eq 0 ] || { echo "files: $folder"; cat "$folder/state.json"; }
    done <<<"$found"
}

# Prints the jobs to wait for: the named ones, or every job that is running.
jobs_to_watch() {
    local id found folder
    if [ $# -eq 0 ]; then
        while IFS= read -r folder; do
            [ -z "$folder" ] || [ "$(job_state "$folder")" != running ] || echo "$folder"
        done <<<"$(find_jobs)"
        return
    fi
    for id in "$@"; do
        found=$(find_jobs "$id")
        [ -n "$found" ] || fail "no job $id"
        echo "$found"
    done
}

wait_for_jobs() {
    local id watched folder state changed="" code=0
    for id in "$@"; do require_id "$id"; done
    watched=$(jobs_to_watch "$@")
    [ -n "$watched" ] || { echo "no job is running"; return; }
    while true; do
        while IFS= read -r folder; do
            state=$(current_state "$folder")
            [ "$state" != running ] || continue
            changed=yes
            echo "$(basename "$folder"): $(describe_state "$folder")"
            case "$state" in failed|missing) code=1 ;; esac
        done <<<"$watched"
        [ -z "$changed" ] || return "$code"
        sleep 0.3
    done
}

describe_state() {
    [ -f "$1/state.json" ] || { echo "gone"; return; }
    jq -r '.state + if .state == "failed" then ", \(.reason): \(.detail)" else "" end' "$1/state.json"
}

# Sets what supervise and work need. Only this script calls them.
enter_round() {
    job=$1
    round=$2
    round_dir="$job/round-$round"
    enter_worktree
}

case "${1:-}" in
    workers) [ $# -eq 1 ] || usage; list_workers ;;
    allow-paid) [ $# -eq 1 ] || usage; allow_paid ;;
    run) [ $# -eq 2 ] || usage; run_job "$2" ;;
    wait) shift; wait_for_jobs "$@" ;;
    fix) [ $# -eq 3 ] || usage; fix_job "$2" "$3" ;;
    accept) [ $# -eq 4 ] || usage; accept_job "$2" "$3" "$4" ;;
    drop) [ $# -eq 3 ] || usage; drop_job "$2" "$3" ;;
    status) [ $# -le 2 ] || usage; shift; print_status "$@" ;;
    supervise) enter_round "$2" "$3"; supervise ;;
    work) enter_round "$2" "$3"; work ;;
    *) usage ;;
esac
