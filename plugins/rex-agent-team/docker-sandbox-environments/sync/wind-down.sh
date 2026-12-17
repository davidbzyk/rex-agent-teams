# Sent over SSH by ./lane rm, including to lanes built before this script existed.
set -euo pipefail
# A refresh can overlap a disconnected SSH session. Reserve each seat under
# its own lock before sending, since the connection can drop mid-delivery.
send_request() {
    local seat=$1 receipt rc=0
    receipt=$receipts/seat-$(jq -nr --arg seat "$seat" '$seat | @uri')
    exec 9>>"$receipt"
    flock 9
    [[ ! -s $receipt ]] || return 0
    echo pending >&9
    "$plugin/bin/team" --run "$run" send "$seat" "$message" --from minder --when-idle || rc=$?
    case $rc in
        1|2) : >"$receipt"; echo "Could not deliver to $seat. Will retry." >&2 ;;
        0) echo sent >&9 ;;
        *) echo "Delivery to $seat uncertain. Waiting for acknowledgement." >&2 ;;
    esac
}
main() {
    local request=$1 plugin=${LANE_PLUGIN:-/opt/lane/plugin} run roster seats seat ready message dsn id receipts
    local waiting=()
    # The same lineup.json as say_to_lead uses. A Postgres run has no agents.json.
    run=$(ls -t "${TEAM_RUNS_ROOT:-$HOME/.local/state/rex-agent-team/mac/runs}"/*/lineup.json)
    run=${run%%$'\n'*}
    run=${run%/*}
    roster=$("$plugin/bin/team" --run "$run" roster --json)
    seats=$(jq -er '.[].tab' <<<"$roster")
    dsn=$(jq -er .store "$run/store.json")
    id=$(jq -er .run "$run/store.json")
    receipts=$run/locks/shutdown-$request
    mkdir -p "$receipts"
    message='Manual shutdown requested. Stop taking or assigning work. Finish the current safe step. Commit and push only if already authorized and all checks and reviews allow it. Verify any push. Preserve blocked or unfinished work. Park each ticket you hold and use board handoff with branch, commit, local edits, tests, blockers and next step. Do not run lane-done. When safe to stop, run: /opt/lane/plugin/bin/team log "$TEAM_SEAT" shutdown-ready '"$request"
    # A failed lead or a busy seat must not delay delivery to the others.
    while IFS= read -r seat; do
        send_request "$seat" </dev/null &
    done <<<"$seats"
    wait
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
