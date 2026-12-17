"""Install the Time Anchor native plugin into Google Antigravity.

Installs a self-contained Antigravity plugin (plugin.json + PreInvocation hook +
active time-anchor skill) into ~/.gemini/config/plugins/time-anchor/ (or
ANTIGRAVITY_CONFIG_DIR/plugins/time-anchor/ when set). Never touches
~/.gemini/config/config.json or other installed plugins.

    python install_hook.py                    # install / update
    python install_hook.py --timezone=+08:00  # set timezone and install
    python install_hook.py --uninstall        # remove the plugin (state kept)
"""

from __future__ import annotations

import argparse
import json
import os
import runpy
import shutil
import sys
import tempfile
from pathlib import Path


SOURCE_DIR = Path(__file__).resolve().parent
SOURCE_PLUGIN = SOURCE_DIR / "plugin"
SOURCE_HOOK = SOURCE_PLUGIN / "hooks" / "pre_invocation.py"
PLUGIN_DIR_NAME = "time-anchor"


def resolve_config_dir() -> Path:
    raw = os.environ.get("ANTIGRAVITY_CONFIG_DIR")
    if raw is None or not raw.strip():
        return Path.home() / ".gemini" / "config"
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        raise SystemExit(f"ANTIGRAVITY_CONFIG_DIR must be an absolute path: {raw!r}")
    return candidate


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        dir=path.parent,
        prefix=f"{path.name}.",
        suffix=".tmp",
    )
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)


def hook_command() -> str:
    # Antigravity executes hooks with working directory set to the plugin root
    # (via `cmd /c` on Windows, `sh -c` on Unix). Avoid unnecessary quotes when
    # the Python path has no spaces so `cmd /c` never trips on quote escaping,
    # and keep the relative script path unquoted.
    exe = sys.executable
    if " " in exe:
        return f'"{exe}" hooks/pre_invocation.py'
    return f"{exe} hooks/pre_invocation.py"


def reader_python_invocation() -> str:
    exe = sys.executable
    if os.name == "nt":
        return f'& "{exe}"' if " " in exe else exe
    return f'"{exe}"' if " " in exe else exe


def set_timezone(name: str | None) -> None:
    """Save the user's timezone choice, or ask the installing AI to get one."""
    hook = runpy.run_path(str(SOURCE_HOOK))
    config = hook["BASE_DIR"] / "config.json"
    if name is not None:
        try:
            hook["parse_zone"](name)
        except (KeyError, ValueError) as error:
            raise SystemExit(
                f"Unknown timezone {name!r}. Use local, an offset such as --timezone=-05:00, "
                "or an IANA name such as America/New_York (on Windows: pip install tzdata)."
            ) from error
        atomic_write(config, (json.dumps({"timezone": name}) + "\n").encode("utf-8"))
        print(f"Timezone: {name} ({config})")
    elif not config.exists():
        print(
            "Timezone not chosen yet, using this computer's time. AI installer: ASK the user "
            "which timezone they live by (proxies and habits make the system clock unreliable), "
            "then rerun with --timezone=<their answer>."
        )


def sync_tree(source: Path, target: Path) -> None:
    """Copy files atomically in place without removing ``target`` itself.

    Antigravity's language server holds a directory watcher on installed plugin
    folders; on Windows, calling ``shutil.rmtree(target)`` while Antigravity is
    running fails with WinError 32 when removing the watched directory. Writing
    each file atomically in place and pruning stale files lets live upgrades
    succeed cleanly.
    """
    target.mkdir(parents=True, exist_ok=True)
    expected_files: set[Path] = set()
    for src_path in source.rglob("*"):
        rel = src_path.relative_to(source)
        dst_path = target / rel
        if src_path.is_dir():
            dst_path.mkdir(parents=True, exist_ok=True)
        elif src_path.is_file():
            expected_files.add(rel)
            atomic_write(dst_path, src_path.read_bytes())
    for dst_path in sorted(target.rglob("*"), reverse=True):
        rel = dst_path.relative_to(target)
        if dst_path.is_file() and rel not in expected_files:
            dst_path.unlink()
        elif dst_path.is_dir() and not any(dst_path.iterdir()):
            try:
                dst_path.rmdir()
            except OSError:
                pass


def install(timezone_name: str | None = None) -> None:
    if not SOURCE_PLUGIN.is_dir() or not SOURCE_HOOK.is_file():
        raise FileNotFoundError(f"Missing Antigravity plugin source: {SOURCE_PLUGIN}")

    config_dir = resolve_config_dir()
    plugin_dir = config_dir / "plugins" / PLUGIN_DIR_NAME
    set_timezone(timezone_name)

    sync_tree(SOURCE_PLUGIN, plugin_dir)

    # 1) Pin the concrete Python executable in hooks.json so Windows never
    # hits the broken Microsoft Store WindowsApps python.exe stub.
    hooks_path = plugin_dir / "hooks.json"
    hooks_data = json.loads(hooks_path.read_text(encoding="utf-8-sig"))
    hooks_data["time-anchor"]["PreInvocation"][0]["command"] = hook_command()
    atomic_write(
        hooks_path,
        (json.dumps(hooks_data, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
    )

    # 2) Stamp the concrete Python invocation and installed reader path into
    # the installed SKILL.md so active clock checks run cleanly inside the
    # standard Antigravity sandbox without permission prompts.
    skill_path = plugin_dir / "skills" / "time-anchor" / "SKILL.md"
    reader_path = plugin_dir / "skills" / "time-anchor" / "scripts" / "time_anchor.py"
    skill_text = skill_path.read_text(encoding="utf-8")
    skill_text = skill_text.replace("__TIME_ANCHOR_PYTHON__", reader_python_invocation())
    skill_text = skill_text.replace("__TIME_ANCHOR_READER__", str(reader_path))
    atomic_write(skill_path, skill_text.encode("utf-8"))

    print(f"Installed Time Anchor Antigravity plugin: {plugin_dir}")
    print(f"Configured PreInvocation hook:            {hooks_path}")
    print(f"Installed active reader skill:            {skill_path}")
    print("Antigravity picks up new plugins automatically; refresh/restart the desktop UI if needed to see it in Plugins.")
    print("In git workspaces, snapshots are recorded; only long gaps, date crossings and direct time questions surface.")
    print("Set TIME_ANCHOR_FORCE=1 for chat behaviour, or TIME_ANCHOR_DISABLE=1 to disable the hook.")


def uninstall() -> None:
    config_dir = resolve_config_dir()
    plugin_dir = config_dir / "plugins" / PLUGIN_DIR_NAME
    if plugin_dir.exists():
        shutil.rmtree(plugin_dir)
        print(f"Removed Time Anchor Antigravity plugin: {plugin_dir}")
    else:
        print(f"Time Anchor Antigravity plugin is not installed at: {plugin_dir}")
    print("Timezone config and conversation snapshots were left intact.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Install the Time Anchor plugin into Google Antigravity.")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--timezone", help="local, +08:00, or an IANA name; --timezone=-05:00 for negatives")
    args = parser.parse_args()
    uninstall() if args.uninstall else install(args.timezone)


if __name__ == "__main__":
    main()
