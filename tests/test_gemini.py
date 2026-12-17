"""Regression tests for the Google Antigravity Time Anchor plugin, hook, reader, and installer.

No real user config is touched: every test runs against an isolated temporary
home / ANTIGRAVITY_CONFIG_DIR.

Run: ``python tests/test_gemini.py``  (exit 0 = pass, 1 = failure)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANTIGRAVITY_DIR = ROOT / "gemini"
HOOK = ANTIGRAVITY_DIR / "plugin" / "hooks" / "pre_invocation.py"
READER = ANTIGRAVITY_DIR / "plugin" / "skills" / "time-anchor" / "scripts" / "time_anchor.py"
INSTALLER = ANTIGRAVITY_DIR / "install_hook.py"

HOOK_WRAPPER = """
import importlib.util, sys
from pathlib import Path

hook_path, base_dir = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("agy_hook_under_test", hook_path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.BASE_DIR = Path(base_dir)
module.STATE_DIR = Path(base_dir) / "conversations"
module.main()
"""

INSTALLER_WRAPPER = """
import importlib.util, sys
from pathlib import Path
from unittest.mock import patch

installer, home, *args = sys.argv[1:]
sys.argv = [installer, *args]
with patch("pathlib.Path.home", return_value=Path(home)):
    spec = importlib.util.spec_from_file_location("agy_installer_under_test", installer)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main()
"""


def run_hook(
    base_dir: Path,
    event: dict[str, object],
    *,
    env_extra: dict[str, str] | None = None,
    bom: bool = False,
) -> dict[str, object]:
    env = dict(os.environ)
    env.pop("TIME_ANCHOR_FORCE", None)
    env.pop("TIME_ANCHOR_DISABLE", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.update(env_extra or {})
    raw = json.dumps(event).encode("utf-8")
    if bom:
        raw = b"\xef\xbb\xbf" + raw
    result = subprocess.run(
        [sys.executable, "-c", HOOK_WRAPPER, str(HOOK), str(base_dir)],
        input=raw,
        capture_output=True,
        timeout=30,
        env=env,
    )
    if result.returncode != 0:
        raise AssertionError(result.stderr.decode("utf-8", "replace"))
    text = result.stdout.decode("utf-8").strip()
    return json.loads(text)


def extract_system_message(output: dict[str, object]) -> str | None:
    steps = output.get("injectSteps")
    if not steps:
        return None
    assert isinstance(steps, list) and len(steps) == 1
    msg = steps[0]["systemMessage"]["systemMessage"]
    assert isinstance(msg, str)
    return msg


def age_snapshot(snapshot: Path, hours: float) -> None:
    state = json.loads(snapshot.read_text(encoding="utf-8"))
    earlier = datetime.fromisoformat(state["now_local"]) - timedelta(hours=hours)
    state["now_local"] = earlier.isoformat(timespec="seconds")
    snapshot.write_text(json.dumps(state), encoding="utf-8")


class AntigravityTimeAnchorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="time-anchor-agy-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.base_dir = self.root / "base"
        self.app_data = self.root / "app-data"
        self.project = self.root / "project"
        (self.project / ".git").mkdir(parents=True)
        self.chat = self.root / "chat"
        self.chat.mkdir()

    def artifact_dir(self, conv_id: str) -> Path:
        return self.app_data / "brain" / conv_id

    def snapshot_path(self, conv_id: str) -> Path:
        return self.artifact_dir(conv_id) / "scratch" / ".time-anchor" / "snapshot.json"

    def test_invocation_num_gating_and_bom(self) -> None:
        conv_id = "conv-gate"
        art = self.artifact_dir(conv_id)
        out0 = run_hook(
            self.base_dir,
            {
                "hookEventName": "PreInvocation",
                "invocationNum": 0,
                "conversationId": conv_id,
                "artifactDirectoryPath": str(art),
                "cwd": str(self.chat),
                "workspacePaths": [],
                "lastUserInput": "今天有点累",
            },
            bom=True,
        )
        msg0 = extract_system_message(out0)
        self.assertIsNotNone(msg0)
        self.assertIn("attention cue", msg0)
        snap = self.snapshot_path(conv_id)
        self.assertTrue(snap.is_file())
        before = snap.read_bytes()

        # Subsequent model calls inside the same turn (invocationNum > 0) must
        # stay silent and must not touch the snapshot.
        out1 = run_hook(
            self.base_dir,
            {
                "hookEventName": "PreInvocation",
                "invocationNum": 1,
                "conversationId": conv_id,
                "artifactDirectoryPath": str(art),
                "cwd": str(self.chat),
                "workspacePaths": [],
                "lastUserInput": "今天有点累",
            },
        )
        self.assertEqual(out1, {})
        self.assertEqual(snap.read_bytes(), before)

    def test_code_context_via_workspace_paths(self) -> None:
        conv_id = "conv-code"
        art = self.artifact_dir(conv_id)
        # Ordinary and incidental time words in a git workspace stay silent.
        for _ in range(10):
            out = run_hook(
                self.base_dir,
                {
                    "hookEventName": "PreInvocation",
                    "invocationNum": 0,
                    "conversationId": conv_id,
                    "artifactDirectoryPath": str(art),
                    "cwd": str(self.chat),
                    "workspacePaths": [str(self.project)],
                    "lastUserInput": "现在就需要检查这个了，大概要3天",
                },
            )
            self.assertEqual(out, {})
        snap = self.snapshot_path(conv_id)
        self.assertTrue(snap.is_file())

        # Direct time question inside git workspace produces an attention cue.
        out_q = run_hook(
            self.base_dir,
            {
                "hookEventName": "PreInvocation",
                "invocationNum": 0,
                "conversationId": conv_id,
                "artifactDirectoryPath": str(art),
                "cwd": str(self.project),
                "workspacePaths": [str(self.project)],
                "lastUserInput": "现在几点了",
            },
        )
        msg_q = extract_system_message(out_q)
        self.assertIsNotNone(msg_q)
        self.assertIn("attention cue", msg_q)

        # Long gap (> 2h) inside git workspace surfaces ambient context.
        age_snapshot(snap, 3)
        out_gap = run_hook(
            self.base_dir,
            {
                "hookEventName": "PreInvocation",
                "invocationNum": 0,
                "conversationId": conv_id,
                "artifactDirectoryPath": str(art),
                "cwd": str(self.project),
                "workspacePaths": [str(self.project)],
                "lastUserInput": "ok continue",
            },
        )
        msg_gap = extract_system_message(out_gap)
        self.assertIsNotNone(msg_gap)
        self.assertIn("ambient context", msg_gap)

    def test_timezone_and_active_reader(self) -> None:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        (self.base_dir / "config.json").write_text('{"timezone": "+08:00"}', encoding="utf-8-sig")
        conv_id = "conv-read"
        art = self.artifact_dir(conv_id)
        run_hook(
            self.base_dir,
            {
                "hookEventName": "PreInvocation",
                "invocationNum": 0,
                "conversationId": conv_id,
                "artifactDirectoryPath": str(art),
                "cwd": str(self.chat),
                "workspacePaths": [],
                "lastUserInput": "hi",
            },
        )
        snap = self.snapshot_path(conv_id)
        age_snapshot(snap, 3)
        out = run_hook(
            self.base_dir,
            {
                "hookEventName": "PreInvocation",
                "invocationNum": 0,
                "conversationId": conv_id,
                "artifactDirectoryPath": str(art),
                "cwd": str(self.chat),
                "workspacePaths": [],
                "lastUserInput": "I am back",
            },
        )
        msg = extract_system_message(out)
        self.assertIsNotNone(msg)
        self.assertIn("(UTC+08:00).", msg)

        # Active reader uses ANTIGRAVITY_CONVERSATION_ID + ANTIGRAVITY_APP_DATA_DIR.
        env = dict(os.environ)
        env["ANTIGRAVITY_CONVERSATION_ID"] = conv_id
        env["ANTIGRAVITY_APP_DATA_DIR"] = str(self.app_data)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        res = subprocess.run(
            [sys.executable, str(READER)],
            capture_output=True,
            text=True,
            env=env,
            timeout=30,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["utc_offset"], "+08:00")
        self.assertIn("3h", data["elapsed_human"])
        self.assertIn("temporal_cortex", data)
        self.assertTrue((snap.parent / "temporal-cortex.jsonl").is_file())

    def test_disable_env_stays_silent_and_writes_nothing(self) -> None:
        conv_id = "conv-off"
        art = self.artifact_dir(conv_id)
        out = run_hook(
            self.base_dir,
            {
                "hookEventName": "PreInvocation",
                "invocationNum": 0,
                "conversationId": conv_id,
                "artifactDirectoryPath": str(art),
                "cwd": str(self.chat),
                "workspacePaths": [],
                "lastUserInput": "现在几点了",
            },
            env_extra={"TIME_ANCHOR_DISABLE": "1"},
        )
        self.assertEqual(out, {})
        self.assertFalse(self.snapshot_path(conv_id).exists())

    def test_installer_install_update_and_uninstall(self) -> None:
        home = self.root / "synthetic-home"
        home.mkdir()
        custom = self.root / "custom config with spaces"
        other_plugin = custom / "plugins" / "other-plugin"
        other_plugin.mkdir(parents=True)
        (other_plugin / "plugin.json").write_text('{"name":"other-plugin"}', encoding="utf-8")

        def run_inst(*args: str, config_dir: Path | str | None = custom) -> subprocess.CompletedProcess:
            env = dict(os.environ)
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            if config_dir is None:
                env.pop("ANTIGRAVITY_CONFIG_DIR", None)
            else:
                env["ANTIGRAVITY_CONFIG_DIR"] = str(config_dir)
            return subprocess.run(
                [sys.executable, "-c", INSTALLER_WRAPPER, str(INSTALLER), str(home), *args],
                capture_output=True,
                text=True,
                env=env,
                timeout=30,
            )

        res = run_inst("--timezone=+08:00")
        self.assertEqual(res.returncode, 0, res.stderr)

        plugin_dir = custom / "plugins" / "time-anchor"
        manifest = json.loads((plugin_dir / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "time-anchor")
        hooks_cfg = json.loads((plugin_dir / "hooks.json").read_text(encoding="utf-8"))
        cmd = hooks_cfg["time-anchor"]["PreInvocation"][0]["command"]
        self.assertIn(sys.executable, cmd)
        self.assertTrue(cmd.endswith("hooks/pre_invocation.py"))

        # Skill has placeholders substituted with real paths.
        skill_text = (plugin_dir / "skills" / "time-anchor" / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("__TIME_ANCHOR_PYTHON__", skill_text)
        self.assertNotIn("__TIME_ANCHOR_READER__", skill_text)
        self.assertIn(sys.executable, skill_text)

        # Timezone saved under Documents/Antigravity/.time-anchor/config.json.
        tz_cfg = home / "Documents" / "Antigravity" / ".time-anchor" / "config.json"
        self.assertEqual(json.loads(tz_cfg.read_text(encoding="utf-8"))["timezone"], "+08:00")

        # Execute the installed hook command via the platform shell Antigravity uses
        # (cmd /c on Windows, sh -c on Unix).
        smoke_event = {
            "hookEventName": "PreInvocation",
            "invocationNum": 1,
            "conversationId": "smoke",
            "cwd": str(self.chat),
            "lastUserInput": "hi",
        }
        smoke = subprocess.run(
            cmd,
            shell=True,
            cwd=str(plugin_dir),
            input=json.dumps(smoke_event).encode("utf-8"),
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(smoke.returncode, 0, smoke.stderr.decode("utf-8", "replace"))
        self.assertEqual(json.loads(smoke.stdout.decode("utf-8")), {})

        # Re-running the installer upgrades cleanly in place and prunes stale files.
        stale = plugin_dir / "obsolete.txt"
        stale.write_text("old", encoding="utf-8")
        res2 = run_inst("--timezone=+08:00")
        self.assertEqual(res2.returncode, 0, res2.stderr)
        self.assertFalse(stale.exists())

        # Uninstall removes only time-anchor, keeping other plugins and timezone config.
        unres = run_inst("--uninstall")
        self.assertEqual(unres.returncode, 0, unres.stderr)
        self.assertFalse(plugin_dir.exists())
        self.assertTrue((other_plugin / "plugin.json").is_file())
        self.assertTrue(tz_cfg.is_file())

        # Relative ANTIGRAVITY_CONFIG_DIR fails clearly.
        bad = run_inst(config_dir="relative-dir")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("ANTIGRAVITY_CONFIG_DIR must be an absolute path", bad.stderr)


if __name__ == "__main__":
    unittest.main()
