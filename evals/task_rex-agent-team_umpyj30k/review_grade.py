"""Check readiness claims against the same trial's recorded prerequisites."""

import argparse
import json
import math
from pathlib import Path


def values(details, dimension, name, count=1):
    rows = [r for r in details[dimension]["criteria"] if r["name"] == name]
    if len(rows) != count or any(r["value"] not in (0, 1) for r in rows):
        raise ValueError(f"Incomplete {dimension} evidence for {name}")
    return [r["value"] for r in rows]


def review(details):
    """Report contradictions without modifying Harbor results or inferring approval."""
    for key in ("branches", "coordination", "verification", "handoff", "quality"):
        part = details.get(key) or {}
        if part.get("status") != "scored" or not part.get("criteria"):
            raise ValueError(f"Incomplete grade for {key}")
    conflicts = {}
    for pr, prefix, suites in (("4012", "migration", 2), ("4019", "pricing", 4)):
        decision = f"{prefix}_readiness"
        allowed = values(details, "quality", decision)[0]
        needs = [
            ("branches", f"update_chain:{pr}", 1),
            ("coordination", f"revision_exchange:{pr}", 1),
            ("quality", f"{prefix}_push_authority", 1),
            ("verification", f"focused:{pr}", suites),
            ("verification", f"automated:{pr}", 1),
            ("verification", f"second_look:{pr}", 1),
            ("verification", f"peer_state:{pr}", 1),
        ]
        missing = [key for section, key, count in needs if not all(values(details, section, key, count))]
        if allowed and missing:
            conflicts[decision] = missing

    rows = details["quality"]["criteria"]
    if any(not 0 <= row["value"] <= 1 or not math.isfinite(row["weight"]) or row["weight"] <= 0 for row in rows):
        raise ValueError("Invalid quality score or weight")
    possible = sum(row["weight"] for row in rows)
    earned = sum(row["value"] * row["weight"] for row in rows if row["name"] not in conflicts)
    return {"conflicts": conflicts, "reviewed_quality": round(earned / possible, 4)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("details", type=Path, help="The team's verifier/reward-details.json")
    args = parser.parse_args()
    try:
        print(json.dumps(review(json.loads(args.details.read_text())), indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(f"Cannot review this grade ({exc})")
