#!/bin/sh
set -eu
umask 077
here=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
exec python3 -I "$here/run_team.py" 4d2749bd9254b0a3235a639fe146ea4b620df5b4 "$@"
