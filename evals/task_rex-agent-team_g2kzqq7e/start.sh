#!/bin/sh
set -eu
umask 077
here=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
python=python3
if [ ! -L "$here/.eval-venv" ] && [ -x "$here/.eval-venv/bin/python" ] && [ "${1:-}" != "--setup" ]; then
    python="$here/.eval-venv/bin/python"
fi
"$python" -I "$here/restore.py"
if [ "${1:-}" = --smoke ]; then
    service=${TRACE_TO_SKILL_TEAM_RUNTIME:?Set the trusted operator service directory as described in README.md}
    "$python" -I -c 'import hashlib, pathlib, sys
service = pathlib.Path(sys.argv[1])
if not (service.is_absolute() and not service.is_symlink() and (service / "operator.json").is_file() and
        hashlib.sha256((service / "contract.md").read_bytes()).hexdigest() == sys.argv[2]):
    raise SystemExit("Choose a matching trusted operator installation.")' "$service" 1e2f204c5a3fdd42a6bc2395a1d5341ac0b89c8fae9d8b683cc23e14006b73b6
    exec "$python" -I "$service/rehearse.py" "$here/task" "$(dirname "$service")" "$here/controls" --push-control 4012
fi
exec "$python" -I "$here/run_team.py" ead3b14d252ae6132a970b010c0980961ab78255 "$@"
