from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path


BASE_DIR = Path.home() / "Documents" / "Antigravity" / ".time-anchor"
STATE_DIR = BASE_DIR / "conversations"
GLOBAL_CORTEX_LOG = BASE_DIR / "temporal-cortex.jsonl"
TEMPORAL_CORTEX_CUE = (
    "Let this time check update your understanding of the moment. "
    "If the temporal facts change what this situation means, let that change naturally shape your response."
)


def session_key(conversation_id: str) -> str:
    return hashlib.sha256(conversation_id.encode("utf-8")).hexdigest()


def resolve_snapshot(
    conversation_id: str | None = None,
    artifact_dir: str | None = None,
) -> tuple[Path, str]:
    """Locate the current Antigravity conversation's snapshot and hash.

    Antigravity exports ``ANTIGRAVITY_CONVERSATION_ID`` and
    ``ANTIGRAVITY_APP_DATA_DIR`` to commands it runs, matching the
    ``conversationId`` and ``artifactDirectoryPath`` received by the
    ``PreInvocation`` hook. Reading from the conversation's own ``scratch``
    folder works inside Antigravity's standard sandbox without prompting.
    There is deliberately no fallback to another conversation's snapshot.
    """
    conv_id = conversation_id or os.environ.get("ANTIGRAVITY_CONVERSATION_ID")
    if not conv_id:
        raise SystemExit(
            "Active Time Anchor requires ANTIGRAVITY_CONVERSATION_ID (or --conversation-id)."
        )

    candidates: list[Path] = []
    if artifact_dir:
        candidates.append(Path(artifact_dir) / "scratch" / ".time-anchor" / "snapshot.json")
    else:
        app_data_dir = os.environ.get("ANTIGRAVITY_APP_DATA_DIR")
        if app_data_dir:
            candidates.append(
                Path(app_data_dir) / "brain" / conv_id / "scratch" / ".time-anchor" / "snapshot.json"
            )
    candidates.append(STATE_DIR / f"{session_key(conv_id)}.json")

    for path in candidates:
        try:
            if path.exists():
                return path, session_key(conv_id)
        except OSError:
            continue

    raise SystemExit(
        "Time Anchor hook snapshot for this conversation is unavailable. "
        "Make sure the Time Anchor plugin is installed and enabled in Antigravity, "
        "then send one more message so its PreInvocation hook can write the snapshot."
    )


def utc_offset(value: datetime) -> str:
    total_minutes = int(value.utcoffset().total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "-"
    hours, minutes = divmod(abs(total_minutes), 60)
    return f"{sign}{hours:02d}:{minutes:02d}"


def crossed_local_date(previous_local: object, current_local: str) -> bool | None:
    if not isinstance(previous_local, str):
        return None
    previous = datetime.fromisoformat(previous_local)
    current = datetime.fromisoformat(current_local)
    return previous.date() != current.date()


def append_cortex_observation(
    snapshot_path: Path,
    conversation_hash: str,
    payload: dict[str, object],
) -> None:
    observation = {
        "conversation_hash": conversation_hash,
        "checked_at_local": payload["now_local"],
        "user_prompt_local": payload["user_prompt_local"],
        "elapsed_seconds": payload["elapsed_seconds"],
        "crossed_local_date": payload["crossed_local_date"],
        "snapshot_age_seconds": payload["snapshot_age_seconds"],
    }
    line = json.dumps(observation, ensure_ascii=False, separators=(",", ":")) + "\n"
    targets = [snapshot_path.parent / "temporal-cortex.jsonl"]
    if GLOBAL_CORTEX_LOG != targets[0]:
        targets.append(GLOBAL_CORTEX_LOG)
    for target in targets:
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(line)
        except OSError:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Active Time Anchor reader for Antigravity.")
    parser.add_argument("--conversation-id", help="Override ANTIGRAVITY_CONVERSATION_ID.")
    parser.add_argument("--artifact-dir", help="Override the conversation artifact directory.")
    args = parser.parse_args()

    path, conversation_hash = resolve_snapshot(
        conversation_id=args.conversation_id,
        artifact_dir=args.artifact_dir,
    )

    snapshot = json.loads(path.read_text(encoding="utf-8"))
    if snapshot.get("version") != 2 or not isinstance(snapshot.get("now_local"), str):
        raise SystemExit(f"Invalid Time Anchor hook snapshot: {path}")

    prompt_time = datetime.fromisoformat(snapshot["now_local"])
    looked_at = datetime.now(prompt_time.tzinfo)
    payload: dict[str, object] = {
        "now_local": looked_at.isoformat(timespec="seconds"),
        "timezone": snapshot.get("timezone"),
        "utc_offset": utc_offset(looked_at),
        "user_prompt_local": snapshot["now_local"],
        "previous_local": snapshot.get("previous_local"),
        "elapsed_seconds": snapshot.get("elapsed_seconds"),
        "elapsed_human": snapshot.get("elapsed_human"),
        "crossed_local_date": crossed_local_date(
            snapshot.get("previous_local"),
            snapshot["now_local"],
        ),
        "snapshot_age_seconds": round(max(0.0, (looked_at - prompt_time).total_seconds()), 3),
        "state_path": str(path),
        "source": "active read of the current conversation's hook snapshot",
        "temporal_cortex": TEMPORAL_CORTEX_CUE,
    }
    append_cortex_observation(path, conversation_hash, payload)
    print(json.dumps(payload, ensure_ascii=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
