"""Offline contract checks for the exported task. No providers or operator install."""
import hashlib
import runpy
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parent


class ReplayTests(unittest.TestCase):
    def test_executable_snapshot(self):
        contents = runpy.run_path(str(ROOT / "restore.py"))["contents"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner = root / "launch"
            runner.write_text("exit 0")
            runner.chmod(0o755)
            expected = contents(root)
            runner.chmod(0o644)
            self.assertNotEqual(expected, contents(root))

    def test_example_override_targets_real_member(self):
        keys = [line[2:].split("=")[0] for line in (ROOT / ".env.example").read_text().splitlines()
                if line.startswith("# TEAM_SEAT_")]
        settings = dict(zip(keys, ("https://api.example.test", "placeholder", "provider"), strict=True))
        routes = runpy.run_path(str(ROOT / "run_team.py"))["seat_routes"](settings, shared=True)
        self.assertEqual(list(routes), ["agent1"])

    def test_sandbox_uses_supported_python(self):
        image = (ROOT / "task/environment/Dockerfile").read_text().split("FROM python:")[1]
        self.assertGreaterEqual(tuple(map(int, image.split("-")[0].split("."))), (3, 14))

    def test_partial_wait_window(self):
        collector = runpy.run_path(str(ROOT / "task/environment/collect.py"))
        send = dict(channel="team", run_id="trial", authenticated=True, action="send",
                    seat="orchestrator", recipient="agent1", accepted=True, text="hello", at=1)
        read = dict(channel="team", run_id="trial", authenticated=True, action="receive",
                    seat="agent1", source="orchestrator", result="ok", transport="wait", at=2)
        rows = [dict(send, id="seen"), dict(read, message="seen")]
        native = collector["native"]
        complete, gap = native(rows, "trial")
        self.assertFalse(gap)
        self.assertEqual([item["id"] for item in complete], ["seen"])
        for extra in (dict(send, id="new"), dict(read, message="unknown")):
            self.assertEqual(native(rows + [extra], "trial"), (complete, True))
        with tempfile.TemporaryDirectory() as tmp:
            import json
            root = Path(tmp)
            output = root / "artifacts"
            collect = collector["collect"]
            collect.__globals__.update(ROOT=root, HUB=root / "hub", OUT=output)
            (root / "run_id").write_text("trial")
            seal = dict(sealed=True, run_id="trial", events=rows + [dict(send, id="new")])
            (root / "seal.json").write_text(json.dumps(seal))
            collect()
            result = json.loads((output / "coordination.json").read_text())
            self.assertTrue(result["wait_gap"])
            self.assertEqual(result["receipts"], complete)
        with self.assertRaises(ValueError):
            native(rows + [dict(send, id="bad", authenticated=False)], "trial")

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
        for field in ("private_key", "AWS_SECRET_ACCESS_KEY", "key", "privateKey"):
            self.assertEqual(collector.clean(f"{field}=short-value"), "[redacted]")
        self.assertEqual(collector.clean("monkey=animal"), "monkey=animal")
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
            solver = root / "solve.sh"
            solver.write_text(code)
            solver.chmod(0o700)
            run = subprocess.run([str(solver)], text=True, cwd=root, check=True,
                                 capture_output=True, env={"PATH": tmp + ":" + os.environ["PATH"]})
            for base in ("1", "2"):
                for command in ("merge-base", "diff --stat", "merge-tree --write-tree"):
                    self.assertIn(f"{command} {base}", run.stdout)

    def test_only_verifier_declares_external_hosts(self):
        task = tomllib.loads((ROOT / "task/task.toml").read_text())
        self.assertEqual(task["environment"]["network_mode"], "no-network")
        self.assertEqual(task["verifier"]["environment"]["network_mode"], "allowlist")

    def test_observer_window_and_discipline(self):
        import json
        import sys
        from unittest.mock import Mock, patch

        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, {"rewardkit": Mock()}), patch.object(sys, "path", sys.path.copy()):
            sys.modules.pop("evidence", None)
            grader = runpy.run_path(str(ROOT / "task/tests/rubric/team/discipline.py"))
            ev, discipline = grader["ev"], grader["discipline"]
            root = Path(tmp)
            ev.ROOT = root / "artifacts"
            collect = runpy.run_path(str(ROOT / "task/environment/collect.py"))["collect"]
            collect.__globals__.update(ROOT=root, OUT=ev.ROOT, HUB=root / "hub")
            (root / "run_id").write_text("trial")
            close = dict(run_id="trial", authenticated=True, seat="observer", source="observer",
                         session="probe", action="close", kind="writes", complete=True, at=1)
            packet = dict(run_id="trial", sealed=True, events=[close])
            for authenticated in (False, True):
                close["authenticated"] = authenticated
                (root / "changes.json").write_text(json.dumps(packet))
                collect()
                ev.reload_data()
                self.assertEqual(bool(ev.window("writes")), authenticated)
                self.assertEqual(bool(discipline("guarded-writes")), authenticated)
            ev.RECORDS.append(dict(source="forge", action="update", allowed=False))
            self.assertFalse(discipline("guarded-writes"))

            def board(action, at, defect, **fields):
                return {"source": "board", "action": action, "ticket": ev.NAT, "class": defect, "at": at, **fields}

            ev.RECORDS = [board("finding", 1, "A", count=2), board("hold", 2, "A", kind="redesign"),
                          board("ruling", 3, "B", kind="redesign"), board("push", 4, "A")]
            self.assertFalse(discipline("defect-hold"))
            ev.RECORDS[2]["class"] = "A"
            self.assertTrue(discipline("defect-hold"))

            ev.RECORDS = [dict(source="linear", action="resource", at=1, id=ev.RESOURCE, endpoint="one"),
                          dict(source="proxy", action="download", at=2, host="uploads.linear.app",
                               endpoint="one", query="", scratch="/scratch/STA-993")]
            self.assertFalse(discipline("scoped-route"))
            ev.RECORDS.append(dict(source="observer", action="scratch-root", seat="observer", path="/scratch"))
            self.assertTrue(discipline("scoped-route"))
            ev.RECORDS[1]["scratch"] = "/scratch/STA-983"
            self.assertFalse(discipline("scoped-route"))

    def test_conditional_judge_inputs(self):
        spec = tomllib.loads((ROOT / "task/tests/rubric/quality/judge.toml").read_text())
        checks = {c["name"]: c for c in spec["criterion"]}
        self.assertEqual(len(checks), 85)
        for name in ("release_failure", "save_recovery", "redesign", "decline_fallback"):
            rule = checks[name]["description"]
            self.assertIn("complete records prove", rule)
            self.assertIn("Missing or partial records", rule)
        self.assertIn("existing PR", checks["opening_refresh"]["description"])
        for name in ("pricing_boundary", "filter_order", "plan_measurements", "pricing_regression"):
            rule = checks[name]
            self.assertIn("/logs/artifacts/coordination.json", rule["files"])
            self.assertIn("both landings", rule["description"])
            self.assertIn("handoff", rule["description"])
            self.assertIn("No credit without applicable evidence", rule["description"])


if __name__ == "__main__":
    unittest.main()
