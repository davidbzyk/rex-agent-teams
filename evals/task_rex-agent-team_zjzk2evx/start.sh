#!/bin/sh
set -eu
umask 077
here=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
exec python3 -I "$here/run_team.py" fa5dca5d91c40102746c5083f5f23d76eff21693 "$@"
