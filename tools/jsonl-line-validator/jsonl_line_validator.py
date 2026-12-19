#!/usr/bin/env python3
"""Validate each non-empty line of a JSONL file as JSON (offline, stdlib only).

Usage:
    python3 jsonl_line_validator.py INPUT.jsonl [--report REPORT.json]

Report JSON fields:
    input, total, valid, invalid, blank_lines, errors
    total counts non-empty lines checked; blank lines are skipped, not errors.
    errors is a list of {"line": <1-based line number, "error": <message>,
    "text": <first 120 chars of the line>}.

Exit codes:
    0  every non-empty line is valid JSON
    1  at least one non-empty line is invalid JSON
    2  input file is missing / unreadable, or bad usage
"""
import argparse
import json
import sys
from pathlib import Path


def validate_file(input_path):
    text = Path(input_path).read_text(encoding="utf-8")
    total = 0
    valid = 0
    blank_lines = 0
    errors = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if raw.strip() == "":
            blank_lines += 1
            continue
        total += 1
        try:
            json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append({
                "line": lineno,
                "error": f"{exc.msg} at column {exc.colno}",
                "text": raw[:120],
            })
        else:
            valid += 1
    return {
        "input": str(input_path),
        "total": total,
        "valid": valid,
        "invalid": total - valid,
        "blank_lines": blank_lines,
        "errors": errors,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate JSONL lines offline.")
    parser.add_argument("input", help="Path to the .jsonl input file")
    parser.add_argument("--report", default="report.json",
                        help="Path to write the JSON report (default: report.json)")
    args = parser.parse_args(argv)

    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"error: input file not found: {args.input}", file=sys.stderr)
        return 2
    try:
        report = validate_file(input_path)
    except OSError as exc:
        print(f"error: cannot read input file: {exc}", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"error: input is not valid UTF-8: {exc}", file=sys.stderr)
        return 2

    try:
        Path(args.report).write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        print(f"error: cannot write report: {exc}", file=sys.stderr)
        return 2

    print(f"total={report['total']} valid={report['valid']} "
          f"invalid={report['invalid']} blank_lines={report['blank_lines']}")
    return 1 if report["invalid"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
