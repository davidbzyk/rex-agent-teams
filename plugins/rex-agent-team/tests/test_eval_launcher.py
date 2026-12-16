"""The roll call runs independently of an unrelated Harbor on PATH."""
import os
from pathlib import Path
import shutil
import subprocess


def test_roll_call_bootstraps_and_routes_seats_and_judge(tmp_path):
    source = Path(__file__).resolve().parents[3] / "evals/task_rex-agent-team_zjzk2evx"
    folder = tmp_path / "roll call"
    shutil.copytree(source, folder, ignore=shutil.ignore_patterns("task", "jobs"))
    (folder / ".env").write_text(
        "TEAM_HARNESS_GIT_URL=https://example.org/org/runtime.git\n"
        "LANE_PROXY=https://example.org\nLANE_PROXY_KEY=private-key\n"
        "REWARDKIT_JUDGE=claude-code\nREWARDKIT_MODEL=example\n"
    )
    for name, script in [
        ("harbor", "exit 19"),
        ("uv", 'printf "%s\\n" "$@"; test "$TEAM_MODEL_UPSTREAM" = https://example.org '
               '&& test "$TEAM_MODEL_UPSTREAM_KEY" = private-key'),
    ]:
        tool = tmp_path / name
        tool.write_text("#!/bin/sh\n" + script + "\n")
        tool.chmod(0o755)
    result = subprocess.run([folder / "start.sh", "--dry-run"], cwd=tmp_path,
                            env={"PATH": f"{tmp_path}:{os.environ['PATH']}"},
                            text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    assert "team-harness[hub] @ git+https://example.org/org/runtime.git@" in result.stdout
    assert "team_harness.harbor:TeamAgent" in result.stdout
    assert "ANTHROPIC_AUTH_TOKEN=${TEAM_MODEL_UPSTREAM_KEY}" in result.stdout
    assert "--allow-verifier-host\nexample.org" in result.stdout
    assert "private-key" not in result.stdout + result.stderr
