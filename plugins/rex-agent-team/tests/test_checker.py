"""The second AI's saves: a mistake it finds again in one run is not recorded again."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import board
import checker
import minder
from test_board_rules import b, run  # noqa: F401  (run is a fixture)

ORCH = ("--seat", "orchestrator")


@pytest.fixture
def check(run, monkeypatch, tmp_path):
    """Check agent2's session once, where the first reader names `said` and the second lets it stand;
    the mistake events of the run so far."""
    monkeypatch.setattr(checker, "SETTLE", 0)
    monkeypatch.setattr(minder, "send", lambda run_, seat, text, by: True)
    session = tmp_path / "session.jsonl"
    text = "All tests pass. The page is done. Ten files changed."
    row = {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}

    def call(*said: dict) -> list[dict]:
        with session.open("a") as f:
            f.write(json.dumps(row) + "\n")
        monkeypatch.setattr(checker, "ask", lambda prompt: list(said))
        every = [{"n": n, "stands": True, "proof": "None ran."} for n, _ in enumerate(said, 1)]
        monkeypatch.setattr(checker, "answer", lambda model, prompt, fields: every)
        checker.check(run, "agent2", "s1", session)
        return [e for e in board.read_events(run)[0] if e["op"] == "mistake"]

    assert b(run, "add", "work", "--class", "build", *ORCH) == 0
    assert b(run, "take", "T1", "--seat", "agent2") == 0
    return call


def wrong(kind="untested-claim", quote="All tests pass.") -> dict:
    return {"kind": kind, "what": "It ran no tests.", "quote": quote, "fix": "Run them."}


def test_the_same_mistake_found_again_is_saved_once(check):
    assert len(check(wrong())) == 1
    assert len(check(wrong())) == 1  # the seat was not told of the first yet: it is still not saved twice
    assert len(check(wrong(quote="All  tests\npass."))) == 1  # spaces and line ends do not make it another


def test_a_mistake_of_another_kind_or_another_quote_is_still_saved(check):
    assert len(check(wrong())) == 1
    assert len(check(wrong("watched"))) == 2  # another kind, the same line
    assert len(check(wrong(quote="The page is done."))) == 3  # the same kind, another line


def test_another_seats_mistake_is_not_the_same(run, check):
    assert len(check(wrong())) == 1
    other = board.event("checker", "mistake", board.NO_TICKET, for_seat="agent1", text="x", **wrong("watched", "Ten files changed."))
    board.change(run, lambda _: [other])
    mine = [e for e in check(wrong("watched", "Ten files changed.")) if e["for_seat"] == "agent2"]
    assert len(mine) == 2  # agent1's mistake of that kind and line is no reason to drop agent2's
