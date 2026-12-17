#!/bin/sh
set -eu
umask 077
here=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
python=python3
# The system Python on macOS may lack tomllib. Setup installs a pinned interpreter.
if [ -x "$here/.eval-venv/bin/python" ] && [ "${1:-}" != "--setup" ]; then
    python="$here/.eval-venv/bin/python"
fi
exec "$python" -I "$here/run_team.py" af919c62844ed8653df6fa748003dbfa313aa3e0 "$@"
