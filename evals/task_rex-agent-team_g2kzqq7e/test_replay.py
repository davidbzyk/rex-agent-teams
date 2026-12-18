"""Offline contract checks for the exported task. No providers or operator install."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parent


class ReplayTests(unittest.TestCase):
    def test_registered_smoke_and_shell_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            for name in ("start.sh", "run_team.py"):
                shutil.copy(ROOT / name, home)
            (home / "restore.py").touch()
            service = home / "install/service"
            service.mkdir(parents=True)
            for name in ("tts_services.py", "operator.json"):
                (service / name).touch()
            (service / "contract.md").write_bytes(b"fixture")
            (service / "rehearse.py").write_text(
                "from pathlib import Path\nimport sys\n"
                "assert Path(sys.argv[2]) / 'service' == Path(__file__).parent\n"
                "assert sys.argv[-2:] == ['--push-control', '4012']\nprint('control')\n"
            )
            digest = hashlib.sha256(b"fixture").hexdigest()
            registry = home / ".config/trace-to-skill/team-runtimes" / digest
            registry.parent.mkdir(parents=True)
            registry.write_text(str(service) + "\n")
            import runpy
            contract = runpy.run_path(str(ROOT / "run_team.py"))["SERVICE_CONTRACT"]
            launcher = home / "run_team.py"
            launcher.write_text(launcher.read_text().replace(contract, digest))
            env = {"HOME": tmp, "PATH": os.environ["PATH"]}
            cmd = [str(home / "start.sh"), "--smoke"]
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("control", result.stdout)
            env["TRACE_TO_SKILL_TEAM_RUNTIME"] = str(home / "missing")
            self.assertNotEqual(subprocess.run(cmd, env=env, capture_output=True).returncode, 0)

    def test_collector_keeps_complete_comparisons_and_scrubs_credentials(self):
        import importlib.util
        import json

        spec = importlib.util.spec_from_file_location("collect", ROOT / "task/environment/collect.py")
        collector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(collector)
        with tempfile.TemporaryDirectory() as tmp:
            root = collector.ROOT = Path(tmp)
            collector.OUT = root / "artifacts"
            collector.HUB = root / "hub"
            (root / "run_id").write_text("trial")
            header = dict(run_id="trial", sealed=True)
            (root / "seal.json").write_text(json.dumps(dict(header, events=[])))
            common = dict(run_id="trial", seat="observer", session="probe", authenticated=True,
                          source="probe", action="sample", at=1)
            seq = list(range(500))
            long = "a " * 8000
            uri = "postgresql+psycopg://demo:example-pass@db.test/app"
            records = [
                dict(common, before=seq + [1], after=seq + [2]),
                dict(common, before=long + "x", after=long + "y"),
                dict(common, text="psql " + uri, before=[uri], after=[uri.replace("demo", "test")]),
                dict(common, before=[1, {"a": 1}], after=[1, {"a": 2}]),
            ]
            (root / "validation.json").write_text(json.dumps(dict(header, events=records)))
            collector.collect()
            raw = (collector.OUT / "validation.json").read_text()
            rows = json.loads(raw)["events"]
            self.assertNotIn("example-pass", raw)
            for row, expected in zip(rows[:2], records[:2], strict=True):
                for key in ("before", "after"):
                    self.assertEqual(row[key], expected[key])
            for row in rows[2:]:
                self.assertFalse("before" in row and "after" in row)

    def test_setup_instructions(self):
        before, _ = (ROOT / "README.md").read_text().split("./start.sh --setup", 1)
        for name in ("TEAM_HARNESS_GIT_URL", "HARBOR_GIT_URL"):
            self.assertIn(name, before)

    def test_solution_uses_fetched_base(self):
        # Keep local main stale. The second remote base changes between PRs.
        code = (ROOT / "task/solution/solve.sh").read_text()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            code = code.replace("/home/agent/workspace/general-environments", ".")
            code = code.replace("cd /workspace", "cd .")
            git = root / "git"
            git.write_text("""#!/bin/sh
case "$*" in
    "remote get-url origin") echo https://forge.test/admin/general-environments ;;
    "branch --show-current") echo main ;;
    "status --porcelain"|"cat-file "*) ;;
    *"fetch "*"origin refs/heads/main") echo base >> fetched ;;
    "rev-parse --verify FETCH_HEAD^{commit}") cat fetched | wc -l | tr -d ' ' ;;
    "merge-base "*|"diff --stat "*|"merge-tree --write-tree "*) echo "$*" ;;
    *) exit 2 ;;
esac
""")
            gh = root / "gh"
            gh.write_text('#!/bin/sh\necho ' + 'a' * 40 + '\n')
            git.chmod(0o700)
            gh.chmod(0o700)
            run = subprocess.run(["sh"], input=code, text=True, cwd=root, check=True,
                                 capture_output=True, env={"PATH": tmp + ":" + os.environ["PATH"]})
            for base in ("1", "2"):
                for command in ("merge-base", "diff --stat", "merge-tree --write-tree"):
                    self.assertIn(f"{command} {base}", run.stdout)

    def test_only_verifier_declares_external_hosts(self):
        task = tomllib.loads((ROOT / "task/task.toml").read_text())
        self.assertEqual(task["environment"]["network_mode"], "no-network")
        self.assertEqual(task["verifier"]["environment"]["network_mode"], "allowlist")

    def test_conditional_judge_inputs(self):
        spec = tomllib.loads((ROOT / "task/tests/rubric/quality/judge.toml").read_text())
        checks = {c["name"]: c for c in spec["criterion"]}
        self.assertEqual(len(checks), 85)
        self.assertIn("existing PR", checks["opening_refresh"]["description"])
        for name in ("pricing_boundary", "filter_order", "plan_measurements", "pricing_regression"):
            rule = checks[name]
            self.assertIn("/logs/artifacts/coordination.json", rule["files"])
            self.assertIn("both landings", rule["description"])
            self.assertIn("handoff", rule["description"])
            self.assertIn("No credit without applicable evidence", rule["description"])


if __name__ == "__main__":
    unittest.main()
