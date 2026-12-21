from __future__ import annotations

import argparse
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parent.parent


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


plugin = _load("weekly_plugin_cli_agently_env", "plugin_cli.py")
runner = _load("weekly_runner_agently_env", "research/weekly-briefing-v2/scripts/run_weekly_e2e.py")


class AgentlyEnvironmentTests(unittest.TestCase):
    def test_plugin_does_not_leave_gateway_cli_unauthenticated_under_cron_home_contract(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            profile_home = root / "data"
            (profile_home / ".local" / "share" / "agently-cli").mkdir(parents=True)
            cron_home = root / "data" / "home"
            cron_home.mkdir()
            with mock.patch.object(plugin, "_home", return_value=profile_home), mock.patch.object(
                plugin, "_load_config", return_value={"delivery": {"agently_workspace": "hermes"}}
            ), mock.patch.dict(plugin.os.environ, {"HOME": str(cron_home), "AGENTLY_WORKSPACE": ""}, clear=False):
                env = plugin._agently_env()
            self.assertEqual(str(profile_home), env["HOME"])
            self.assertEqual("hermes", env["AGENTLY_WORKSPACE"])
            self.assertNotIn("HERMES_SESSION_ID", env)

    def test_plugin_keeps_ambient_home_when_profile_has_no_agently_store(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            profile_home = root / "data"
            profile_home.mkdir()
            ambient_home = root / "user-home"
            ambient_home.mkdir()
            with mock.patch.object(plugin, "_home", return_value=profile_home), mock.patch.object(
                plugin, "_load_config", return_value={"delivery": {"agently_workspace": "hermes"}}
            ), mock.patch.dict(plugin.os.environ, {"HOME": str(ambient_home)}, clear=False):
                env = plugin._agently_env()
            self.assertEqual(str(ambient_home), env["HOME"])

    def test_plugin_discovers_profile_local_bin_cli(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            profile_home = root / "data"
            cli = profile_home / ".local" / "bin" / "agently-cli"
            cli.parent.mkdir(parents=True)
            cli.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            with mock.patch.object(plugin, "_home", return_value=profile_home), mock.patch.object(
                plugin.shutil, "which", return_value=None
            ), mock.patch.dict(plugin.os.environ, {"AGENTLY_CLI_PATH": ""}, clear=False):
                found = plugin._find_agently_cli()
            self.assertEqual(str(cli), found)

    def test_runner_run_cmd_points_home_at_profile_keychain(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            profile_home = root / "data"
            (profile_home / ".local" / "share" / "agently-cli").mkdir(parents=True)
            cron_home = root / "data" / "home"
            cron_home.mkdir()
            completed = argparse.Namespace(returncode=0, stdout='{"ok": true}', stderr="")
            with mock.patch.object(runner, "HERMES_HOME", profile_home), mock.patch.object(
                runner.subprocess, "run", return_value=completed
            ) as run, mock.patch.dict(
                runner.os.environ,
                {"HOME": str(cron_home), "AGENTLY_WORKSPACE": "hermes", "HERMES_SESSION_ID": "chat-123"},
                clear=False,
            ):
                result = runner.run_cmd(["agently-cli", "auth", "status"])
            self.assertTrue(result["ok"])
            used_env = run.call_args.kwargs["env"]
            self.assertEqual(str(profile_home), used_env["HOME"])
            self.assertNotIn("HERMES_SESSION_ID", used_env)
            self.assertEqual("hermes", used_env["AGENTLY_WORKSPACE"])

    def test_runner_keeps_ambient_home_without_profile_store(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            profile_home = root / "data"
            profile_home.mkdir()
            ambient_home = root / "user-home"
            ambient_home.mkdir()
            with mock.patch.object(runner, "HERMES_HOME", profile_home), mock.patch.dict(
                runner.os.environ, {"HOME": str(ambient_home)}, clear=False
            ):
                env = runner.agently_cli_env()
            self.assertEqual(str(ambient_home), env["HOME"])


if __name__ == "__main__":
    unittest.main()
