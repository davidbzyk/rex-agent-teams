"""team_stop: the Stop hook keeps a seat going only for a PR it can act on now."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
for folder in ("scripts", "hooks"):
    sys.path.insert(0, str(PLUGIN / folder))
import board
import store
import team_stop
from test_board_rules import b, run  # noqa: F401  (run is a fixture)

ORCH = ("--seat", "orchestrator")
THREADS = "2 open review threads"


def commit(wt: Path, name: str) -> str:
    (wt / name).write_text(name)
    git = ["git", "-C", str(wt), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*git, "add", name], check=True)
    subprocess.run([*git, "commit", "-q", "-m", name], check=True)
    return subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def seat(run, tmp_path, monkeypatch):
    """agent2 has T1 in review with PR 7 and 2 open threads. `gh pr view` answers with $PR_HEAD, which
    starts as the commit its worktree is on (a push done); `seat.needs` is what GitHub says it needs."""
    wt = tmp_path / "wt"
    subprocess.run(["git", "init", "-q", str(wt)], check=True)
    head = commit(wt, "a")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "gh").write_text('#!/bin/sh\n[ "$1 $2" = "pr view" ] && echo "$PR_HEAD"\n')
    (bin_ / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("PR_HEAD", head)
    b(run, "add", "guard", "--class", "build", "--worktree", str(wt), *ORCH)
    assert b(run, "take", "T1", "--seat", "agent2") == 0
    assert b(run, "put", "T1", "--pr", "7", "--seat", "agent2") == 0
    state = type("Seat", (), {"wt": wt, "needs": THREADS})
    monkeypatch.setattr(board, "pr_needs", lambda t, cwd: state.needs)
    monkeypatch.setattr(team_stop.holds, "left_running", lambda *a: [])  # it scans the machine's processes
    return state


def log(run, event: str, pr: str | None = "7", who: str = "agent2") -> None:
    with (run / "logbook.md").open("a") as f:
        f.write(store.log_row(datetime.now(), who, pr, event, "x") + "\n")


def stops(run) -> str | None:
    return team_stop.unfinished(run, "agent2")


def test_a_seat_that_sent_its_work_is_not_nagged_until_the_orchestrator_approves(run, seat):
    log(run, "plan sent")
    assert stops(run) is None
    log(run, "diff sent")
    assert stops(run) is None
    log(run, "approved")
    assert "PR 7 (T1) has" in stops(run)  # it can push now


def test_a_send_for_another_ticket_or_by_another_seat_does_not_excuse_the_seat(run, seat):
    log(run, "diff sent", pr="9")
    log(run, "diff sent", who="agent3")
    assert "PR 7 (T1) has" in stops(run)


def test_a_ticket_held_by_the_defect_class_stop_is_not_nagged(run, seat):
    for _ in range(board.FINDINGS_STOP):
        board.change(run, lambda _: [board.event("agent2", "finding", "T1", defect="a design flaw")])
    assert board.fold(board.read_events(run)[0])["T1"]["stop"] == "a design flaw"
    assert stops(run) is None


def test_a_seat_with_a_push_on_its_way_is_not_nagged_and_one_with_nothing_to_push_is(run, seat, monkeypatch):
    commit(seat.wt, "b")  # the worktree is ahead of the PR
    assert stops(run) is None
    monkeypatch.setenv("PR_HEAD", subprocess.run(
        ["git", "-C", str(seat.wt), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip())
    assert "PR 7 (T1) has" in stops(run)  # the push landed: what is left is the seat's


def test_a_seat_is_stopped_once_for_the_same_pr_state_and_again_when_it_changes(run, seat, monkeypatch):
    assert "PR 7 (T1) has" in stops(run)
    assert stops(run) is None  # same PR head, same threads
    seat.needs = "1 open review thread"
    assert "1 open review thread" in stops(run)  # a different thread count
    assert stops(run) is None
    monkeypatch.setenv("PR_HEAD", commit(seat.wt, "b"))
    assert "PR 7 (T1) has" in stops(run)  # a new PR head
    seat.needs = None  # fixed; the same state later is news again
    assert stops(run) is None
    seat.needs = "1 open review thread"
    assert "PR 7 (T1) has" in stops(run)


def test_a_pr_with_only_review_threads_says_to_answer_them_when_the_round_arrives(run, seat):
    got = stops(run)
    assert got.startswith(f"PR 7 (T1) has {THREADS}: answer them when the round message reaches you")
    assert "builder/review-findings step 1" in got and got.endswith("if it has, do it now")


def test_a_pr_that_needs_more_than_threads_keeps_the_plain_text(run, seat):
    seat.needs = f"{THREADS}, failing checks"
    assert stops(run) == f"PR 7 (T1) has {THREADS}, failing checks"


def test_the_hooks_answer_asks_for_a_round_only_when_threads_are_all_it_waits_on(run, seat, monkeypatch, capsys):
    monkeypatch.setattr(team_stop, "check", lambda run, seat, call: None)

    def reason() -> str:
        monkeypatch.setenv("TEAM_RUN", str(run))
        monkeypatch.setenv("TEAM_SEAT", "agent2")
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"session_id": "s1"})))
        capsys.readouterr()
        assert team_stop.main() == 0
        return json.loads(capsys.readouterr().out)["reason"]

    got = reason()
    assert "round message" in got and "Do it now" not in got
    seat.needs = "failing checks"
    assert "Do it now" in reason()  # a new state, and one with something to fix
