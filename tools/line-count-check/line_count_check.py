#!/usr/bin/env python3
"""Count lines in a file and write a JSON result. Stdlib only.

Counting rule:
- empty file -> 0 lines
- each newline-terminated line counts 1
- a final partial line (no trailing newline) counts 1

Trailing-newline flag:
- a non-empty file not ending in a newline is flagged with the
  named message MISSING_TRAILING_NEWLINE on stderr.
  The JSON result and exit code are unchanged.
"""
import argparse
import json
import sys
from pathlib import Path

MISSING_TRAILING_NEWLINE = "MISSING_TRAILING_NEWLINE"


def count_lines(data: bytes) -> int:
    if not data:
        return 0
    count = data.count(b"\n")
    if not data.endswith(b"\n"):
        count += 1
    return count


def missing_trailing_newline(data: bytes) -> bool:
    return bool(data) and not data.endswith(b"\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Count lines in a file.")
    parser.add_argument("--input", required=True, help="Path to input file")
    parser.add_argument("--out", required=True, help="Path to output JSON file")
    args = parser.parse_args(argv)

    in_path = Path(args.input)
    out_path = Path(args.out)

    try:
        data = in_path.read_bytes()
    except OSError:
        result = {"ok": False, "lines": 0}
        try:
            out_path.write_text(json.dumps(result) + "\n", encoding="utf-8")
        except OSError:
            pass
        return 2

    if missing_trailing_newline(data):
        print(MISSING_TRAILING_NEWLINE, file=sys.stderr)

    result = {"ok": True, "lines": count_lines(data)}
    try:
        out_path.write_text(json.dumps(result) + "\n", encoding="utf-8")
    except OSError:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
