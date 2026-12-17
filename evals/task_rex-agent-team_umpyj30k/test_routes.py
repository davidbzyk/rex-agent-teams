"""Exercise the launcher up to Harbor's exec boundary with disposable credentials."""
import os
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
