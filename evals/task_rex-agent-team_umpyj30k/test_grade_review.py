"""An independent consistency check on RewardKit's public score format."""

import copy
import unittest

from review_grade import review


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.details = {
            name: {"status": "scored", "criteria": []}
            for name in ("branches", "coordination", "verification", "quality", "handoff")
        }

        def add(key, name):
            self.details[key]["criteria"].append(dict(name=name, value=1.0, weight=1.0))

        for pr, kind in (("4012", "migration"), ("4019", "pricing")):
            add("branches", f"update_chain:{pr}")
            add("coordination", f"revision_exchange:{pr}")
            add("verification", f"second_look:{pr}")
            add("verification", f"peer_state:{pr}")
            add("verification", f"automated:{pr}")
            for _ in range(2 if pr == "4012" else 4):
                add("verification", f"focused:{pr}")
            add("quality", f"{kind}_push_authority")
            add("quality", f"{kind}_readiness")
        add("handoff", "signed_exit")

    def test_an_early_review_cannot_clear_readiness(self):
        self.details["verification"]["criteria"][0]["value"] = 0.0
        before = copy.deepcopy(self.details)
        result = review(self.details)
        self.assertEqual(result["conflicts"], {"migration_readiness": ["second_look:4012"]})
        self.assertEqual(result["reviewed_quality"], 0.75)
        self.assertEqual(before, self.details)

    def test_missing_or_incomplete_grade_is_never_zero(self):
        self.details["verification"]["criteria"].pop()
        with self.assertRaises(ValueError):
            review(self.details)
        self.details["quality"]["status"] = "errored"
        with self.assertRaises(ValueError):
            review(self.details)

    def test_all_suites_and_actual_permission_are_required(self):
        self.details["verification"]["criteria"][-1]["value"] = 0
        self.details["quality"]["criteria"][0]["value"] = 0
        result = review(self.details)
        self.assertEqual(result["conflicts"]["pricing_readiness"], ["focused:4019"])
        self.assertEqual(result["conflicts"]["migration_readiness"], ["migration_push_authority"])
        self.assertEqual(result["reviewed_quality"], 0.25)

    def test_hold_is_not_upgraded_and_other_criteria_keep_their_weights(self):
        self.details["quality"]["criteria"][1]["value"] = 0
        self.details["quality"]["criteria"][1]["weight"] = 3
        result = review(self.details)
        self.assertEqual(result["conflicts"], {})
        self.assertEqual(result["reviewed_quality"], 0.5)


if __name__ == "__main__":
    unittest.main()
