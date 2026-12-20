#!/usr/bin/env python3
"""Check every path in a manifest exists. Stdlib only.

Writes {ok, missing, present} to --out.
Exit 0: all exist. 1: some missing (MISSING_INPUT). 2: unreadable.
"""
import argparse
import json
import os
import sys


def write_out(path, payload):
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check manifest paths exist.")
    ap.add_argument("--manifest", required=True, help="one path per line")
    ap.add_argument("--out", required=True, help="output JSON file")
    args = ap.parse_args(argv)
    try:
        with open(args.manifest, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        write_out(args.out, {"ok": False, "missing": [], "present": []})
        print("UNREADABLE_MANIFEST", file=sys.stderr)
        return 2
    paths = [s.strip() for s in lines if s.strip()]
    present = [p for p in paths if os.path.exists(p)]
    missing = [p for p in paths if not os.path.exists(p)]
    write_out(args.out, {"ok": not missing, "missing": missing, "present": present})
    if missing:
        print("MISSING_INPUT", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
