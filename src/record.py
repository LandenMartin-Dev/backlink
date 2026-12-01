"""
src/record.py — `--record / -r` mode.
"""

from __future__ import annotations

from typing import Any
from src import outher
from utils import osys

import copy


DEFAULT_ACCURACY = 2



def blk_path_for(target: str) -> str:
    return osys.stem(target) + osys.BLK_EXT



def _ensure_header(target: str) -> None:
    path = blk_path_for(target)
    if not osys.is_file(path):
        osys.write_text(path, outher.serialize_header(target) + "\n")
        return

    text = osys.read_text(path)
    if not text.lstrip().startswith("@"):
        osys.write_text(path, outher.serialize_header(target) + "\n" + text)



def _serialize_write(ts: int, updates: list[tuple[str, Any]]) -> str:
    parts = []
    for key, value in updates:
        parts.append(f"<{key}, {osys.dump_json(value, indent=None)}>")

    return f"WRITE *{ts}* " + " & ".join(parts)



def diff_banks(old: dict[str, Any], new: dict[str, Any]) -> list[tuple[str, Any]]:
    old_flat = outher.flatten_bank(old)
    new_flat = outher.flatten_bank(new)
    updates: list[tuple[str, Any]] = []
    for key, value in new_flat.items():
        if key not in old_flat or old_flat[key] != value:
            updates.append((key, copy.deepcopy(value)))

    return updates



def _read_bank(target: str) -> dict[str, Any]:
    if not osys.is_file(target):
        return {}

    try:
        data = osys.read_document(target)

    except Exception:
        return {}

    return data if isinstance(data, dict) else {}



def run(
    target: str,
    accuracy: int = DEFAULT_ACCURACY,
    *,
    max_seconds: float | None = None,
) -> int:
    if not osys.is_file(target):
        osys.stderr(f"error: target not found: {target}")
        return 2

    if accuracy <= 0:
        osys.stderr("error: --accuracy must be a positive integer")
        return 2

    interval = 1.0 / accuracy
    _ensure_header(target)
    last = _read_bank(target)
    started = osys.monotonic()

    try:
        while True:
            if max_seconds is not None and osys.monotonic() - started >= max_seconds:
                return 0

            osys.sleep(interval)
            current = _read_bank(target)
            if current != last:
                ts = osys.now_unix()
                updates = diff_banks(last, current)
                old_flat = outher.flatten_bank(last)
                new_flat = outher.flatten_bank(current)
                for key in old_flat:
                    if key not in new_flat:
                        updates.append((key, None))

                if updates:
                    line = _serialize_write(ts, updates)
                    osys.append_text(blk_path_for(target), line + "\n")

                last = current

    except KeyboardInterrupt:
        osys.stdout("\nrecord stopped.")
        return 0