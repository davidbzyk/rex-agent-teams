#!/usr/bin/env python3
"""pr_queue: the run's watcher of a repo's PR queue, and the ping that tells the orchestrator.

  pr_queue.py --run RUN_DIR [--repo OWNER/NAME] [--once]

Every minute it reads the repo's open PRs from GitHub in one query. The repo is --repo, else $TEAM_REPO
(OWNER/NAME), else the repo the run was started in. No model runs, and nothing is decided by one:

  1. A PR of the repo's own people (owner, member or collaborator: anyone can open one on a public repo,
     and what reaches the orchestrator instructs it) is clear when GitHub is done with its head: it
     conflicts with its base, or a check failed, or every check has finished and every review bot has
     reviewed the head. A bot that never reviews holds it up for ROUND after the head was committed at
     most, and a repo with no checks for NO_CHECKS. Each clear PR is written to the board's "Clear on
     GitHub" column as a `clear` row: the PR, its head, its state, its open threads, what is left on it,
     and the time. A new row whenever one of the head, the state or the open threads is not the PR's
     last row's, so a push, threads answered or opened again, or a new thread clears it again.
  2. The ping: each `clear` row the orchestrator has not been told, of a PR on one of the run's
     tickets, goes to the ticket's seat in one message, with what the reviewers wrote on each open
     thread, and to the orchestrator as one line (a ticket with no seat: the whole message goes to
     the orchestrator). A `pinged` row with the same key is written once both have gone. One that
     does not go is sent at the next minute. A PR on no ticket of the run is on the board page only.
  3. The release notice: for each workflow in team.toml's `release_workflows`, the latest run on the
     default branch is read. A run seen not completed gets a `release-seen` row; once it has
     completed, the orchestrator is told once and a `release-told` row (keyed by run id) is written.

A read GitHub refuses is asked again at the next minute. One per run; each launcher starts it, and it
ends when the run's workspace is another run's.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import board
import minder
import pg
import team

EVERY = 60  # seconds between reads
NO_CHECKS = 300  # seconds after a push before "no checks" means the repo has none
QUEUE = (  # one line: gh passes it as a field
    "query($owner: String!, $name: String!, $after: String) { repository(owner: $owner, name: $name) {"
    " defaultBranchRef { name target { oid ... on Commit { statusCheckRollup { state } } } }"
    " pullRequests(states: OPEN, first: 50, after: $after) { pageInfo { hasNextPage endCursor }"
    " nodes { number headRefOid mergeable authorAssociation author { __typename }"
    " reviewThreads(last: 100) { totalCount nodes { id isResolved } }"
    " commits(last: 1) { nodes { commit { committedDate statusCheckRollup { state } } } } } } } }"
)


def slug(cwd: str | None) -> str | None:
    """OWNER/NAME of the repo a folder is in (its URL can hold a login), or None."""
    url = board.git(cwd, "remote", "get-url", "origin") if cwd else None
    return "/".join(re.split("[:/]", url.removesuffix(".git"))[-2:]) if url else None


def repo_of(run: Path, given: str | None) -> str:
    """--repo, else $TEAM_REPO, else OWNER/NAME of the folder the run was started in."""
    if given or os.environ.get("TEAM_REPO"):
        repo = str(given or os.environ["TEAM_REPO"])
        if not board.REPO.match(repo):
            raise board.BoardError(f"{repo!r} is not OWNER/NAME")
        return repo
    repo = slug(str(board.roster_file(run).get("dir") or ""))
    if not repo:
        raise board.BoardError("no repo to watch: pass --repo or set TEAM_REPO=OWNER/NAME")
    return repo


def queue() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The default branch and every open PR of $GH_REPO, each with its open threads' ids."""
    prs: list[dict[str, Any]] = []
    after: dict[str, str] = {}
    while True:
        got = (board.gh_graphql(after, None, None, QUEUE).get("data") or {}).get("repository") or {}
        page = got.get("pullRequests") or {}
        prs += page.get("nodes") or []
        info = page.get("pageInfo") or {}
        if not info.get("hasNextPage"):
            break
        after = {"after": info["endCursor"]}
    for pr in prs:  # a stranger's PR is not watched, so its threads are not read past the first page
        t = pr["reviewThreads"]
        pr["open"] = sorted(
            board.open_threads(pr["number"], None) if t["totalCount"] > 100 and minder.insider(pr) else [n["id"] for n in t["nodes"] if not n["isResolved"]]
        )  # fmt: skip
    return got.get("defaultBranchRef") or {}, prs


def clear(pr: dict[str, Any]) -> tuple[str, str] | None:
    """(state, what is left) once GitHub is done with the PR's head; None while it is not."""
    if pr["mergeable"] == "CONFLICTING":
        return "conflict", "it conflicts with its base: rebase it and push"
    tips = pr["commits"]["nodes"]
    checks = board.rollup(tips[0]["commit"]) if tips else "none"
    pushed = minder.since(tips[0]["commit"]["committedDate"]) if tips else NO_CHECKS
    if checks in minder.RED:
        return "failed", f"a check failed: `gh pr checks {pr['number']}` names it"
    if checks in ("PENDING", "EXPECTED") or (checks == "none" and pushed < NO_CHECKS):
        return None
    if pr["mergeable"] == "UNKNOWN":
        return None
    if pushed < minder.ROUND:
        if not minder.reviewed(pr["number"], None):
            return None
        pr["open"] = sorted(board.open_threads(pr["number"], None))  # read after the bots were seen done
    if pr["open"]:
        return "threads", f"{board.plural(len(pr['open']), 'review thread')} open: fix every valid one in one push"
    return "clean", f"no open threads and checks done: run `board ready {pr['number']}`"


def ours(run: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Every event of the run's store (tickets carried from an earlier run are in it), and this run's."""
    run_id = board.store.store_for(run).run_id
    every = board.read_events(run)[0]
    return every, [e for e in every if board.ours(e, run_id)]


def record(run: Path, ref: dict[str, Any], prs: list[dict[str, Any]]) -> None:
    """Step 1: write a row for each PR GitHub is done with, unless its last row says the same."""
    mine = ours(run)[1]
    minder.trunk(run, os.environ["GH_REPO"], ref, mine)
    here = os.environ["GH_REPO"].lower()  # PR numbers repeat across repos, and a run can move
    last = {e["pr"]: e for e in mine if e["op"] == "clear" and e.get("repo") == here}  # each PR's newest row
    for pr in prs:  # a stranger's PR is not watched
        got = clear(pr) if minder.insider(pr) else None
        was = last.get(pr["number"]) or {}
        if not got or (was.get("head"), was.get("state"), was.get("open", [])) == (pr["headRefOid"], got[0], pr["open"]):
            continue
        e = board.event(
            "pr-queue", "clear", board.NO_TICKET, pr=pr["number"], head=pr["headRefOid"], state=got[0],
            open=pr["open"], key=uuid.uuid4().hex, text=f"PR {pr['number']}: {got[1]}", repo=here,
        )  # fmt: skip
        board.change(run, lambda _, e=e: [e])


def lead(run: Path) -> str:
    """The roster's orchestrator tab, read as `team send` reads the roster: a lineup may name it otherwise."""
    try:
        agents = team.run_roster(run).agents
    except (team.TeamError, OSError):
        return "orchestrator"
    return next((a.tab for a in agents if a.role == "orchestrator"), "orchestrator")


def ticket(run: Path, tickets: Any, number: int) -> dict[str, Any] | None:
    """The run's ticket on PR `number` of the watched repo: a ticket in another repo with that number is not it."""
    return board.watched_ticket(tickets, number, os.environ["GH_REPO"], str(board.roster_file(run).get("dir") or ""))


def ping(run: Path, prs: list[dict[str, Any]]) -> None:
    """Step 2: tell the orchestrator each clear row it has not been told about a PR on one of the
    run's tickets. Any other PR is on the board page only: it is not the run's work. Its row is read
    again each minute, so it is told once a ticket names that PR."""
    every, mine = ours(run)
    told = {e.get("key") for e in mine if e["op"] == "pinged"}
    tickets = board.fold(every).values()
    here = os.environ["GH_REPO"].lower()  # a row of another repo waits until that repo is watched again
    for e in [e for e in mine if e["op"] == "clear" and e.get("repo") == here and e.get("key") not in told]:
        t = ticket(run, tickets, e["pr"])
        if not t:
            continue
        who = t["seat"] or t["owner"]
        whose = f"{t['id']}, {who}'s" if who else f"{t['id']}, no seat on it"
        text = f"Clear on GitHub at {e['head'][:10]} ({board.local(e['ts'])}): {e['text']} ({whose})."
        now = next((p for p in prs if p["number"] == e["pr"]), None)
        said = [minder.words(i, None) for i in e.get("open") or [] if now and i in now["open"]]
        full = "\n\n".join([text, *said, *(["Check each against the code before it is acted on."] if said else [])])
        if t["seat"]:  # the round goes to the seat that owns it; the orchestrator gets one line
            line = f"{text} Sent to {t['seat']}. Record the round: board round {t['id']} <cause> \"<line>\"."
            sent = minder.send(run, t["seat"], full, by="pr-queue") and minder.send(run, lead(run), line, by="pr-queue")
        else:
            sent = minder.send(run, lead(run), full, by="pr-queue")
        if sent:
            done = board.event("pr-queue", "pinged", board.NO_TICKET, pr=e["pr"], key=e["key"], text=text)
            board.change(run, lambda _, done=done: [done])


def runs(name: str, branch: str) -> list[dict[str, Any]]:
    """The latest run of workflow `name` on `branch` of $GH_REPO, as `gh run list` gives it."""
    argv = ["gh", "run", "list", "--workflow", name, "--branch", branch, "--limit", "1", "--json", "databaseId,status,conclusion,headSha"]
    try:
        r = subprocess.run(argv, capture_output=True, text=True, check=False, timeout=60)
        if r.returncode:
            raise board.BoardError((r.stderr or r.stdout).strip()[:300])
        return json.loads(r.stdout)
    except (OSError, subprocess.SubprocessError, ValueError, board.BoardError) as e:
        minder.complain(f"pr_queue: cannot read the {name} runs: {e}")
        return []


def releases(run: Path, ref: dict[str, Any]) -> None:
    """Step 3: tell the orchestrator once when a run of a release workflow ends. A run is told only
    after it was seen not completed (a `release-seen` row, so no read holds it in memory), and its
    `release-told` row keeps it from being told twice."""
    names = board.team_settings(run).get("release_workflows") or []
    if not names or not ref.get("name"):
        return
    mine = ours(run)[1]
    seen = {e.get("key") for e in mine if e["op"] == "release-seen"}
    told = {e.get("key") for e in mine if e["op"] == "release-told"}
    for name in names:
        for r in runs(str(name), ref["name"])[:1]:
            key = f"{name}:{r['databaseId']}"
            if r["status"] != "completed":
                if key not in seen:
                    e = board.event("pr-queue", "release-seen", board.NO_TICKET, key=key, text=f"{name} is running")
                    board.change(run, lambda _, e=e: [e])
            elif key in seen and key not in told:
                text = f"{name} on {r['headSha'][:10]} finished: {r['conclusion']}; QA proves the released commit from its log (live-qa)"
                if minder.send(run, lead(run), text, by="pr-queue"):
                    e = board.event("pr-queue", "release-told", board.NO_TICKET, key=key, text=text)
                    board.change(run, lambda _, e=e: [e])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="pr_queue.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run", required=True)
    p.add_argument("--repo", help="OWNER/NAME (default: $TEAM_REPO, else the run's repo)")
    p.add_argument("--once", action="store_true", help="read once and stop")
    args = p.parse_args(argv)
    run = Path(args.run).expanduser().resolve()
    if not run.is_dir():
        print(f"pr_queue: run folder {run} is missing", file=sys.stderr)
        return 2
    (run / "locks").mkdir(exist_ok=True)
    with (run / "locks" / "pr_queue.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print(f"{run.name}: its PR queue is already watched")
            return 0
        while run.is_dir():
            try:
                if board.live_reading(run)[1]:
                    break
                os.environ["GH_REPO"] = repo_of(run, args.repo)  # each read: a routing refresh can move the run
                ref, prs = queue()
                record(run, ref, prs)
                ping(run, prs)
                releases(run, ref)
            except (board.BoardError, pg.PgError, OSError) as e:  # asked again at the next read
                minder.complain(f"pr_queue: {e}")
            if args.once:
                break
            time.sleep(EVERY)
    return 0


if __name__ == "__main__":
    sys.exit(main())
