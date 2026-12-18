#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "$*" in
    --help|-h|'') echo "Use ./start.sh --smoke for the offline collector and verifier checks. Live setup is incomplete."; exit 0 ;;
    --smoke) ;;
    *) echo "Usage: ./start.sh --smoke" >&2; exit 2 ;;
esac

uv run --no-project --python 3.14 python -I restore.py
docker image inspect ge-verifier:0.4.7 >/dev/null || {
    echo 'Install the Standard Environments ge-verifier:0.4.7 image first.' >&2
    exit 1
}
hub=$(docker build -q task/environment)
verifier=$(docker build -q task/tests)
run_isolated() {
    docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
        --tmpfs /tmp --tmpfs /logs --tmpfs /workspace -v "$PWD/smoke:/smoke:ro" \
        -e PYTHONDONTWRITEBYTECODE=1 -e HOME=/tmp "$@"
}
run_isolated --user agent --entrypoint sh "$hub" -ec '
    test -x /opt/plugin/bin/team
    test ! -r /opt/grading/collect.py
    for cli in git python3 jq rg tmux node npm unzip zstd; do command -v "$cli" >/dev/null; done
'
run_isolated --tmpfs /run/rex-observer --entrypoint python3 "$hub" -I /smoke/observer.py
run_isolated -e LITELLM_LOCAL_MODEL_COST_MAP=True -e REWARDKIT_JUDGE=claude-code \
    -v "$PWD/task/environment/collect.py:/collector.py:ro" \
    --entrypoint sh "$verifier" -ec '
    cd /tmp
    mkdir -p task/environment
    cp /collector.py task/environment/collect.py
    cp -R /tests task/tests
    cp /smoke/*.py .
    python challenge.py
    # Only change the temporary copy. No judge or agent credentials are supplied.
    rm -r task/tests/rubric/quality
    rm task/tests/rubric/reward.toml
    for case_id in full damaged empty; do
        mkdir -p /logs/verifier /logs/artifacts
        if [ "$case_id" != empty ]; then cp /tmp/$case_id/*.json /logs/artifacts; fi
        ge-rewardkit /tmp/task/tests/rubric --workspace /workspace
        python verify.py "$case_id"
        mv /logs/artifacts /tmp/artifacts-$case_id
        mv /logs/verifier /tmp/verifier-$case_id
    done
'
echo "Offline smoke passed. No team or LLM judge ran."
