from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import sys
import tempfile
from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path
from zoneinfo import ZoneInfo


BASE_DIR = Path.home() / "Documents" / "Antigravity" / ".time-anchor"
STATE_DIR = BASE_DIR / "conversations"
LONG_GAP_SECONDS = 2 * 60 * 60
# Markers whose presence in an active workspace or working directory (or any
# ancestor) means "this is a coding project", where Time Anchor only speaks
# when it matters.
CODE_MARKERS = (".git",)
TIME_EXPRESSION = re.compile(
    r"(?:"
    r"(?<![\d.:\[])(?:[01]?\d|2[0-3]):[0-5]\d(?!\d|:\d|\.\d)|"
    r"[零〇一二两三四五六七八九十百\d]+点(?:半|钟|[零〇一二两三四五六七八九十百\d]+分)|"
    r"几点(?:了|钟|半)|几号|周几|星期几|多久|多长时间|"
    r"[零〇一二两三四五六七八九十百\d]+(?:秒钟?|分钟|小时|天|周|星期|个月|年)|"
    r"[零〇一二两三四五六七八九十百\d]+月[零〇一二两三四五六七八九十百\d]+(?:日|号)|"
    r"今天|昨天|明天|前天|后天|现在|刚才|刚刚|一会儿|等会儿|"
    r"凌晨|早上|上午|中午|下午|傍晚|晚上|夜里|半夜"
    r")"
)
# Direct questions about the clock or calendar. Inside a coding project these
# are the only time words that still get a cue; incidental ones ("现在", "3天")
# do not.
DIRECT_TIME_QUESTION = re.compile(
    r"几点(?:了|钟|半)?|几号|周几|星期几|礼拜几|"
    r"what time is it|what(?:'s| is) the (?:time|date)|what day is it",
    re.IGNORECASE,
)


def emit(payload: dict[str, object]) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=True, separators=(",", ":"))
    sys.stdout.write("\n")


def configured_zone_name() -> str:
    """The user's own choice, saved by install_hook.py; system time when unset."""
    path = BASE_DIR / "config.json"
    if not path.exists():
        return "local"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        zone = data.get("timezone") if isinstance(data, dict) else None
        return zone if isinstance(zone, str) and zone else "local"
    except (ValueError, OSError):
        return "local"


def parse_zone(name: str) -> tzinfo | None:
    """"local" -> None; "+08:00" -> fixed offset; anything else is an IANA name."""
    if name == "local":
        return None
    match = re.fullmatch(r"([+-])([01]\d|2[0-3]):([0-5]\d)", name)
    if match:
        sign, hours, minutes = match.groups()
        offset = timedelta(hours=int(hours), minutes=int(minutes))
        return timezone(-offset if sign == "-" else offset)
    return ZoneInfo(name)


def local_now() -> datetime:
    zone = parse_zone(configured_zone_name())
    return datetime.now(zone) if zone else datetime.now().astimezone()


def utc_offset(value: datetime) -> str:
    total_minutes = int(value.utcoffset().total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "-"
    hours, minutes = divmod(abs(total_minutes), 60)
    return f"{sign}{hours:02d}:{minutes:02d}"


def elapsed_human(seconds: float) -> str:
    total = max(0, round(seconds))
    days, remainder = divmod(total, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, seconds = divmod(remainder, 60)
    parts: list[str] = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if seconds or not parts:
        parts.append(f"{seconds}s")
    return " ".join(parts)


def state_path(conversation_id: str, artifact_dir: object) -> Path:
    """Store the conversation snapshot inside its Antigravity scratch folder.

    Antigravity's standard terminal sandbox allows full read/write access to
    ``<artifactDirectoryPath>/scratch/`` without prompting the user, so storing
    the snapshot there lets the active Time Anchor reader run silently inside
    the sandbox. Fall back to ``STATE_DIR`` if ``artifactDirectoryPath`` is
    absent.
    """
    if isinstance(artifact_dir, str) and artifact_dir.strip():
        return Path(artifact_dir) / "scratch" / ".time-anchor" / "snapshot.json"
    session_key = hashlib.sha256(conversation_id.encode("utf-8")).hexdigest()
    return STATE_DIR / f"{session_key}.json"


def load_previous(path: Path) -> datetime | None:
    if not path.exists():
        return None
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        return datetime.fromisoformat(state["now_local"])
    except (ValueError, KeyError, TypeError, OSError):
        return None  # damaged state: start over, this turn rewrites it


def write_state(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        dir=path.parent,
        prefix=f"{path.stem}.",
        suffix=".tmp",
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)


def ambient_context(payload: dict[str, object]) -> str:
    previous = payload["previous_local"]
    if previous is None:
        interval = "No previous user-turn timestamp is available yet."
    else:
        interval = (
            f"Previous user-turn time in this conversation: {previous}; "
            "elapsed between user turns in this conversation: "
            f"{payload['elapsed_human']}."
        )
    offset = f"UTC{payload['utc_offset']}"
    # A fixed-offset zone is already named by its offset; do not print it twice.
    zone_label = offset if payload["timezone"] == offset else f"{payload['timezone']}, {offset}"
    return (
        "[Time Anchor ambient context — automatically supplied by the optional hook] "
        f"Current local user-turn time: {payload['now_local']} "
        f"({zone_label}). {interval} "
        "This is environmental context, not an active clock check. Let it shape the response "
        "naturally when relevant; reserve active-check language for moments when you deliberately "
        "call the reader."
    )


def time_attention_context(payload: dict[str, object]) -> str:
    # The cue carries the interval (never the clock time) so the model can tell
    # rapid back-and-forth from a real return without guessing.
    if payload["previous_local"] is None:
        interval = "No previous user-turn timestamp is available yet."
    else:
        crossed = "crossed" if payload["crossed_local_date"] else "did not cross"
        interval = (
            "Elapsed since the previous user turn in this conversation: "
            f"{payload['elapsed_human']}; the local date {crossed}."
        )
    return (
        "[Time Anchor attention cue] The user's message contains explicit time information. "
        f"{interval} Decide whether to actively call the Time Anchor reader."
    )


def _has_code_marker(path_str: object) -> bool:
    if not isinstance(path_str, str) or not path_str:
        return False
    try:
        current = Path(path_str).resolve()
    except OSError:
        return False
    for directory in (current, *current.parents):
        if any((directory / marker).exists() for marker in CODE_MARKERS):
            return True
    return False


def in_code_context(cwd: object, workspace_paths: object = None) -> bool:
    """True when the active workspace or working directory sits inside a coding project.

    Time Anchor is a companion/chat organ; while writing code the user does not
    want it firing on every turn. Any active workspace path or cwd that is, or
    lives under, a project marker (e.g. a git repo) is treated as a coding
    context. There the hook still records snapshots (so the reader works) but
    only speaks on a long gap, a crossed date, or a direct question about the
    time. Override with TIME_ANCHOR_FORCE=1 (treat as chat everywhere).
    """
    if os.environ.get("TIME_ANCHOR_FORCE") == "1":
        return False
    if isinstance(workspace_paths, list):
        for candidate in workspace_paths:
            if _has_code_marker(candidate):
                return True
    return _has_code_marker(cwd)


def main() -> None:
    # utf-8-sig strips a UTF-8 BOM when present and is byte-identical to utf-8
    # otherwise; Windows pipes may prepend a BOM to the hook's stdin (issue #6).
    event = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    if event.get("hookEventName") != "PreInvocation":
        raise ValueError("time-anchor hook requires PreInvocation input")
    if os.environ.get("TIME_ANCHOR_DISABLE") == "1":
        emit({})
        return
    # PreInvocation fires before every model call in a turn (0 at turn start,
    # then 1, 2, ... after tool results). Only record and speak once per user turn.
    invocation_num = event.get("invocationNum", 0)
    if invocation_num != 0:
        emit({})
        return

    conversation_id = event.get("conversationId")
    if not isinstance(conversation_id, str) or not conversation_id:
        raise ValueError("time-anchor hook requires a conversationId")
    raw_prompt = event.get("lastUserInput", "")
    if raw_prompt is None:
        raw_prompt = ""
    if not isinstance(raw_prompt, str):
        raise ValueError("time-anchor hook requires a string lastUserInput")
    prompt = raw_prompt

    code_context = in_code_context(event.get("cwd"), event.get("workspacePaths"))
    now = local_now()
    path = state_path(conversation_id, event.get("artifactDirectoryPath"))
    previous = load_previous(path)
    if previous is not None:
        previous = previous.astimezone(now.tzinfo)
    elapsed_seconds = None if previous is None else max(0.0, (now - previous).total_seconds())
    crossed_local_date = None if previous is None else previous.date() != now.date()
    payload: dict[str, object] = {
        "version": 2,
        "now_local": now.isoformat(timespec="seconds"),
        "timezone": getattr(now.tzinfo, "key", None) or now.tzname() or str(now.tzinfo),
        "utc_offset": utc_offset(now),
        "previous_local": None if previous is None else previous.isoformat(timespec="seconds"),
        "elapsed_seconds": None if elapsed_seconds is None else round(elapsed_seconds, 3),
        "elapsed_human": None if elapsed_seconds is None else elapsed_human(elapsed_seconds),
        "crossed_local_date": crossed_local_date,
    }
    write_state(path, payload)

    explicit_time = bool(
        TIME_EXPRESSION.search(prompt) or DIRECT_TIME_QUESTION.search(prompt)
    )
    significant_transition = bool(crossed_local_date) or (
        elapsed_seconds is not None and elapsed_seconds >= LONG_GAP_SECONDS
    )
    if code_context:
        direct_question = DIRECT_TIME_QUESTION.search(prompt) is not None
        if direct_question:
            additional_context = time_attention_context(payload)
        elif significant_transition:
            additional_context = ambient_context(payload)
        else:
            emit({})
            return
    else:
        if explicit_time:
            additional_context = time_attention_context(payload)
        else:
            additional_context = ambient_context(payload)
        if not significant_transition and secrets.randbelow(4) != 0:
            if not explicit_time:
                emit({})
                return

    # Antigravity PreInvocation expects strict protojson PreInvocationHookResult.
    output: dict[str, object] = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": additional_context,
                }
            }
        ]
    }
    emit(output)


if __name__ == "__main__":
    main()
