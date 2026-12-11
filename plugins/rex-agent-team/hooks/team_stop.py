#!/usr/bin/env python3
"""team_stop: the agent-team plugin's hook for a seat about to end its turn.

It starts the second AI on what the seat just did (scripts/checker.py), which the seat does not wait
for. And it keeps the seat going, once a turn, while its open PR needs work, a server it started for
a ticket in review still runs, or it has not answered a mistake. A held seat may always stop.
A PR the seat cannot act on yet does not count: it waits on the orchestrator's ruling or round, a push
is running, or nothing changed since this hook last stopped the seat for that PR.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any

import calls
import board
import holds
import pg
import store
from team_after import check

# seconds the PR reads may take: a gh read waits up to 60, and every CLI gives this hook 30 in all
LIMIT = 20
WAITS = ("plan sent", "diff sent")  # the seat sent its work to the orchestrator and waits
THREADS_ONLY = re.compile(r"\d+ open review threads?")
ROUND = "; if it has, do it now"  # ends the text for a PR that has only review threads to answer


class Late(Exception):
    """GitHub was too slow to answer inside the hook's time."""


def late(*_: object) -> None:
    raise Late


def waiting(run: Path, seat: str, t: dict[str, Any]) -> bool:
    """Whether the seat's newest `plan sent`, `diff sent` or `approved` row for ticket `t` is a send,
    so it waits on the orchestrator. A row that names another PR or spec is another ticket's."""
    for row in reversed(store.store_for(run).log_rows(0)):
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        who, _, pr = (cells[1] if len(cells) > 1 else "").partition(" · PR ")
        if who != seat or len(cells) < 3 or cells[2] not in (*WAITS, "approved"):
            continue
        if pr and pr not in (str(t["pr"]), str(t["spec"])):
            continue
        return cells[2] in WAITS
    return False


def pr_head(run: Path, t: dict[str, Any]) -> str | None:
    """The commit GitHub has as the head of ticket `t`'s PR, or None when it cannot be read. Read
    where board.pr_checked reads: its worktree's repo, else the one the run's seats started in."""
    home = str(board.roster_file(run).get("dir") or "")
    cwd = board.workdir(t) or (home if home and Path(home).is_dir() else None)
    if cwd is None and not os.environ.get("GH_REPO"):
        return None
    env = {k: v for k, v in os.environ.items() if k != "GH_REPO" or not cwd}  # gh reads it before cwd
    argv = ["gh", "pr", "view", str(t["pr"]), "--json", "headRefOid", "-q", ".headRefOid"]
    try:
        r = subprocess.run(argv, capture_output=True, text=True, check=False, cwd=cwd, env=env, timeout=LIMIT)
    except (OSError, subprocess.SubprocessError):
        return None
    return (r.stdout.strip() or None) if r.returncode == 0 else None


def pushing(t: dict[str, Any], head: str | None) -> bool:
    """Whether ticket `t`'s worktree is on a commit other than the PR's head: a push is running or
    about to."""
    wt = board.workdir(t)
    here = board.git(wt, "rev-parse", "HEAD") if wt else None
    return bool(here and head and here != head)


def unfinished(run: Path, seat: str) -> str | None:
    """What `seat` still has to do before it stops; None when it may."""
    events = board.read_events(run)[0]
    if seat in board.holds_now(run, events):
        return None
    todo = [
        f'mistake {m["n"]} has no answer ({m["what"]} {m["fix"]} Then `board answer {m["n"]} "<what you did>"`)'
        for m in board.mistakes(run, events)
        if m["for_seat"] == seat and m["told"] and not m["answer"]
    ]
    seen_file = run / "stop-hook" / f"{seat}.json"  # per ticket, the [PR head, needs] it last stopped the seat on
    try:
        seen = json.loads(seen_file.read_text())
    except (OSError, ValueError):
        seen = {}
    now: dict[str, Any] = {}
    for t in board.fold(events).values():
        if (t["seat"] or t["owner"]) != seat or t["state"] not in ("taken", "review"):
            continue
        if t["pr"] and board.unmerged(t) and not t["stop"] and not waiting(run, seat, t):
            if needs := board.pr_checked(run, t):
                head = pr_head(run, t)
                if pushing(t, head):
                    if t["id"] in seen:
                        now[t["id"]] = seen[t["id"]]
                else:
                    now[t["id"]] = [head, needs]
                    if seen.get(t["id"]) != now[t["id"]]:  # else it stopped the seat on exactly this already
                        if THREADS_ONLY.fullmatch(needs):
                            needs += f": answer them when the round message reaches you (builder/review-findings step 1){ROUND}"
                        todo.append(f"PR {t['pr']} ({t['id']}) has {needs}")
        up = holds.left_running(t["worktree"], seat, run) if t["state"] == "review" and board.workdir(t) else []
        if up:
            todo.append(f"still running in {t['worktree']}: {', '.join(up)}")
    if now != seen:
        try:
            seen_file.parent.mkdir(exist_ok=True)
            store.write_atomic(seen_file, json.dumps(now))
        except OSError:  # the seat may then be asked once more for the same PR
            pass
    return "; ".join(todo) or None


def main() -> int:
    call = calls.read()
    run, seat = os.environ.get("TEAM_RUN"), os.environ.get("TEAM_SEAT")
    if call is None or not run or not seat:
        return 0
    os.environ.setdefault("BOARD_LOCK_WAIT", "10")  # inside the hook's own time limit
    check(Path(run), seat, call)
    if call.again or seat == "orchestrator":
        return 0
    signal.signal(signal.SIGALRM, late)
    signal.setitimer(signal.ITIMER_REAL, LIMIT)
    try:
        todo = unfinished(Path(run), seat)
    except (board.BoardError, pg.PgError, OSError, ValueError, Late):  # the board or GitHub cannot be read
        return 0
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    if not todo:
        return 0
    do_now = "" if todo.endswith(ROUND) and "; " not in todo.removesuffix(ROUND) else " Do it now."
    return calls.keep_going(call, f"Not finished: {todo}.{do_now} If you are waiting for an answer, say whose, and stop.")


if __name__ == "__main__":
    sys.exit(main())
