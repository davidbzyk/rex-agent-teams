# Sent over SSH by ./lane rm, including to lanes built before this script existed.
set -euo pipefail
main() {
    local action=$1 request=$2 plugin=${LANE_PLUGIN:-/opt/lane/plugin} run roster seats seat ready message dsn id receipt
    local waiting=()
    # The same lineup.json as say_to_lead uses. A Postgres run has no agents.json.
    run=$(ls -t "${TEAM_RUNS_ROOT:-$HOME/.local/state/rex-agent-team/mac/runs}"/*/lineup.json)
    run=${run%%$'\n'*}
    run=${run%/*}
    roster=$("$plugin/bin/team" --run "$run" roster --json)
    seats=$(jq -er '.[].tab' <<<"$roster")
    dsn=$(jq -er .store "$run/store.json")
    id=$(jq -er .run "$run/store.json")
    # SSH can fail before the request arrives or after the broadcast but before the
    # Mac gets its exit status. Serialize retries of this request and remember the send.
    receipt=$run/locks/shutdown-$request
    if [[ $action == send ]]; then
        mkdir -p "$run/locks"
        exec 9>>"$receipt"
        flock 9
    fi
    if [[ $action == send && ! -s $receipt ]]; then
        message='Manual shutdown requested. Stop taking or assigning work. Finish the current safe step. Commit and push only if already authorized and all checks and reviews allow it. Verify any push. Preserve blocked or unfinished work. Park each ticket you hold and use board handoff with branch, commit, local edits, tests, blockers and next step. Do not run lane-done. When safe to stop, run: /opt/lane/plugin/bin/team log "$TEAM_SEAT" shutdown-ready '"$request"
        # A failed lead or a busy seat must not delay delivery to the others.
        while IFS= read -r seat; do
            ( "$plugin/bin/team" --run "$run" send "$seat" "$message" --from minder --when-idle ||
                echo "Could not confirm delivery to $seat" >&2 ) </dev/null &
        done <<<"$seats"
        wait
        echo sent >&9
    fi
    ready=$(psql -XqAt -v ON_ERROR_STOP=1 -d "$dsn" -v run="$id" -v request="$request" <<'SQL'
select distinct seat from logbook
where run_id = :'run' and event = 'shutdown-ready' and detail = :'request';
SQL
    )
    while IFS= read -r seat; do
        grep -Fxq -- "$seat" <<<"$ready" || waiting+=("$seat")
    done <<<"$seats"
    if ((${#waiting[@]})); then
        echo "Waiting for: ${waiting[*]}"
    else
        echo "Every seat acknowledged shutdown."
    fi
    "$plugin/bin/board" --run "$run" left || return 10
    ((${#waiting[@]} == 0)) || return 10
}
main "$@" </dev/null
