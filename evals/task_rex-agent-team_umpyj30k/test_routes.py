"""Exercise the launcher up to Harbor's exec boundary with disposable credentials."""
import json
import os
import shutil
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run_team


class RoutesTest(unittest.TestCase):
    def launch(self, settings=""):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(run_team, "HERE", Path(folder)),
            patch.object(run_team, "SERVICE_CONTRACT", None),
            patch.dict(os.environ, {"ANTHROPIC_API_KEY": "ambient"}, clear=True),
            patch("os.execve") as execute,
        ):
            (Path(folder) / "task").mkdir()
            (Path(folder) / "task/task.toml").write_text(
                '[[metadata.team.members]]\nname = "lead"\ncli = "claude"\n'
                '[[metadata.team.members]]\nname = "helper-1"\ncli = "codex"\n'
            )
            (Path(folder) / ".env").write_text(
                "LANE_PROXY=https://proxy.invalid\nLANE_PROXY_KEY=seat-secret\n"
                "REWARDKIT_JUDGE=claude-code\n" + settings
            )
            run_team.main("local", ["--dry-run"])
            _, args, env = execute.call_args.args
        self.assertEqual(env["TEAM_MODEL_UPSTREAM_KEY"], "seat-secret")
        self.assertNotIn("ANTHROPIC_API_KEY", env)
        self.assertNotIn("secret", " ".join(args))
        return dict(args[i+1].split("=", 1) for i, arg in enumerate(args) if arg == "--ve"), env

    def test_default_judge_uses_team_proxy(self):
        route, _ = self.launch()
        self.assertEqual(route["ANTHROPIC_BASE_URL"], "${TEAM_MODEL_UPSTREAM}")
        self.assertEqual(route["ANTHROPIC_AUTH_TOKEN"], "${TEAM_MODEL_UPSTREAM_KEY}")
        self.assertFalse(route["ANTHROPIC_API_KEY"] or route["CLAUDE_CODE_OAUTH_TOKEN"])

    def test_explicit_login_is_independent_of_seat_proxy(self):
        for name in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"):
            with self.subTest(name=name):
                route, env = self.launch(f"JUDGE_ENV_{name}=judge-secret\n")
                self.assertEqual(route[name], "${JUDGE_ENV_" + name + "}")
                self.assertEqual(env["JUDGE_ENV_" + name], "judge-secret")
                self.assertFalse(route.get("ANTHROPIC_BASE_URL"))
                self.assertFalse(route.get("ANTHROPIC_AUTH_TOKEN"))

    def test_custom_judge_url_never_inherits_the_seat_token(self):
        route, _ = self.launch("JUDGE_ENV_ANTHROPIC_BASE_URL=https://judge.invalid\n")
        self.assertFalse(route.get("ANTHROPIC_AUTH_TOKEN"))

    def test_claude_key_only_overrides_the_claude_seat(self):
        route, env = self.launch("ANTHROPIC_API_KEY=direct-secret\n")
        self.assertEqual(json.loads(env["TEAM_MODEL_ROUTES"]), {
            "lead": {"base": "https://api.anthropic.com", "key": "direct-secret", "auth": "provider"},
        })
        self.assertEqual(route["ANTHROPIC_AUTH_TOKEN"], "${TEAM_MODEL_UPSTREAM_KEY}")

    def test_individual_override_keeps_login_and_endpoint_together(self):
        _, env = self.launch("TEAM_SEAT_HELPER_1_URL=https://gateway.invalid\n"
                             "TEAM_SEAT_HELPER_1_KEY=other-secret\nTEAM_SEAT_HELPER_1_AUTH=oauth\n")
        self.assertEqual(json.loads(env["TEAM_MODEL_ROUTES"]), {
            "helper-1": {"base": "https://gateway.invalid", "key": "other-secret", "auth": "oauth"},
        })

    def test_ambiguous_login_stops_before_spending(self):
        with self.assertRaisesRegex(SystemExit, "Choose just one"):
            self.launch("ANTHROPIC_API_KEY=direct-secret\nCLAUDE_CODE_OAUTH_TOKEN=login-secret\n")

    def test_service_directory_prefers_explicit_host_over_saved_location(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"HOME": folder}, clear=True):
            locations = Path(folder) / ".config/trace-to-skill/team-runtimes"
            locations.mkdir(parents=True)
            (locations / "contract").write_text("/opt/saved service\n")
            self.assertEqual(run_team.service_directory("contract"), Path("/opt/saved service"))
            os.environ["TRACE_TO_SKILL_TEAM_RUNTIME"] = "/opt/selected"
            self.assertEqual(run_team.service_directory("contract"), Path("/opt/selected"))

    def test_provider_default_can_be_overridden_for_every_matching_member(self):
        _, env = self.launch("OPENAI_API_KEY=default-secret\nTEAM_SEAT_HELPER_1_URL=https://other.invalid\n"
                             "TEAM_SEAT_HELPER_1_KEY=other-secret\n")
        self.assertEqual(json.loads(env["TEAM_MODEL_ROUTES"]), {
            "helper-1": {"base": "https://other.invalid", "key": "other-secret", "auth": "provider"},
        })
        self.assertNotIn("default-secret", str(env))

    def test_credential_for_absent_provider_is_rejected(self):
        with self.assertRaisesRegex(SystemExit, "matches no seat"):
            self.launch("GEMINI_API_KEY=unused-secret\n")

    def test_launcher_never_executes_python_from_linked_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for filename in ("start.sh", "run_team.py"):
                shutil.copy2(Path(__file__).with_name(filename), root / filename)
            python = root / "other/bin/python"
            python.parent.mkdir(parents=True)
            python.write_text("#!/bin/sh\ntouch ran-linked-python\nexit 1\n")
            python.chmod(0o755)
            (root / ".eval-venv").symlink_to(root / "other", target_is_directory=True)
            result = subprocess.run([root / "start.sh", "--help"], cwd=root,
                                    env={"PATH": os.environ["PATH"]}, capture_output=True, text=True)
            self.assertFalse((root / "ran-linked-python").exists())
            self.assertIn("Usage:", result.stdout)

    def test_one_se_key_uses_different_saved_accounts_by_cli(self):
        judge, env = self.launch("SE_API_KEY=se-secret\nSE_SAVED_KEY_CLAUDE=research\n"
                                 "SE_SAVED_KEY_CODEX=development\n")
        self.assertEqual(json.loads(env["TEAM_MODEL_ROUTES"]), {
            "lead": {"base": "https://gateway.standardenvs.com/k/research", "auth": "oauth", "key": "se-secret"},
            "helper-1": {"base": "https://gateway.standardenvs.com/k/development", "auth": "oauth", "key": "se-secret"},
        })
        self.assertNotIn("SE_API_KEY", env)
        self.assertEqual(judge["ANTHROPIC_AUTH_TOKEN"], "${TEAM_MODEL_UPSTREAM_KEY}")

    def test_native_gateway_pairs_keep_paths_and_transport(self):
        _, env = self.launch("ANTHROPIC_BASE_URL=https://gateway.standardenvs.com/k/research\n"
                             "ANTHROPIC_AUTH_TOKEN=se-secret\n"
                             "OPENAI_BASE_URL=https://example.org/team/v1/\nOPENAI_API_KEY=other-secret\n")
        self.assertEqual(json.loads(env["TEAM_MODEL_ROUTES"]), {
            "lead": {"base": "https://gateway.standardenvs.com/k/research", "auth": "oauth", "key": "se-secret"},
            "helper-1": {"base": "https://example.org/team", "auth": "provider", "key": "other-secret"},
        })
        self.assertNotIn("ANTHROPIC_AUTH_TOKEN", env)

    def test_invalid_gateway_settings_do_not_switch_accounts(self):
        for setting in ("OPENAI_BASE_URL=/v1\nOPENAI_API_KEY=sample",
                        "SE_SAVED_KEY_CLAUDE=a", "SE_API_KEY=se-secret\nSE_SAVED_KEY_CODEX=../other",
                        "ANTHROPIC_AUTH_TOKEN=se-secret", "OPENAI_BASE_URL=https://team.invalid/v1",
                        "SE_API_KEY=se-secret\nSE_SAVED_KEY_CODEX=a\nOPENAI_API_KEY=other-secret",
                        "OPENAI_API_KEY=ge-sk-fake-secret\nOPENAI_BASE_URL=https://other.invalid"):
            with self.subTest(name=setting.partition("=")[0]), self.assertRaises(SystemExit) as caught:
                self.launch(setting+"\n")
            self.assertNotIn("secret", str(caught.exception))

    def test_unused_login_conflicts_do_not_block_a_complete_override(self):
        _, env = self.launch("ANTHROPIC_API_KEY=unused-secret\nSE_SAVED_KEY_CLAUDE=example\n"
                             "SE_API_KEY=unused-secret\nTEAM_SEAT_LEAD_URL=https://other.invalid\n"
                             "TEAM_SEAT_LEAD_KEY=other-secret\n")
        self.assertEqual(json.loads(env["TEAM_MODEL_ROUTES"])["lead"]["key"], "other-secret")
        self.assertNotIn("unused-secret", str(env))

    def test_seat_overrides_cannot_send_se_keys_elsewhere(self):
        with self.assertRaisesRegex(SystemExit, "SE saved-key"):
            self.launch("TEAM_SEAT_LEAD_URL=https://other.invalid\nTEAM_SEAT_LEAD_KEY=ge-sk-example\n")
