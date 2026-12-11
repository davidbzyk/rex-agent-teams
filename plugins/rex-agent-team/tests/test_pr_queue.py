"""pr_queue's rows: a new one whenever a PR's head, state or open threads change, none when nothing did."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
for folder in ("scripts", "hooks"):
    sys.path.insert(0, str(PLUGIN / folder))

import pr_queue


def rows(monkeypatch, tmp_path, reads):
    """The rows written by one record() per read: (head, state, open thread ids) as GitHub showed them."""
    log: list[dict] = []
    monkeypatch.setenv("GH_REPO", "o/r")
    monkeypatch.setattr(pr_queue, "ours", lambda run: (log, log))
    monkeypatch.setattr(pr_queue.minder, "trunk", lambda *a: None)
    monkeypatch.setattr(pr_queue.minder, "insider", lambda pr: True)
    monkeypatch.setattr(pr_queue, "clear", lambda pr: (pr["state"], "left"))
    monkeypatch.setattr(pr_queue.board, "change", lambda run, fn: log.extend(fn(None)))
    for head, state, open_ids in reads:
        pr = {"number": 7, "headRefOid": head, "state": state, "open": open_ids}
        pr_queue.record(tmp_path, {}, [pr])
    return [
        (e["head"], e["state"], e.get("open", [])) for e in log
    ]  # an empty field is not written


def test_a_thread_reopened_at_one_head_is_a_new_row(monkeypatch, tmp_path):
    reads = [("a", "threads", ["t1"]), ("a", "clean", []), ("a", "threads", ["t1"])]
    assert rows(monkeypatch, tmp_path, reads) == reads


def test_a_new_thread_at_one_head_is_a_new_row(monkeypatch, tmp_path):
    reads = [("a", "threads", ["t1"]), ("a", "threads", ["t1", "t2"])]
    assert rows(monkeypatch, tmp_path, reads) == reads


def test_a_push_is_a_new_row(monkeypatch, tmp_path):
    reads = [("a", "threads", ["t1"]), ("b", "threads", ["t1"])]
    assert rows(monkeypatch, tmp_path, reads) == reads


def test_a_state_change_with_the_same_threads_is_a_new_row(monkeypatch, tmp_path):
    reads = [("a", "threads", ["t1"]), ("a", "failed", ["t1"])]
    assert rows(monkeypatch, tmp_path, reads) == reads


def test_a_read_that_changes_nothing_writes_no_row(monkeypatch, tmp_path):
    assert rows(monkeypatch, tmp_path, [("a", "threads", ["t1"])] * 2) == [
        ("a", "threads", ["t1"])
    ]


def match(monkeypatch, tickets, repos):
    """The ticket ticket() picks for PR 7 of o/r, with each folder's repo as given and the run in /home."""
    monkeypatch.setenv("GH_REPO", "o/r")
    monkeypatch.setattr(pr_queue.board, "roster_file", lambda run: {"dir": "/home"})
    monkeypatch.setattr(
        pr_queue.board,
        "workdir",
        lambda t: t["worktree"] if t["worktree"] in repos else None,
    )
    monkeypatch.setattr(pr_queue.board, "remotes", lambda cwd: frozenset([repos[cwd]] if cwd in repos else []))
    t = pr_queue.ticket(Path("run"), tickets, 7)
    return t and t["id"]


def test_a_ticket_in_another_repo_with_the_same_pr_number_is_not_it(monkeypatch):
    tickets = [
        {"id": "A", "pr": 7, "worktree": "/a"},
        {"id": "B", "pr": 7, "worktree": "/b"},
    ]
    assert match(monkeypatch, tickets, {"/a": "o/other", "/b": "o/r"}) == "B"
    assert match(monkeypatch, tickets[:1], {"/a": "o/other"}) is None


def test_a_ticket_whose_worktree_is_gone_is_not_matched_through_the_run_folder(
    monkeypatch,
):
    assert (
        match(
            monkeypatch, [{"id": "A", "pr": 7, "worktree": "/gone"}], {"/home": "o/r"}
        )
        is None
    )


def test_a_ticket_with_no_worktree_is_matched_through_the_run_folder(monkeypatch):
    assert (
        match(monkeypatch, [{"id": "A", "pr": 7, "worktree": None}], {"/home": "o/r"})
        == "A"
    )


def test_a_ticket_in_a_fork_of_the_watched_repo_is_matched_through_its_upstream(monkeypatch, tmp_path):
    wt = tmp_path / "wt"  # the seat's worktree: its origin is a fork, the watched repo its upstream
    subprocess.run(["git", "init", "-q", str(wt)], check=True)
    for remote, repo in (("origin", "me/r"), ("upstream", "o/r")):
        subprocess.run(["git", "-C", str(wt), "remote", "add", remote, f"git@github.com:{repo}.git"], check=True)
    monkeypatch.setenv("GH_REPO", "o/r")
    monkeypatch.setattr(pr_queue.board, "roster_file", lambda run: {"dir": str(tmp_path)})
    t = {"id": "A", "pr": 7, "worktree": str(wt)}
    assert pr_queue.ticket(Path("run"), [t], 7) is t
    monkeypatch.setenv("GH_REPO", "o/other")
    assert pr_queue.ticket(Path("run"), [t], 7) is None


def test_the_watched_repo_is_read_again_at_each_read(monkeypatch, tmp_path):
    dirs, seen, said = ["", "/a", "/b"], [], []  # the run's folder at each read, as a routing refresh moves it
    monkeypatch.delenv("TEAM_REPO", raising=False)
    monkeypatch.setenv("GH_REPO", "o/before")
    monkeypatch.setattr(pr_queue, "EVERY", 0)
    monkeypatch.setattr(pr_queue.board, "live_reading", lambda run: (None, not dirs))
    monkeypatch.setattr(pr_queue.board, "roster_file", lambda run: {"dir": dirs.pop(0)})
    monkeypatch.setattr(pr_queue, "slug", lambda cwd: {"/a": "o/a", "/b": "o/b"}.get(cwd))
    monkeypatch.setattr(pr_queue, "queue", lambda: seen.append(pr_queue.os.environ["GH_REPO"]) or ({}, []))
    monkeypatch.setattr(pr_queue, "record", lambda *a: None)
    monkeypatch.setattr(pr_queue, "ping", lambda *a: None)
    monkeypatch.setattr(pr_queue.minder, "complain", said.append)
    assert pr_queue.main(["--run", str(tmp_path)]) == 0
    assert seen == ["o/a", "o/b"] and len(said) == 1 and "no repo to watch" in said[0]


def test_a_row_belongs_to_the_repo_it_was_read_in(monkeypatch, tmp_path):
    log, sent = [], []
    monkeypatch.setattr(pr_queue, "ours", lambda run: (log, log))
    monkeypatch.setattr(pr_queue.minder, "trunk", lambda *a: None)
    monkeypatch.setattr(pr_queue.minder, "insider", lambda pr: True)
    monkeypatch.setattr(pr_queue, "clear", lambda pr: ("clean", "left"))
    monkeypatch.setattr(pr_queue.board, "change", lambda run, fn: log.extend(fn(None)))
    monkeypatch.setattr(pr_queue, "ticket", lambda run, tickets, number: {"id": "T1", "seat": "agent1", "owner": None})
    monkeypatch.setattr(pr_queue, "lead", lambda run: "orchestrator")
    monkeypatch.setattr(pr_queue.minder, "send", lambda run, to, text, by: sent.append(text) and False)  # never lands
    pr = {"number": 7, "headRefOid": "a", "state": "OPEN", "open": []}
    monkeypatch.setenv("GH_REPO", "o/Old")
    pr_queue.record(tmp_path, {}, [pr])
    monkeypatch.setenv("GH_REPO", "o/new")  # a routing refresh moved the run
    pr_queue.record(tmp_path, {}, [pr])  # the same number, head and state in another repo is news
    pr_queue.ping(tmp_path, [pr])
    assert [e["repo"] for e in log if e["op"] == "clear"] == ["o/old", "o/new"]
    assert len(sent) == 1  # the old repo's row waits for that repo, and is not told as this one's


def test_only_a_pr_on_one_of_the_runs_tickets_is_pinged(monkeypatch, tmp_path):
    log, sent = [], []
    monkeypatch.setenv("GH_REPO", "o/r")
    monkeypatch.setattr(pr_queue, "ours", lambda run: (log, log))
    monkeypatch.setattr(pr_queue.minder, "trunk", lambda *a: None)
    monkeypatch.setattr(pr_queue.minder, "insider", lambda pr: True)
    monkeypatch.setattr(pr_queue, "clear", lambda pr: ("clean", "left"))
    monkeypatch.setattr(pr_queue.board, "change", lambda run, fn: log.extend(fn(None)))
    mine = {"id": "T1", "seat": "agent1", "owner": "agent1"}
    monkeypatch.setattr(pr_queue, "ticket", lambda run, tickets, number: mine if number == 7 else None)
    monkeypatch.setattr(pr_queue, "lead", lambda run: "orchestrator")
    monkeypatch.setattr(pr_queue.minder, "send", lambda run, to, text, by: sent.append(text) or True)
    prs = [{"number": n, "headRefOid": "a", "state": "OPEN", "open": []} for n in (7, 8)]
    pr_queue.record(tmp_path, {}, prs)
    pr_queue.ping(tmp_path, prs)
    pr_queue.ping(tmp_path, prs)  # a minute later: still nothing for PR 8
    assert [e["pr"] for e in log if e["op"] == "clear"] == [7, 8]  # both on the board page
    assert len(sent) == 2 and all("PR 7" in s for s in sent) and "T1, agent1's" in sent[0]  # the seat's, then the orchestrator's line
    assert [e["pr"] for e in log if e["op"] == "pinged"] == [7]


def ping_once(monkeypatch, tmp_path, ticket, sends_land=True):
    """What ping() sends, as (to, text), for one clear PR 7 on `ticket`; the orchestrator's tab is `orchestrator`."""
    log, sent = [], []
    monkeypatch.setenv("GH_REPO", "o/r")
    monkeypatch.setattr(pr_queue, "ours", lambda run: (log, log))
    monkeypatch.setattr(pr_queue.minder, "trunk", lambda *a: None)
    monkeypatch.setattr(pr_queue.minder, "insider", lambda pr: True)
    monkeypatch.setattr(pr_queue, "clear", lambda pr: ("clean", "left"))
    monkeypatch.setattr(pr_queue.board, "change", lambda run, fn: log.extend(fn(None)))
    monkeypatch.setattr(pr_queue, "ticket", lambda run, tickets, number: ticket)
    monkeypatch.setattr(pr_queue, "lead", lambda run: "orchestrator")
    monkeypatch.setattr(pr_queue.minder, "send", lambda run, to, text, by: sent.append((to, text)) or sends_land)
    pr = {"number": 7, "headRefOid": "a", "state": "OPEN", "open": []}
    pr_queue.record(tmp_path, {}, [pr])
    pr_queue.ping(tmp_path, [pr])
    return sent, [e for e in log if e["op"] == "pinged"]


def test_a_clear_pr_on_a_ticket_with_a_seat_goes_to_the_seat_and_one_line_to_the_orchestrator(monkeypatch, tmp_path):
    sent, pinged = ping_once(monkeypatch, tmp_path, {"id": "T1", "seat": "agent1", "owner": "agent1"})
    assert [to for to, _ in sent] == ["agent1", "orchestrator"]
    seat_text, lead_text = sent[0][1], sent[1][1]
    assert "PR 7" in seat_text and "Sent to" not in seat_text
    assert "PR 7" in lead_text and "Sent to agent1. Record the round: board round T1 <cause>" in lead_text
    assert "\n" not in lead_text and len(pinged) == 1


def test_a_clear_pr_on_a_ticket_with_no_seat_goes_to_the_orchestrator_only(monkeypatch, tmp_path):
    sent, pinged = ping_once(monkeypatch, tmp_path, {"id": "T1", "seat": None, "owner": None})
    assert [to for to, _ in sent] == ["orchestrator"] and "no seat on it" in sent[0][1] and len(pinged) == 1


def test_a_clear_pr_is_not_told_as_sent_until_both_messages_have_gone(monkeypatch, tmp_path):
    sent, pinged = ping_once(monkeypatch, tmp_path, {"id": "T1", "seat": "agent1", "owner": None}, sends_land=False)
    assert [to for to, _ in sent] == ["agent1"] and pinged == []  # the seat's did not land: no line, no `pinged` row


def release_run(monkeypatch, tmp_path, toml):
    """A run folder whose team.toml is `toml`, and a fake `gh` on PATH that answers `gh run list` from
    a file and logs each call; returns (set_reply, calls, sent, log)."""
    (tmp_path / "team.toml").write_text(toml)
    reply, calls = tmp_path / "reply.json", tmp_path / "gh.log"
    fake = tmp_path / "bin" / "gh"
    fake.parent.mkdir()
    fake.write_text(f'#!/bin/sh\necho "$*" >> {calls}\ncat {reply}\n')
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake.parent}:{os.environ['PATH']}")
    monkeypatch.setenv("GH_REPO", "o/r")
    log, sent = [], []
    monkeypatch.setattr(pr_queue, "ours", lambda run: (log, log))
    monkeypatch.setattr(pr_queue, "lead", lambda run: "orchestrator")
    monkeypatch.setattr(pr_queue.board, "change", lambda run, fn: log.extend(fn(None)))
    monkeypatch.setattr(pr_queue.minder, "send", lambda run, to, text, by: sent.append((to, text)) or True)

    def set_reply(status, conclusion=""):
        reply.write_text(json.dumps([{"databaseId": 9, "status": status, "conclusion": conclusion, "headSha": "0123456789abcdef"}]))

    return set_reply, lambda: calls.read_text().splitlines() if calls.exists() else [], sent, log


def test_a_release_run_that_completes_is_told_once(monkeypatch, tmp_path):
    set_reply, calls, sent, log = release_run(monkeypatch, tmp_path, 'release_workflows = ["deploy"]\n')
    ref = {"name": "main"}
    set_reply("in_progress")
    pr_queue.releases(tmp_path, ref)
    assert sent == []  # still running: nothing to tell
    set_reply("completed", "success")
    pr_queue.releases(tmp_path, ref)
    assert sent == [("orchestrator", "deploy on 0123456789 finished: success; QA proves the released commit from its log (live-qa)")]
    pr_queue.releases(tmp_path, ref)  # a second read of the same finished run
    assert len(sent) == 1 and [e["op"] for e in log] == ["release-seen", "release-told"]
    assert "run list --workflow deploy --branch main --limit 1 --json databaseId,status,conclusion,headSha" in calls()[0]


def test_a_release_run_never_seen_running_is_not_told(monkeypatch, tmp_path):
    set_reply, _, sent, _ = release_run(monkeypatch, tmp_path, 'release_workflows = ["deploy"]\n')
    set_reply("completed", "success")  # the run that was already finished when the watch began
    pr_queue.releases(tmp_path, {"name": "main"})
    assert sent == []


def test_no_release_workflows_reads_no_run(monkeypatch, tmp_path):
    set_reply, calls, sent, log = release_run(monkeypatch, tmp_path, "release_workflows = []\n")
    set_reply("in_progress")
    pr_queue.releases(tmp_path, {"name": "main"})
    assert calls() == [] and sent == [] and log == []
