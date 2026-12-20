#!/usr/bin/env python3
"""Count lines ending in a space or tab.

Stdlib only. Reads --input, writes JSON {ok, trailing_lines} to --out.
Exit 0 if input is readable, 2 if it is missing or unreadable.
ok is True only when trailing_lines is 0.
"""
import argparse
import json
import sys
from pathlib import Path


def count_trailing_lines(text):
    if text == "":
        return 0
    lines = text.splitlines()
    return sum(1 for line in lines if line.endswith((" ", "\t")))


def write_out(out_path, payload):
    out = Path(out_path)
    if out.parent and str(out.parent) != "":
        out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Count lines with trailing space/tab.")
    parser.add_argument("--input", required=True, help="input file to check")
    parser.add_argument("--out", required=True, help="output JSON file")
    args = parser.parse_args(argv)

    try:
        text = Path(args.input).read_text(encoding="utf-8", errors="replace")
    except OSError:
        write_out(args.out, {"ok": False, "trailing_lines": 0})
        return 2

    trailing = count_trailing_lines(text)
    write_out(args.out, {"ok": trailing == 0, "trailing_lines": trailing})
    return 0


if __name__ == "__main__":
    sys.exit(main())
