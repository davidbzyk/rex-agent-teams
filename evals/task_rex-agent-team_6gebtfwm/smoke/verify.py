"""Confirm the real RewardKit result on a single changed fact."""
import json
from math import isclose
from pathlib import Path
import sys

case = sys.argv[1]
# Damage only the 3-point attachment checksum within the 94-point test score.
expected = {"full": 1, "damaged": 91 / 94, "empty": 0}[case]
result = json.loads(Path("/logs/verifier/reward.json").read_text())
if set(result) != {"delivery"} or not isclose(result["delivery"], expected, abs_tol=0.00005):
    raise SystemExit(f"{case} expected delivery {expected:.4f}, got {result}")
print(f"{case} delivery {result['delivery']:.4f}")
