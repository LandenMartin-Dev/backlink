#!/usr/bin/env python3
from __future__ import annotations

from src import reconstruct, record
from utils import osys

import argparse
import sys



VERSION = "1.0.0"
ACCURACY_MIN = 1
ACCURACY_MAX = 1000



def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="backlink",
        description="History for JSON/YAML config files.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    p.add_argument("--version", action="version", version=f"backlink {VERSION}")

    mode = p.add_mutually_exclusive_group()
    mode.add_argument("-r", "--record", action="store_true", help="watch <target> and append timestamped deltas to <stem>.blk")
    mode.add_argument("-w", "--reconstruct", action="store_true", help="replay <stem>.blk for <target> at or before a timestamp")

    p.add_argument("target", metavar="target", help="path to the .json / .yaml target file")
    p.add_argument("-t", "--time", type=int, default=None, help="(reconstruct) unix timestamp; omitted = latest, wrong value = closest available time")
    p.add_argument("-a", "--accuracy", type=int, default=record.DEFAULT_ACCURACY, help="(record) polls per second")
    p.add_argument("-o", "--output", default=None, help="write final JSON/YAML to this path instead of stdout")

    return p



def _validate(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if not (args.record or args.reconstruct): 
        parser.error("one of --record/-r or --reconstruct/-w is required")

    if args.record and args.reconstruct: 
        parser.error("--record and --reconstruct are mutually exclusive")

    if args.record and args.time is not None: 
        parser.error("--time is only valid with --reconstruct")

    if args.reconstruct and args.accuracy != record.DEFAULT_ACCURACY: 
        parser.error("--accuracy is only valid with --record")

    if args.record and not (ACCURACY_MIN <= args.accuracy <= ACCURACY_MAX):
        parser.error(f"--accuracy must be between {ACCURACY_MIN} and {ACCURACY_MAX}")

    if args.target is None:
        parser.error("target is required")

    if osys.ext(args.target) not in osys.SUPPORTED_EXT:
        parser.error(
            f"unsupported target extension {osys.ext(args.target)!r}; "
            f"expected one of {', '.join(osys.SUPPORTED_EXT)}"
        )



def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    _validate(args, parser)

    target = osys.abspath(args.target)
    if not osys.is_file(target):
        osys.stderr(f"error: target not found: {args.target}")
        return 2

    if args.reconstruct:
        return reconstruct.run(target, args.time, args.output)

    return record.run(target, args.accuracy)


if __name__ == "__main__":
    sys.exit(main())