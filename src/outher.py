from __future__ import annotations

from typing import Any, Iterator

import copy
import re



HEADER_RE = re.compile(r"^@(?P<path>\S+)\s*$")
OP_RE = re.compile(r"^(?P<op>WRITE|MOVE|DEL|READ)\s+\*(?P<ts>-?\d+)\*\s+(?P<body>.+?)\s*$")
BLOCK_RE = re.compile(r"<(?P<body>[^<>]*)>")



class BlkError(ValueError):
    """Raised when a .blk file is malformed."""



def set_nested(bank: dict[str, Any], dotted: str, value: Any) -> None:
    parts = dotted.split(".")
    cur = bank
    for p in parts[:-1]:
        nxt = cur.get(p)
        if not isinstance(nxt, dict):
            nxt = {}
            cur[p] = nxt

        cur = nxt

    cur[parts[-1]] = value



def get_nested(bank: dict[str, Any], dotted: str, default: Any = None) -> Any:
    cur: Any = bank
    for p in dotted.split("."):
        if not isinstance(cur, dict) or p not in cur:
            return default

        cur = cur[p]

    return cur



def del_nested(bank: dict[str, Any], dotted: str) -> bool:
    parts = dotted.split(".")
    cur: Any = bank
    for p in parts[:-1]:
        if not isinstance(cur, dict) or p not in cur:
            return False

        cur = cur[p]

    if isinstance(cur, dict) and parts[-1] in cur:
        del cur[parts[-1]]
        return True

    return False



def move_nested(bank: dict[str, Any], src: str, dst: str) -> None:
    value = get_nested(bank, src, _MISSING)
    if value is _MISSING:
        raise KeyError(f"MOVE source {src!r} does not exist")

    del_nested(bank, src)
    set_nested(bank, dst, value)



_MISSING = object()



def flatten_bank(bank: Any, prefix: str = "") -> dict[str, Any]:
    flat: dict[str, Any] = {}
    if isinstance(bank, dict):
        for k, v in bank.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            flat.update(flatten_bank(v, key))

    else:
        flat[prefix] = bank

    return flat



def unflatten_bank(flat: dict[str, Any]) -> dict[str, Any]:
    bank: dict[str, Any] = {}
    for key, value in flat.items():
        set_nested(bank, key, copy.deepcopy(value))

    return bank



def _split_blocks(body: str) -> list[str]:
    return BLOCK_RE.findall(body)



def parse_line(line: str) -> dict[str, Any] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None

    m = HEADER_RE.match(stripped)
    if m:
        return {"op": "HEADER", "path": m.group("path")}

    m = OP_RE.match(stripped)
    if not m:
        raise BlkError(f"unrecognised .blk line: {line!r}")

    op = m.group("op")
    ts = int(m.group("ts"))
    body = m.group("body")
    if op == "WRITE":
        blocks = []
        for raw in _split_blocks(body):
            if "," not in raw:
                raise BlkError(f"WRITE block missing value: <{raw}>")

            key, _, val_src = raw.partition(",")
            blocks.append((key.strip(), val_src.strip()))
        if not blocks:
            raise BlkError(f"WRITE with no blocks: {line!r}")

        return {"op": "WRITE", "ts": ts, "blocks": blocks}

    if op == "MOVE":
        raw_blocks = _split_blocks(body)
        if len(raw_blocks) != 1 or "," not in raw_blocks[0]:
            raise BlkError(f"MOVE expects a single <src, dst> block: {line!r}")

        src, _, dst = raw_blocks[0].partition(",")
        return {"op": "MOVE", "ts": ts, "src": src.strip(), "dst": dst.strip()}

    if op == "DEL":
        keys = []
        for raw in _split_blocks(body):
            keys.append(raw.split(",", 1)[0].strip())

        if not keys:
            raise BlkError(f"DEL with no keys: {line!r}")

        return {"op": "DEL", "ts": ts, "keys": keys}

    if op == "READ":
        raw_blocks = _split_blocks(body)
        if len(raw_blocks) != 1:
            raise BlkError(f"READ expects a single <key> block: {line!r}")

        return {"op": "READ", "ts": ts, "key": raw_blocks[0].split(",", 1)[0].strip()}

    raise BlkError(f"unknown op {op!r}")


def parse_blk(script: str) -> tuple[str, list[dict[str, Any]]]:
    target_path: str | None = None
    ops: list[dict[str, Any]] = []
    for raw_line in script.splitlines():
        entry = parse_line(raw_line)
        if entry is None:
            continue

        if entry["op"] == "HEADER":
            target_path = entry["path"]
            continue

        if target_path is None:
            raise BlkError("first non-comment line must be the @target header")

        ops.append(entry)

    if target_path is None:
        raise BlkError("missing @target header")

    return target_path, ops



def format_block(key: str, value: Any) -> str:
    from utils import osys
    return f"<{key}, {osys.dump_json(value, indent=None)}>"



def format_op(op: dict[str, Any]) -> str:
    kind = op["op"]
    ts = op["ts"]
    if kind == "WRITE":
        joined = " & ".join(format_block(k, v_raw) if False else format_block(k, v) for k, v in _deserialize_write(op))

        return f"WRITE *{ts}* {joined}"

    if kind == "MOVE":
        return f"MOVE *{ts}* <{op['src']}, {op['dst']}>"

    if kind == "DEL":
        return f"DEL *{ts}* " + " & ".join(f"<{k}>" for k in op["keys"])

    if kind == "READ":
        return f"READ *{ts}* <{op['key']}>"

    raise ValueError(f"unknown op {kind!r}")


def _deserialize_write(op: dict[str, Any]) -> list[tuple[str, Any]]:
    from utils import osys
    out: list[tuple[str, Any]] = []
    for key, raw in op["blocks"]:
        if isinstance(raw, str):
            try:
                value = osys.load_json(raw)

            except Exception:
                value = raw

            out.append((key, value))

        else:
            out.append((key, raw))

    return out



def serialize_header(target_path: str) -> str:
    return f"@{target_path}"



def serialize_script(target_path: str, ops: list[dict[str, Any]]) -> str:
    lines = [serialize_header(target_path)]
    lines.extend(format_op(op) for op in ops)
    return "\n".join(lines) + "\n"