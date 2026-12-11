#!/usr/bin/env python3
"""minder: the script that tells seats what the run's helpers found, so that no seat watches for it.

  minder.py --run RUN_DIR [--once]

Every minute it tells a seat each mistake the second AI (checker.py) called out and could not tell it,
and sends each message `team send` held for a seat whose open prompt is gone (a busy seat is no longer
held, except Pi: the others queue what is typed to them, and messages an earlier version held for one are sent too). Every ten
minutes it tells the orchestrator about a server a seat left running, until it is down, and sends it
one line of counts when any is above zero: free seats while the board holds a ticket they may take,
taken tickets gone quiet, and messages held over ten minutes. The orchestrator otherwise learns a
seat is free only from a message, and those were lost (2026-12-09: 2h27m with no assignment).
No model runs. The run's PRs are hooks/pr_queue.py's, which uses the GitHub helpers here (`reviewed`,
`words`, `trunk`). One minder per run; each launcher starts it, and it ends when the run's workspace is
another run's.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board
import holds
import pg
import team

EVERY = 60  # seconds between reads
NAG = 600  # seconds between messages about a server left running, and between counts
LATE = 600  # seconds a held message waits before it is counted: one waited 4h12m (2026-12-09)
# seconds a message held for the orchestrator waits before it is counted: reports to it were held 5 to 40
# minutes and one was lost (2026-12-11)
LATE_ORCHESTRATOR = 180
ROUND = 1200 # seconds to wait for the bots still reviewing: one hung for 76 minutes (2026-12-07)
RED = ("FAILURE", "ERROR")

WROTE = "... on Comment { body authorAssociation author { __typename login } }"
WORDS = (
    "query($id: ID!, $after: String) { node(id: $id) { ... on PullRequestReviewThread { path line"
    f" comments(first: 100, after: $after) {{ nodes {{ url {WROTE} }} pageInfo {{ hasNextPage endCursor }} }} }}"
    f" ... on IssueComment {{ url }} ... on PullRequestReview {{ url }} {WROTE} }} }}"
)


def insider(c: dict[str, Any]) -> bool:
    """Whether a person of the repo wrote comment `c`."""
    return (c.get("author") or {}).get("__typename") == "User" and c.get("authorAssociation") in (
        "OWNER", "MEMBER", "COLLABORATOR",
    )  # fmt: skip


def pushes(login: str, cwd: str | None) -> bool:
    """Whether `login` may push to the repo gh is asked in (admin, maintain or write): a member or
    collaborator can be read-only. False when GitHub does not say."""
    argv = ["gh", "api", f"repos/{{owner}}/{{repo}}/collaborators/{login}/permission"]
    try:
        r = subprocess.run(argv, capture_output=True, text=True, check=False, cwd=cwd, timeout=60)
        got = json.loads(r.stdout) if r.returncode == 0 else {}
    except (OSError, subprocess.SubprocessError, ValueError):
        return False
    if not isinstance(got, dict):
        return False
    return got.get("permission") in ("admin", "write") or got.get("role_name") in ("admin", "maintain", "write")


def since(when: str) -> float:
    """How many seconds ago `when` was."""
    return (datetime.now(UTC) - datetime.fromisoformat(when)).total_seconds()


def reviewed(number: int, cwd: str) -> bool:
    """Whether every review bot has finished at PR `number`'s head."""
    _, p, _ = board.whole_pr(number, cwd, None)
    return not board.unreviewed(p, lambda oid: board.commit_suites(oid, cwd, None))[0]


def words(key: str, cwd: str) -> str:
    """What the reviewers wrote in thread or comment `key`. A bot has to be installed on the repo."""
    n = (board.gh_graphql({"id": key}, cwd, None, WORDS).get("data") or {}).get("node") or {}
    said = n["comments"]["nodes"] if "comments" in n else [n]
    page = n.get("comments") or {}
    while (page.get("pageInfo") or {}).get("hasNextPage"):  # every comment of the thread, the finding first
        more = {"id": key, "after": page["pageInfo"]["endCursor"]}
        page = ((board.gh_graphql(more, cwd, None, WORDS).get("data") or {}).get("node") or {}).get("comments") or {}
        said += page.get("nodes") or []
    out = [f"{n['path']}:{n.get('line') or '?'}"] if n.get("path") else []
    may: dict[str, bool] = {}  # login -> whether it pushes, asked once here
    for c in said:
        who = c.get("author") or {}
        login = str(who.get("login"))
        if insider(c) and login not in may:
            may[login] = pushes(login, cwd)
        known = who.get("__typename") == "Bot" or (insider(c) and may[login])
        body = str(c.get("body")) if known else "(not a person of this repo: leave it, and tell the orchestrator)"
        out += [f"{who.get('login')}: {body}", str(c.get("url"))]
    return "\n".join(out)


def send(run: Path, seat: str, text: str, by: str = "minder") -> bool:
    """Message a seat; whether it went. One that was not seen to land went."""
    script = Path(__file__).resolve().parent / "team.py"
    argv = [sys.executable, str(script), "--run", str(run), "send", seat, "-", "--from", by]
    r = subprocess.run(argv, input=text, capture_output=True, text=True, check=False)
    if r.returncode:
        complain(f"{seat}: {(r.stderr or r.stdout).strip()}")
    return r.returncode in (0, team.UNSEEN, team.UNLOGGED)


def record(run: Path, op: str, text: str, **fields: Any) -> None:
    e = board.event("minder", op, board.NO_TICKET, text=text, **fields)
    board.change(run, lambda _: [e])


def tell(run: Path) -> None:
    """Tell each seat the mistakes the second AI called out that it has not heard of. The checks and
    the watcher both do, one at a time."""
    (run / "locks").mkdir(exist_ok=True)
    with (run / "locks" / "tell.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        events, seats = board.read_events(run)[0], board.roster(run)
        called = board.mistakes(run, events)
        for m in called:
            seat = str(m["for_seat"])
            if seat not in seats:
                continue
            again = f" You have now done this {m['times']} times." if m["times"] > 1 else ""
            text = (
                f"WARNING, mistake {m['n']} ({m['kind']}): {m['what']} The line: {m['quote']!r}. {m.get('proof', '')}{again}"
                f" Do this now: {m['fix']} It is in red on the board until you answer:"
                f' `board answer {m["n"]} "<what you did, or why this is wrong>"`.'
            )
            lead = f"{seat} made the same mistake {m['times']} times ({m['kind']}, mistake {m['n']}): {m['what']}"
            lead += f' Look at it: `board hold {seat} "<why>"` stops it, `board wrong {m["n"]} "<why>"` strikes a wrong call.'
            due = [] if m["told"] else [(seat, text)]
            due += [("orchestrator", lead)] if again and not m["lead"] and seat != "orchestrator" else []
            for to, text in due:
                if send(run, to, " ".join(text.split()), "checker"):
                    record(run, "told", f"told mistake {m['n']}", n=m["n"], for_seat=to)


def complain(text: str) -> None:
    print(f"{datetime.now(UTC):%H:%M:%S} minder: {text}", file=sys.stderr, flush=True)


def trunk(run: Path, repo: str, ref: dict[str, Any], events: list[dict[str, Any]]) -> None:
    """Report when a repo's default branch breaks, and record that and when it passes again. Checks
    still running say nothing."""
    state = board.rollup(ref.get("target"))
    if state not in (*RED, "SUCCESS"):
        return
    was = [e for e in events if e["op"] == "trunk" and e.get("repo") == repo]
    red = state in RED
    if red == bool(was and was[-1].get("red")):
        return
    text = f"{ref['name']} {'is failing its checks' if red else 'passes its checks again'} at {ref['target']['oid'][:8]}"
    if not red or send(run, "orchestrator", f"{text}. Find which merge broke it, and give the fix to a seat."):
        record(run, "trunk", text, repo=repo, red=red)


def nag(run: Path) -> None:
    """Tell the orchestrator about each server a seat left running, and end the hold once it is down."""
    events = board.read_events(run)[0]
    tickets = board.fold(events)
    for seat, rules in board.holds_now(run, events).items():
        t = tickets.get(str((rules.get("running") or {}).get("about")))
        if t is None:
            continue
        up = holds.left_running(t["worktree"], seat, run) if board.workdir(t) else []
        if not up:
            board.rule(run, seat, "running", None)
        else:
            send(run, "orchestrator", f"{seat} still has this running in {t['worktree']}: {', '.join(up)}. Have it stopped.")


def deliver(run: Path) -> None:
    """Send each held message whose seat no longer has an open prompt, busy or idle; a refused one stays held."""
    script = Path(__file__).resolve().parent / "team.py"
    for path in sorted((run / team.WHEN_IDLE).glob("*/*.json")):
        try:
            m = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        argv = [sys.executable, str(script), "--run", str(run), "send", m["to"], "-", "--from", m["from"], "--held"]
        argv += [*(["--log", m["log"]] if m.get("log") is not None else []), *(["--pr", m["pr"]] if m.get("pr") else [])]
        r = subprocess.run(argv, input=m["text"], capture_output=True, text=True, check=False)
        if r.returncode in (0, team.UNSEEN, team.UNLOGGED):  # it went: never send it twice
            path.unlink(missing_ok=True)
        elif r.returncode != 1:  # 1: the seat still has a prompt open; asked again at the next read
            complain(f"{m['to']}: {(r.stderr or r.stdout).strip()}")


def assignable(run: Path, seat: str, tickets: dict[str, dict[str, Any]]) -> bool:
    """Whether `team assign` would give free `seat` a ticket now: one it may take, and no PR first.
    It only reads: a seat is held or released by its own take or assign, never by this count."""
    t = board.first_free(run, seat, tickets)
    if t is None:
        return False
    try:
        board.before_take(run, seat, t, hold=False)
    except board.Refused:
        return False
    return True


def ready(run: Path) -> set[str]:
    """The seats whose pane `team assign` would type into now: not missing, busy or blocked.
    None of them when the panes cannot be read, as assign could not reach them either."""
    try:
        roster = team.run_roster(run)
        tmux = team.terminal(roster)
        return {a.tab for a in roster.agents if team.pane_state(tmux, a) not in ("missing", "busy", "blocked")}
    except (team.TeamError, OSError):
        return set()


def counts(run: Path, idle: dict[str, list[str]] | None = None) -> str:
    """The orchestrator's line of counts, or "" when every count is zero. `idle` is what `unplaced`
    gives, when the caller has it already."""
    events, seats = board.read_events(run)[0], board.roster(run)
    tickets, at = board.fold(events), datetime.now(UTC)
    holding = {t["seat"] for t in tickets.values() if t["state"] == "taken"}
    free = [
        s for s, r in seats.items()
        if r.get("role") != "orchestrator" and s not in holding and assignable(run, s, tickets)
    ]  # fmt: skip
    if free:  # read the panes once, and only when a seat could be named
        typable = ready(run)
        free = [s for s in free if s in typable]
    quiet = [f"{t['id']} ({t['seat']})" for t in tickets.values() if board.quiet(t, at)]
    held: dict[bool, set[str]] = {False: set(), True: set()}  # for a seat, for the orchestrator: late ones
    for p in (run / team.WHEN_IDLE).glob("*/*.json"):
        to = p.parent.name == "orchestrator"
        if time.time() - p.stat().st_mtime >= (LATE_ORCHESTRATOR if to else LATE):
            held[to].add(p.parent.name)
    idle = unplaced(run) if idle is None else idle
    parts = [
        f"{len(free)} free seat(s) with a ticket they may take: {', '.join(free)}; assign them" if free else "",
        *(
            f"{', '.join(names)} ({rung}): nothing at their rung: write a ticket for them or clear them"
            for rung, names in idle.items()
        ),
        f"{len(quiet)} taken ticket(s) quiet for {board.quiet_min():g}+ minutes: {', '.join(quiet)}; ask what they wait on"
        if quiet else "",
        f"messages held over {LATE // 60} minutes for {', '.join(sorted(held[False]))}: check those seats" if held[False] else "",
        f"messages held over {LATE_ORCHESTRATOR // 60} minutes for the orchestrator: read its pane" if held[True] else "",
    ]  # fmt: skip
    return "; ".join(p for p in parts if p)


def unplaced(run: Path) -> dict[str, list[str]]:
    """rung -> the idle seats on it that no ready ticket fits and that were not yet told so: no ticket
    held, none in review, a pane that takes typing, and nothing `first_free` would give them. Only reads;
    `told-idle` is recorded once the line is sent."""
    events, seats = board.read_events(run)[0], board.roster(run)
    tickets = board.fold(events)
    busy = {t["seat"] for t in tickets.values() if t["state"] == "taken"} | set(board.in_review(tickets))
    told = {e.get("for_seat") for e in events if e["op"] == "told-idle" and board.ours(e, board.store.store_for(run).run_id)}
    named = {
        s: rung
        for s, r in seats.items()
        if r.get("role") != "orchestrator" and s not in busy and s not in told
        and (rung := board.seat_rung(run, s)) and board.first_free(run, s, tickets) is None
    }  # fmt: skip
    typable = ready(run) if named else set()  # the panes are read only when a seat could be named
    out: dict[str, list[str]] = {}
    for s in sorted(named):
        if s in typable:
            out.setdefault(named[s], []).append(s)
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="minder.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--run", required=True)
    p.add_argument("--once", action="store_true", help="read once and stop")
    args = p.parse_args(argv)
    run = Path(args.run).expanduser().resolve()
    if not run.is_dir():
        print(f"minder: run folder {run} is missing", file=sys.stderr)
        return 2
    os.environ.pop("GH_REPO", None)  # gh would read that repo's PRs, whichever folder it is asked in
    (run / "locks").mkdir(exist_ok=True)
    with (run / "locks" / "minder.lock").open("a") as lock:
        for _ in range(10):  # team.py's minded() holds it for a moment: wait that out
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                time.sleep(0.02)
        else:
            print(f"{run.name}: already minded")
            return 0
        nagged = time.monotonic()
        while run.is_dir():
            try:
                if board.live_reading(run)[1]:
                    break
                tell(run)
                deliver(run)
                if time.monotonic() - nagged >= NAG:
                    nag(run)
                    idle = unplaced(run)
                    line = counts(run, idle)
                    if line and send(run, "orchestrator", f"Minder counts: {line}."):
                        for seat in (s for names in idle.values() for s in names):
                            record(run, "told-idle", f"told the orchestrator {seat} has nothing at its rung", for_seat=seat)
                    nagged = time.monotonic()
            except (board.BoardError, pg.PgError, OSError) as e:  # asked again at the next read
                complain(str(e))
            if args.once:
                break
            time.sleep(EVERY)
    return 0


if __name__ == "__main__":
    sys.exit(main())
