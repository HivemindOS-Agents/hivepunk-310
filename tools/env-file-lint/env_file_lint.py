#!/usr/bin/env python3
"""Offline .env file linter (stdlib only).

Reads a file, ignoring blank lines and #-comment lines, and reports
missing '=', empty/invalid keys, and duplicate keys.
Writes JSON {ok, total, issues} to --out.
Exits 0 clean, 1 issues found, 2 input file missing.
"""
import argparse
import json
import re
import sys
from pathlib import Path

KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def lint_text(text):
    issues = []
    seen = {}
    total = 0
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        total += 1
        body = line
        if body.startswith("export "):
            body = body[len("export "):].strip()
        if "=" not in body:
            issues.append({"line": lineno, "type": "missing_equals",
                           "message": "line has no '='"})
            continue
        key = body.split("=", 1)[0].strip()
        if not key:
            issues.append({"line": lineno, "type": "empty_key",
                           "message": "key before '=' is empty"})
        elif not KEY_RE.match(key):
            issues.append({"line": lineno, "type": "invalid_key",
                           "message": "invalid key: %s" % key})
        elif key in seen:
            issues.append({"line": lineno, "type": "duplicate_key",
                           "message": "duplicate key: %s (first on line %d)" % (key, seen[key])})
        else:
            seen[key] = lineno
    return {"ok": not issues, "total": total, "issues": issues}


def main(argv=None):
    p = argparse.ArgumentParser(description="Lint a .env file offline.")
    p.add_argument("--input", required=True, help="path to .env file")
    p.add_argument("--out", required=True, help="path to write JSON report")
    args = p.parse_args(argv)
    inp = Path(args.input)
    if not inp.is_file():
        report = {"ok": False, "total": 0,
                  "issues": [{"line": 0, "type": "missing_file",
                              "message": "input file not found: %s" % inp}]}
        Path(args.out).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return 2
    report = lint_text(inp.read_text(encoding="utf-8"))
    Path(args.out).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
