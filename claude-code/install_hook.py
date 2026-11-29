"""Install the Time Anchor UserPromptSubmit hook and skill into Claude Code.

This is the Claude Code port of the Codex installer. It targets the user-level
Claude configuration (~/.claude, or CLAUDE_CONFIG_DIR when set) so the time organ is available in ordinary
chat, records snapshots inside coding projects, and surfaces only significant
transitions or direct time questions there (see the hook's in_code_context).

    python install_hook.py              # install / update
    python install_hook.py --uninstall  # remove the hook (state is kept)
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


# Claude Code reads its user config from CLAUDE_CONFIG_DIR when set.
CLAUDE_DIR = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").expanduser()
SETTINGS_FILE = CLAUDE_DIR / "settings.json"
RUNTIME_DIR = CLAUDE_DIR / "time-anchor"
RUNTIME_SCRIPT = RUNTIME_DIR / "user_prompt_submit.py"
SKILLS_DIR = CLAUDE_DIR / "skills"

SOURCE_DIR = Path(__file__).resolve().parent
SOURCE_SCRIPT = SOURCE_DIR / "hooks" / "user_prompt_submit.py"
SOURCE_SKILL = SOURCE_DIR / "skills" / "time-anchor"

EVENT = "UserPromptSubmit"
# Stable substring used to recognise our own hook entry across installs,
# whichever config directory it was installed into.
MARKER = "/time-anchor/user_prompt_submit.py"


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


def read_settings() -> dict[str, object]:
    if not SETTINGS_FILE.exists():
        return {}
    value = json.loads(SETTINGS_FILE.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"Invalid Claude settings file: {SETTINGS_FILE}")
    return value


def write_settings(settings: dict[str, object]) -> None:
    encoded = (json.dumps(settings, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    atomic_write(SETTINGS_FILE, encoded)


def is_time_anchor(handler: object) -> bool:
    if not isinstance(handler, dict):
        return False
    command = handler.get("command")
    return isinstance(command, str) and MARKER in command.replace("\\", "/").lower()


def strip_time_anchor(settings: dict[str, object]) -> None:
    hooks = settings.get("hooks")
    if not isinstance(hooks, dict):
        return
    groups = hooks.get(EVENT)
    if not isinstance(groups, list):
        return
    remaining_groups: list[object] = []
    for group in groups:
        if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
            remaining_groups.append(group)
            continue
        kept = [h for h in group["hooks"] if not is_time_anchor(h)]
        if kept:
            updated = dict(group)
            updated["hooks"] = kept
            remaining_groups.append(updated)
    if remaining_groups:
        hooks[EVENT] = remaining_groups
    else:
        hooks.pop(EVENT, None)
    if not hooks:
        settings.pop("hooks", None)


def hook_command() -> str:
    return f'"{sys.executable}" "{RUNTIME_SCRIPT}"'


def set_timezone(name: str | None) -> None:
    """Save the user's timezone choice, or ask the installing AI to get one."""
    hook = runpy.run_path(str(SOURCE_SCRIPT))
    config = hook["STATE_DIR"].parent / "config.json"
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


def install(timezone_name: str | None = None) -> None:
    if not SOURCE_SCRIPT.is_file():
        raise FileNotFoundError(f"Missing Time Anchor hook source: {SOURCE_SCRIPT}")
    if not SOURCE_SKILL.is_dir():
        raise FileNotFoundError(f"Missing Time Anchor skill source: {SOURCE_SKILL}")

    set_timezone(timezone_name)

    # 1) Hook runtime.
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    atomic_write(RUNTIME_SCRIPT, SOURCE_SCRIPT.read_bytes())

    # 2) Skill (so the active reader is callable in chat).
    skill_target = SKILLS_DIR / "time-anchor"
    if skill_target.exists():
        shutil.rmtree(skill_target)
    shutil.copytree(SOURCE_SKILL, skill_target)

    # 3) Register the hook in user settings, preserving everything else.
    settings = read_settings()
    strip_time_anchor(settings)
    handler = {"type": "command", "command": hook_command(), "timeout": 5}
    hooks = settings.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError(f"Invalid 'hooks' section in {SETTINGS_FILE}")
    hooks.setdefault(EVENT, []).append({"hooks": [handler]})
    write_settings(settings)

    print(f"Installed Time Anchor hook runtime: {RUNTIME_SCRIPT}")
    print(f"Installed Time Anchor skill:        {skill_target}")
    print(f"Updated Claude user settings:       {SETTINGS_FILE}")
    print("Restart Claude Code so the new UserPromptSubmit hook is picked up.")
    print("In git projects, snapshots are recorded; only long gaps, date crossings and direct time questions surface.")
    print("Set TIME_ANCHOR_FORCE=1 for chat behaviour, or TIME_ANCHOR_DISABLE=1 to disable the hook.")


def uninstall() -> None:
    if SETTINGS_FILE.exists():
        settings = read_settings()
        strip_time_anchor(settings)
        write_settings(settings)
    if RUNTIME_SCRIPT.exists():
        RUNTIME_SCRIPT.unlink()
    if RUNTIME_DIR.exists() and not any(RUNTIME_DIR.iterdir()):
        RUNTIME_DIR.rmdir()
    print("Removed the Time Anchor user hook. Skill and timestamp state were left intact.")
    print(f"To remove the skill too, delete: {SKILLS_DIR / 'time-anchor'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Install the Time Anchor Claude Code user hook.")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--timezone", help="local, +08:00, or an IANA name; --timezone=-05:00 for negatives")
    args = parser.parse_args()
    uninstall() if args.uninstall else install(args.timezone)


if __name__ == "__main__":
    main()
