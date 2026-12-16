#!/bin/sh
set -eu
umask 077
here=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
exec python3 -I "$here/run_team.py" f720f17909e1a79352c0a99194c6fa208e6e9b5e "$@"
