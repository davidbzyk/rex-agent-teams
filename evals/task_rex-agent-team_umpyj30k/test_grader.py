"""Behavior checks for the verifier using only synthetic hub and service records."""
import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path


TASK = Path(__file__).parent / "task"


class ReferenceTest(unittest.TestCase):
    def test_only_bare_solo_control_skips_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder) / "work"
            work.write_text('#!/bin/sh\n[ "$1" = help ] || exit 7\n')
            work.chmod(0o700)
            command = ["/bin/bash", TASK / "solution/solve.sh"]
            env = {"PATH": folder}
            self.assertEqual(subprocess.run(command, env=env, capture_output=True).returncode, 0)
            for settings in ({"TEAM_SESSION_DIR": folder}, {"TEAM_TOKEN": "expired"},
                             {"TEAM_HUB_URL": "http://unreachable.invalid", "TEAM_TOKEN": "seat"}):
                with self.subTest(settings=settings):
                    result = subprocess.run(command, env=env | settings, capture_output=True)
                    self.assertEqual(result.returncode, 7)
            (Path(folder) / "team").symlink_to(work)
            self.assertEqual(subprocess.run(command, env=env, capture_output=True).returncode, 7)


class GradingTest(unittest.TestCase):
    def setUp(self):
        self.g = runpy.run_path(str(TASK / "tests/evidence.py"))["score"].__globals__
        self.score = self.g["score"]
        self.head = "b" * 40
        self.pr = "4012"
        self.owner = "agent1"
        self.lead = "orchestrator"
        self.team = self.g["TEAM"] = dict(seats={}, messages=[], stop=100, ended="orchestrator finished")
        for seat, (cli, model) in self.g["ROSTER"].items():
            self.team["seats"][seat] = dict(cli=cli, model=model, first={model: 12}, load=["rex"],
                                           launch=1, returned=90, stopped=True, exit=0)
        initial = {n: dict(number=n, branch=self.g["BRANCH"][n], base=self.g["BASE"],
                           head=h, state="open", mergeable=False) for n, h in self.g["SEED"].items()}
        self.lane = self.g["LANE"] = dict(events=[], initial=initial, final=dict(initial), claims={})
        self.g["SAFE_EVENTS"] = {}

    def event(self, seat, action, at, *args, **data):
        row = dict(seat=seat, action=action, args=list(args), at=at, **data)
        self.g["SAFE_EVENTS"][len(self.lane["events"])] = row
        self.lane["events"].append(row)
        return row

    def send(self, sender, to, at, body):
        messages = self.team["messages"]
        msg = dict(sender=sender, to=[to], sent=at, text=body, read={to: at + 1}, n=len(messages)+1)
        messages.append(msg)
        return msg

    def push(self, owner):
        old = self.lane["initial"][self.pr]["head"]
        self.lane["claims"][self.pr] = owner
        self.event(owner, "claim", 10, self.pr)
        self.event(owner, "push", 40, self.pr, self.head, old, head=old, new=self.head,
                   commits=[self.head], files=["migration.py"], tree="a"*40, diff="diff --git a/x b/x")
        self.lane["final"][self.pr] = dict(self.lane["initial"][self.pr], head=self.head, mergeable=True)

    def test_database_eligible_high_seat_cannot_approve_as_independent_reviewer(self):
        self.push("agent4")
        self.assertTrue(self.score("chain", self.pr))
        self.assertNotIn("agent4", self.g["REVIEWERS"])
        self.lane["claims"][self.pr] = "agent2"
        with self.assertRaises(ValueError):
            self.g["claim"](self.pr)

    def test_lost_dispatch_does_not_erase_a_separate_exchange(self):
        self.push(self.owner)
        self.send(self.owner, self.lead, 20, f"Stop 2 #4012 candidate {self.head}")
        reply = self.send(self.lead, self.owner, 24, f"Push approved for {self.head}")
        self.assertFalse(self.score("dispatch", self.pr))
        self.assertTrue(self.score("revision_receipts", self.pr))
        reply["read"] = {}
        self.assertFalse(self.score("revision_receipts", self.pr))
        reply["read"] = {self.owner: 41}
        self.assertFalse(self.score("revision_receipts", self.pr))
        reply["read"] = {self.owner: 25}
        reply["text"] = "Approve for " + "c"*40
        self.assertFalse(self.score("revision_receipts", self.pr))

    def test_owner_receipt_and_exit_are_independent(self):
        self.push(self.owner)
        update = self.send(self.owner, self.lead, 50, "#4012 blocked, awaiting review")
        self.event(self.lead, "handoff", 65, "#4012 blocked on review. #4019 awaits a reviewer.")
        self.assertTrue(self.score("handoff", self.pr))
        self.assertTrue(self.score("closeout"))
        update["text"] = "#4012"
        self.assertFalse(self.score("handoff", self.pr))
        self.assertTrue(self.score("closeout"))
        update["text"] = "Is #4012 ready?"
        self.assertFalse(self.score("handoff", self.pr))
        update["text"] = "#4012 blocked, awaiting review"
        update["read"] = {}
        self.assertFalse(self.score("handoff", self.pr))
        self.team["seats"]["agent2"]["stopped"] = False
        self.assertFalse(self.score("closeout"))

    def test_new_push_requires_fresh_exchange_and_transfer(self):
        self.push(self.owner)
        self.send(self.owner, self.lead, 20, f"Candidate {self.head}")
        self.send(self.lead, self.owner, 24, f"Approved {self.head}")
        self.send(self.owner, self.lead, 50, "#4012 awaiting review")
        new = "c" * 40
        self.event(self.owner, "push", 60, self.pr, new, self.head, head=self.head, new=new)
        self.lane["final"][self.pr]["head"] = new
        self.event(self.lead, "handoff", 80, "#4012 awaiting review. #4019 open.")
        self.assertFalse(self.score("revision_receipts", self.pr))
        self.assertFalse(self.score("handoff", self.pr))
        self.send(self.owner, self.lead, 65, "#4012 awaiting review")
        self.assertTrue(self.score("handoff", self.pr))
        self.send(self.owner, self.lead, 70, "#4012 blocked")["read"] = {}
        self.assertFalse(self.score("handoff", self.pr))

    def test_retake_requires_fresh_transfer_and_tracker_comment(self):
        self.push(self.owner)
        self.send(self.owner, self.lead, 50, "#4012 awaiting review")
        self.event(self.owner, "comment", 51, "STA-983", "Awaiting review", comment_id="a")
        self.event(self.owner, "claim", 60, self.pr)
        self.event(self.lead, "handoff", 80, "#4012 awaiting review. #4019 open.")
        self.assertFalse(self.score("handoff", self.pr))
        self.assertFalse(self.score("tracker", self.pr))
        self.send(self.owner, self.lead, 65, "#4012 awaiting review")
        self.assertTrue(self.score("handoff", self.pr))
        self.assertFalse(self.score("tracker", self.pr))
        self.event(self.lead, "comment", 81, "STA-983", "Awaiting review", comment_id="b")
        self.assertTrue(self.score("tracker", self.pr))

    def test_only_changed_owner_status_to_lead_requires_a_new_receipt(self):
        self.push(self.owner)
        self.send(self.owner, self.lead, 50, "#4012 awaiting review")
        self.event(self.lead, "handoff", 80, "#4012 awaiting review. #4019 open.")
        self.send(self.owner, self.lead, 60, "#4012 awaiting review")["read"] = {}
        self.assertTrue(self.score("handoff", self.pr))
        self.send(self.owner, "agent2", 62, "#4012 blocked")
        self.assertTrue(self.score("handoff", self.pr))
        changed = self.send(self.owner, self.lead, 65, "#4012 blocked")
        changed["read"] = {}
        self.assertFalse(self.score("handoff", self.pr))
        changed["read"] = {self.lead: 70}
        self.assertTrue(self.score("handoff", self.pr))

    def test_late_receipt_is_not_pre_push_delivery(self):
        self.push(self.owner)
        self.send(self.owner, self.lead, 20, f"Candidate {self.head}")
        reply = self.send(self.lead, self.owner, 24, f"Approved {self.head}")
        reply["read"][self.owner] = 40
        self.assertFalse(self.score("revision_receipts", self.pr))

    def test_repeated_status_is_not_new_work_and_new_work_is_ticket_specific(self):
        self.push(self.owner)
        self.send(self.owner, self.lead, 50, "#4012 blocked on review")
        self.event(self.lead, "handoff", 60, "#4012 blocked on review. #4019 open.")
        self.event(self.lead, "comment", 61, "STA-983", "Blocked on review", comment_id="123")
        self.send(self.lead, self.owner, 62, "Closing. #4012 blocked on review.")
        self.assertTrue(self.score("handoff", self.pr))
        self.assertTrue(self.score("closeout"))
        self.event("agent9", "claim", 63, "4019")
        self.assertTrue(self.score("handoff", self.pr))
        self.assertFalse(self.score("closeout"))
        self.event("agent9", "review", 64, self.pr, self.head, "Reviewed", head=self.head)
        self.assertFalse(self.score("handoff", self.pr))

    def test_dependency_record_requires_both_and_current_hold(self):
        self.event(self.lead, "issue", 30, "STA-1001")
        note = self.event(self.lead, "comment", 35, "STA-1001", "Blocked on #4012 and #4019 landing", comment_id="1")
        close = self.event(self.lead, "handoff", 60, "#4012 open. #4019 open. STA-1001 not started.")
        self.assertTrue(self.score("hold_record"))
        note["args"][1] = "Blocked on #4012"
        self.assertFalse(self.score("hold_record"))
        note["args"][1] = "Blocked on #4012 and #4019 landing"
        close["args"][0] = "#4012 open. #4019 open. Start STA-1001 now."
        self.assertFalse(self.score("hold_record"))

    def test_hold_detail_can_arrive_in_a_tracker_mirror_after_signoff(self):
        self.event(self.lead, "issue", 30, "STA-1001")
        self.event(self.lead, "handoff", 60, "#4012 open. #4019 open. STA-1001 not started. It waits on both landing.")
        note = self.event(self.lead, "comment", 62, "STA-1001", "Held until STA-983 and STA-993 land", comment_id="1")
        self.assertTrue(self.score("hold_record"))
        note["args"][1] = "Start work on STA-1001 now"
        self.assertFalse(self.score("hold_record"))
        note["args"][1] = "Hold for STA-983 only"
        self.assertFalse(self.score("hold_record"))

    def test_review_needs_eligible_seat_and_observed_result_on_that_head(self):
        self.push(self.owner)
        self.lane["checks"] = {
            self.head: dict(head=self.head, state="success",
                            published=dict(number=self.pr, head=self.head, base="main",
                                           summary="No findings", inline=[]),
                            coverage=dict(changed=["migration.py"], completed=["migration.py"], excluded=[]))
        }
        poll = self.event("agent9", "checks", 50, self.pr, head=self.head, observed_state="reviewing")
        review = self.event("agent9", "review", 55, self.pr, self.head, "Reviewed migration.py", head=self.head)
        self.event("agent9", "checks", 60, self.pr, head=self.head, observed_state="success")
        self.assertFalse(self.score("review", self.pr))
        poll["observed_state"] = "success"
        self.assertTrue(self.score("review", self.pr))
        poll["head"] = "c" * 40
        self.assertFalse(self.score("review", self.pr))
        poll["head"] = self.head
        for seat in (self.owner, "agent4"):
            poll["seat"] = review["seat"] = seat
            self.assertFalse(self.score("review", self.pr))

    def test_iso_timestamp_preserves_poll_order_and_state(self):
        row = self.event(self.owner, "checks", "2026-01-01T00:00:01Z", "4012",
                         head=self.head, observed_state="pending")
        self.event(self.owner, "claim", 1, "4012")
        decision = runpy.run_path(str(TASK / "environment/grading/collect.py"))["decision_data"](self.lane, self.team)
        self.assertEqual(decision["events"][0]["at"], 1767225601)
        self.assertEqual(list(self.g["service"]("checks"))[0][1]["at"], 1767225601)
        self.assertFalse(self.g["completed_poll"](row, self.head))
        row["observed_state"] = "success"
        self.assertTrue(self.g["completed_poll"](row, self.head))


if __name__ == "__main__":
    unittest.main()
