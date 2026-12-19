#!/usr/bin/env python3
"""Offline CSV header check (stdlib only)."""
import argparse, csv, json, sys
from pathlib import Path

def check(csv_path, expected):
    if not Path(csv_path).is_file():
        return {"ok": False, "header": [], "missing": expected, "extra": []}, 2
    with open(csv_path, newline="", encoding="utf-8") as f:
        header = next(csv.reader(f), [])
    header = [h.strip() for h in header]
    missing = [c for c in expected if c not in header]
    extra = [c for c in header if c not in expected]
    return {"ok": not missing and not extra, "header": header,
            "missing": missing, "extra": extra}, (0 if not missing and not extra else 1)

def main(argv=None):
    ap = argparse.ArgumentParser(description="Check a CSV header against --expected a,b,c")
    ap.add_argument("--csv", required=True, help="CSV file to read")
    ap.add_argument("--expected", required=True, help="Comma-separated expected header")
    ap.add_argument("--out", help="Write JSON report here (default: stdout)")
    args = ap.parse_args(argv)
    expected = [c.strip() for c in args.expected.split(",") if c.strip()]
    report, code = check(args.csv, expected)
    text = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return code

if __name__ == "__main__":
    sys.exit(main())
