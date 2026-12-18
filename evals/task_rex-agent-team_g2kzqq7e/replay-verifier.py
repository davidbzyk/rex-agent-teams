"""Replay the three programmatic dimensions without a model, account or network."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
DEFAULT = ROOT / "jobs/team/task__ftuTbwC"
CHECKS = ("behavior", "delivery", "team")


def replay(trial):
    artifacts = (trial / "artifacts/logs/artifacts").resolve(strict=True)
    expected = json.loads((trial / "verifier/reward-details.json").read_text())
    with TemporaryDirectory() as output:
        # Stage only the programmatic rubrics. The quality judge and the root
        # aggregation both require inputs that a deterministic rerun cannot supply.
        subprocess.run(
            [
                "docker", "run", "--rm", "--pull=never", "--network=none",
                "--cap-drop=ALL", "--security-opt=no-new-privileges",
                "-e", "LITELLM_LOCAL_MODEL_COST_MAP=True",
                "-v", f"{ROOT / 'task/tests'}:/tests:ro",
                "-v", f"{artifacts}:/logs/artifacts:ro",
                "-v", f"{output}:/logs/verifier",
                "--entrypoint", "sh", "ge-verifier:0.4.7", "-ec",
                """
                mkdir -p /tmp/replay/rubric /workspace
                cp /tests/evidence.py /tmp/replay/
                for name in "$@"; do
                    cp -R "/tests/rubric/$name" /tmp/replay/rubric/
                done
                exec ge-rewardkit /tmp/replay/rubric --workspace /workspace --output /logs/verifier/reward.json
                """, "replay", *CHECKS,
            ],
            check=True,
        )
        directory = Path(output)
        details = json.loads((directory / "reward-details.json").read_text())
        errors = json.loads((directory / "reward-errors.json").read_text())
        if errors:
            raise SystemExit(f"Verifier errors: {sorted(errors)}")
        failed = False
        for name in CHECKS:
            same = details[name] == expected[name]
            failed |= not same
            print(name, details[name]["score"], "matches" if same else "changed")
        print("Quality and overall reward were not rerun. This trial has incomplete evidence.")
        return int(failed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path, nargs="?", default=DEFAULT)
    raise SystemExit(replay(parser.parse_args().trial))
