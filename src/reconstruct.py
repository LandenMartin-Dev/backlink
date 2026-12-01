from __future__ import annotations

from typing import Any
from src import outher
from utils import osys

import copy



def blk_path_for(target: str) -> str:
    return osys.stem(target) + osys.BLK_EXT



def load_ops(target: str) -> tuple[str, list[dict[str, Any]]]:
    path = blk_path_for(target)
    if not osys.is_file(path):
        raise FileNotFoundError(f"no .blk file found for target {target!r} (looked for {path!r})")

    return outher.parse_blk(osys.read_text(path))



def available_times(ops: list[dict[str, Any]]) -> list[int]:
    return sorted({op["ts"] for op in ops})



def closest_time(times: list[int], wanted: int) -> int:
    return min(times, key=lambda t: (abs(t - wanted), t))



def replay(ops: list[dict[str, Any]], until: int) -> dict[str, Any]:
    bank: dict[str, Any] = {}
    for op in ops:
        if op["ts"] > until:
            break

        _apply(bank, op)

    return bank



def _apply(bank: dict[str, Any], op: dict[str, Any]) -> None:
    kind = op["op"]
    if kind == "WRITE":
        for key, value in outher._deserialize_write(op):
            outher.set_nested(bank, key, copy.deepcopy(value))

    elif kind == "MOVE":
        outher.move_nested(bank, op["src"], op["dst"])

    elif kind == "DEL":
        for key in op["keys"]:
            outher.del_nested(bank, key)

    elif kind == "READ":
        pass

    else:
        raise ValueError(f"unknown op {kind!r}")



def reconstruct(
    target: str,
    until_time: int | None = None,
    *,
    announce_closest: bool = True,
) -> tuple[dict[str, Any], int]:
    header_path, ops = load_ops(target)
    if header_path != target and osys.basename(header_path) != osys.basename(target):
        pass

    times = available_times(ops)
    if not times:
        raise ValueError("cannot reconstruct: .blk contains no timestamped operations")

    if until_time is None:
        resolved = times[-1]

    elif until_time in times:
        resolved = until_time

    else:
        resolved = closest_time(times, until_time)
        if announce_closest:
            osys.stdout(f"Closest unix time is {resolved}")

    bank = replay(ops, resolved)
    return bank, resolved



def run(target: str, until_time: int | None, output_path: str | None) -> int:
    try:
        bank, _ = reconstruct(target, until_time)

    except FileNotFoundError as exc:
        osys.stderr(f"error: {exc}")
        return 2

    except (outher.BlkError, ValueError) as exc:
        osys.stderr(f"error: {exc}")
        return 2

    text = osys.serialize_document(target, bank)
    osys.emit_output(text, output_path)
    return 0