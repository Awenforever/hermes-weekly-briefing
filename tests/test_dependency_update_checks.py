from __future__ import annotations

import argparse
import importlib.util
import json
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


plugin = _load("weekly_plugin_cli_dependency_checks", "plugin_cli.py")


class AgentlyUpdateCheckTests(unittest.TestCase):
    def test_npm_latest_normalizes_json_list_to_highest_entry(self):
        completed = argparse.Namespace(returncode=0, stdout='["1.0.18", "1.0.19"]\n', stderr="")
        with mock.patch.object(plugin, "_find_npm", return_value="/usr/bin/npm"), mock.patch.object(
            plugin.subprocess, "run", return_value=completed
        ):
            self.assertEqual("1.0.19", plugin._npm_latest("@tencent-qqmail/agently-cli"))

    def _mail(self, latest: str) -> dict:
        completed = argparse.Namespace(returncode=0, stdout='{"ok": true}', stderr="")
        with mock.patch.object(plugin, "_find_agently_cli", return_value="/opt/data/.local/bin/agently-cli"), mock.patch.object(
            plugin, "_agently_env", return_value={"AGENTLY_WORKSPACE": "hermes"}
        ), mock.patch.object(
            plugin, "_agently_contract", return_value={"compatible": True, "installed_version": "1.0.19", "diagnostic": "ok"}
        ), mock.patch.object(plugin, "_npm_latest", return_value=latest), mock.patch.object(
            plugin.subprocess, "run", return_value=completed
        ):
            return plugin._mail_status(check_latest=True)

    def test_native_cli_installed_equals_latest_is_not_an_update(self):
        self.assertFalse(self._mail("1.0.19")["update_available"])

    def test_newer_agently_release_is_still_reported(self):
        self.assertTrue(self._mail("1.0.20")["update_available"])

    def test_older_release_is_not_reported_as_update(self):
        self.assertFalse(self._mail("1.0.18")["update_available"])


class RendererUpdateComparisonTests(unittest.TestCase):
    def _status(self, reportlab_latest: str, weasyprint_latest: str = "70.0") -> dict:
        probe = {
            "weasyprint": {"available": True, "isolated": True, "origin": "/runtime/weasyprint/__init__.py", "version": "70.0", "metadata_versions": ["70.0"], "integrity_errors": []},
            "reportlab": {"available": True, "isolated": True, "origin": "/runtime/reportlab/__init__.py", "version": "5.1.3", "metadata_versions": ["5.1.3"], "integrity_errors": []},
        }
        completed = argparse.Namespace(returncode=0, stdout=json.dumps(probe) + "\n", stderr="")
        latest = {"weasyprint": weasyprint_latest, "reportlab": reportlab_latest}
        with mock.patch.object(plugin, "_pypi_latest", side_effect=lambda name: latest[name]), mock.patch.object(
            plugin.subprocess, "run", return_value=completed
        ):
            return plugin._renderer_status(check_latest=True, runtime_path=Path("/runtime"))

    def test_installed_equals_latest_reports_no_update(self):
        status = self._status("5.1.3")
        self.assertTrue(status["complete"])
        self.assertEqual({}, status["update_available"])

    def test_genuinely_newer_release_is_reported(self):
        status = self._status("5.2.0")
        self.assertEqual({"reportlab": {"installed": "5.1.3", "latest": "5.2.0"}}, status["update_available"])

    def test_older_advertised_release_is_not_an_update(self):
        self.assertEqual({}, self._status("5.0.9")["update_available"])


class RuntimeInstallerUpdateTests(unittest.TestCase):
    def _run(self, current: dict, stage: dict, final: dict | None = None):
        raw = Path(self._tmp.name)
        runtime = raw / "runtime" / "python-platform"
        runtime.parent.mkdir(parents=True, exist_ok=True)
        stage_result = {"ready": True, "complete": True, "integrity_ok": True, "update_available": {}, "render_smoke": {"ok": True}, **stage}
        current_result = {"ready": True, "complete": False, "integrity_ok": True, "update_available": {}, "render_smoke": {"ok": True}, **current}
        final_result = {"ready": True, "complete": True, "integrity_ok": True, "update_available": {}, "render_smoke": {"ok": True}, **(final or stage)}
        def status(check_latest: bool = False, runtime_path: Path | None = None, **_: object):
            if runtime_path is None:
                return dict(final_result)
            return dict(current_result if runtime_path == runtime else stage_result)
        with mock.patch.object(plugin, "_runtime_path", return_value=runtime), mock.patch.object(
            plugin.importlib.util, "find_spec", return_value=object()
        ), mock.patch.object(
            plugin.subprocess, "run", return_value=argparse.Namespace(returncode=0)
        ), mock.patch.object(plugin, "_renderer_status", side_effect=status), mock.patch.object(
            plugin, "_runtime_render_smoke", return_value={"ok": True, "size": 1024, "diagnostic": ""}
        ), mock.patch.object(plugin, "_swap_runtime") as swap:
            code = plugin._install_runtime(True, emit=False)
        return code, runtime, swap

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._tmp.cleanup()

    def test_healthy_stage_activates_even_when_pypi_advertises_newer(self):
        stage = {"complete": True, "versions": {"weasyprint": "70.0", "reportlab": "5.1.3"}, "latest_versions": {"weasyprint": "70.0", "reportlab": "5.2.0"}, "update_available": {"reportlab": {"installed": "5.1.3", "latest": "5.2.0"}}}
        code, runtime, swap = self._run({"complete": False, "versions": {}}, stage)
        self.assertEqual(0, code)
        self.assertTrue(swap.called)

    def test_existing_runtime_matching_resolved_versions_is_not_swapped(self):
        versions = {"weasyprint": "70.0", "reportlab": "5.1.3"}
        stage = {"complete": True, "versions": versions, "latest_versions": {"reportlab": "5.2.0"}, "update_available": {"reportlab": {"installed": "5.1.3", "latest": "5.2.0"}}}
        runtime = Path(self._tmp.name) / "runtime" / "python-platform"
        runtime.mkdir(parents=True)
        (runtime / "sentinel.txt").write_text("existing-runtime", encoding="utf-8")
        code, runtime2, swap = self._run({"complete": True, "versions": versions}, stage)
        self.assertEqual(0, code)
        self.assertFalse(swap.called)
        self.assertEqual("existing-runtime", (runtime2 / "sentinel.txt").read_text(encoding="utf-8"))
        self.assertFalse(list(runtime2.parent.glob(f".{runtime2.name}.stage-*")))

    def test_newer_resolved_versions_replace_existing_runtime(self):
        stage = {"complete": True, "versions": {"weasyprint": "70.0", "reportlab": "5.2.0"}, "update_available": {}}
        code, runtime, swap = self._run({"complete": True, "versions": {"weasyprint": "70.0", "reportlab": "5.1.3"}}, stage)
        self.assertEqual(0, code)
        self.assertTrue(swap.called)


if __name__ == "__main__":
    unittest.main(verbosity=2)
