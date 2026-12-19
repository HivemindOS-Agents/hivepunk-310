#!/usr/bin/env python3
"""Check that a JSON object contains all required top-level keys.

Stdlib only. Writes {"ok": bool, "missing": [str, ...]} to --out or stdout.
Exit codes: 0 = all required keys present, 1 = some missing,
2 = input file missing, unreadable, invalid JSON, or not an object.
"""
import argparse
import json
import sys
from pathlib import Path


def parse_keys(raw):
    keys = []
    for part in (raw or "").split(","):
        key = part.strip()
        if key and key not in keys:
            keys.append(key)
    return keys


def write_result(result, out_path):
    text = json.dumps(result, indent=2) + "\n"
    if out_path:
        Path(out_path).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check required keys in a JSON object.")
    parser.add_argument("--input", required=True, help="Path to input JSON file.")
    parser.add_argument("--out", default="", help="Path to write JSON result (default: stdout).")
    parser.add_argument("--keys", required=True, help="Comma-separated required top-level keys.")
    args = parser.parse_args(argv)
    required = parse_keys(args.keys)

    path = Path(args.input)
    if not path.is_file():
        write_result({"ok": False, "missing": required}, args.out)
        return 2
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        write_result({"ok": False, "missing": required}, args.out)
        return 2
    if not isinstance(data, dict):
        write_result({"ok": False, "missing": required}, args.out)
        return 2

    missing = [key for key in required if key not in data]
    write_result({"ok": not missing, "missing": missing}, args.out)
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
