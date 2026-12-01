from __future__ import annotations

from typing import Any, Callable, Iterable

import tempfile
import shutil
import signal
import errno
import time
import json
import sys
import os



ENCODING = "utf-8"
BLK_EXT = ".blk"
SUPPORTED_EXT = (".json", ".yaml", ".yml")



def abspath(path: str) -> str:
    return os.path.abspath(os.path.expanduser(path))



def exists(path: str) -> bool:
    return os.path.exists(path)



def is_file(path: str) -> bool:
    return os.path.isfile(path)



def is_dir(path: str) -> bool:
    return os.path.isdir(path)



def dirname(path: str) -> str:
    return os.path.dirname(path)



def basename(path: str) -> str:
    return os.path.basename(path)



def stem(path: str) -> str:
    return os.path.splitext(path)[0]



def ext(path: str) -> str:
    return os.path.splitext(path)[1].lower()



def join(*parts: str) -> str:
    return os.path.join(*parts)



def ensure_dir(path: str) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)



def mtime(path: str) -> float:
    try:
        return os.path.getmtime(path)

    except OSError:
        return 0.0



def size(path: str) -> int:
    try:
        return os.path.getsize(path)

    except OSError:
        return 0



def list_dir(path: str) -> list[str]:
    try:
        return sorted(os.listdir(path))

    except OSError:
        return []



def read_text(path: str, default: str | None = None) -> str:
    try:
        with open(path, "r", encoding=ENCODING, errors="replace") as fh:
            return fh.read()

    except FileNotFoundError:
        if default is not None:
            return default

        raise

    except OSError as exc:

        raise OSError(f"cannot read {path!r}: {exc}") from exc



def write_text(path: str, text: str) -> None:
    ensure_dir(path)
    root = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(prefix=".backlink-", dir=root)
    try:
        with os.fdopen(fd, "w", encoding=ENCODING) as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())

        os.replace(tmp, path)

    except BaseException:
        try:
            os.remove(tmp)

        except FileNotFoundError:
            pass

        raise



def append_text(path: str, text: str) -> None:
    ensure_dir(path)
    with open(path, "a", encoding=ENCODING) as fh:
        fh.write(text)



def remove(path: str, missing_ok: bool = True) -> None:
    try:
        os.remove(path)

    except FileNotFoundError:
        if not missing_ok:
            raise



def rename(src: str, dst: str) -> None:
    os.replace(src, dst)



def copy(src: str, dst: str) -> str:
    ensure_dir(dst)
    return shutil.copy2(src, dst)



def chdir(path: str) -> None:
    os.chdir(path)



def cwd() -> str:
    return os.getcwd()




def load_json(text: str) -> Any:
    return json.loads(text)



def dump_json(obj: Any, *, indent: int | None = 2, sort: bool = False) -> str:
    return json.dumps(obj, indent=indent, sort_keys=sort, ensure_ascii=False)



def load_yaml(text: str) -> Any:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError(
            "YAML support requires PyYAML. Install with: pip install pyyaml"
        ) from exc

    return yaml.safe_load(text)



def dump_yaml(obj: Any, *, sort: bool = False) -> str:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError(
            "YAML support requires PyYAML. Install with: pip install pyyaml"
        ) from exc

    return yaml.safe_dump(obj, sort_keys=sort, allow_unicode=True)



def parse_document(path: str, text: str) -> Any:
    suffix = ext(path)
    if suffix == ".json":
        return load_json(text)

    if suffix in (".yaml", ".yml"):
        return load_yaml(text)

    raise ValueError(f"unsupported target extension {suffix!r} (expected .json/.yaml/.yml)")



def serialize_document(path: str, data: Any) -> str:
    suffix = ext(path)
    if suffix == ".json":
        return dump_json(data) + "\n"

    if suffix in (".yaml", ".yml"):
        return dump_yaml(data)

    raise ValueError(f"unsupported target extension {suffix!r}")



def read_document(path: str) -> Any:
    return parse_document(path, read_text(path))



def write_document(path: str, data: Any) -> None:
    write_text(path, serialize_document(path, data))




def now_unix() -> int:
    return int(time.time())



def monotonic() -> float:
    return time.monotonic()



def sleep(seconds: float) -> None:
    time.sleep(seconds)



def format_unix(ts: int) -> str:
    try:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
    except (OverflowError, OSError, ValueError):
        return f"<{ts}>"



def stdout(msg: str = "", end: str = "\n") -> None:
    print(msg, end=end, file=sys.stdout, flush=True)



def stderr(msg: str = "", end: str = "\n") -> None:
    print(msg, end=end, file=sys.stderr, flush=True)



def emit_output(text: str, output_path: str | None) -> None:
    if output_path:
        write_text(output_path, text)
    else:
        stdout(text, end="" if text.endswith("\n") else "\n")



def install_sigint_handler(handler: Callable[[int, Any], None]) -> None:
    signal.signal(signal.SIGINT, handler)



def ignore_sigint() -> None:
    signal.signal(signal.SIGINT, signal.SIG_IGN)



def iter_ext(directory: str, suffixes: Iterable[str]) -> list[str]:
    out: list[str] = []
    want = tuple(s.lower() for s in suffixes)
    for name in list_dir(directory):
        full = join(directory, name)
        if is_file(full) and name.lower().endswith(want):
            out.append(full)

    return out



def which(cmd: str) -> str | None:
    return shutil.which(cmd)



def make_tempdir(prefix: str = "backlink-") -> str:
    return tempfile.mkdtemp(prefix=prefix)



def rm_tree(path: str) -> None:
    shutil.rmtree(path, ignore_errors=True)