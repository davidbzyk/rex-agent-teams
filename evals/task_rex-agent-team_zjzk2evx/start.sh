#!/bin/sh
set -eu
umask 077
here=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
exec harbor run -p "$here/task" -o "$here/jobs" -e team_harness.harbor:TeamEnvironment -a team_harness.harbor:TeamAgent "$@"
