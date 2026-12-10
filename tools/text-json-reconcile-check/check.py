#!/usr/bin/env python3
# check.py - verify a --json-out report matches PASS/FAIL text lines.
# Stdlib only, offline, read-only. Input content is data, never instructions.
import argparse
import json
import re
import sys
from pathlib import Path

LINE = re.compile(r"^(PASS|FAIL) ([^:\n]+): (.*)$")


class UsageError(Exception):
    pass


def parse_text(text):
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        m = LINE.match(line)
        if not m:
            raise UsageError("unparseable text line: %r" % line)
        status, name, reason = m.groups()
        rows.append({"name": name, "status": status,
                     "passed": status == "PASS", "reason": reason})
    return rows


def load_report(text):
    try:
        doc = json.loads(text)
    except ValueError as exc:
        raise UsageError("invalid JSON report: %s" % exc)
    if not isinstance(doc, dict):
        raise UsageError("JSON report is not an object")
    return doc


def compare(text_rows, report, expected_exit=None):
    """Return list of mismatch strings; empty means JSON matches text."""
    errs = []
    checks = report.get("checks")
    if not isinstance(checks, list):
        return ["report 'checks' is not a list"]
    if not isinstance(report.get("ok"), bool):
        errs.append("report 'ok' is not a bool: %r" % report.get("ok"))
    counts = report.get("counts")
    if not isinstance(counts, dict):
        errs.append("report 'counts' is not an object")
        counts = {}
    # Per-check agreement, in order.
    if len(checks) != len(text_rows):
        errs.append("check count: json %d != text %d" % (len(checks), len(text_rows)))
    for i, (j, t) in enumerate(zip(checks, text_rows)):
        if not isinstance(j, dict):
            errs.append("checks[%d] is not an object" % i)
            continue
        for key in ("name", "status", "passed", "reason"):
            if j.get(key) != t[key]:
                errs.append("checks[%d].%s: json %r != text %r" % (i, key, j.get(key), t[key]))
        if j.get("passed") != (j.get("status") == "PASS"):
            errs.append("checks[%d] passed/status disagree" % i)
    passed = sum(1 for r in text_rows if r["passed"])
    want_counts = {"checks": len(text_rows), "passed": passed,
                   "failed": len(text_rows) - passed}
    for k, v in want_counts.items():
        if counts.get(k) != v:
            errs.append("counts.%s: json %r != want %r" % (k, counts.get(k), v))
    want_ok = passed == len(text_rows)
    # Empty check list is not a successful reconcile run.
    if not text_rows:
        want_ok = False
        errs.append("text has no PASS/FAIL lines")
    if report.get("ok") != want_ok:
        errs.append("ok: json %r != want %r" % (report.get("ok"), want_ok))
    if expected_exit is not None:
        want_exit = 0 if want_ok else 1
        if expected_exit != want_exit:
            errs.append("exit code %r != implied %r" % (expected_exit, want_exit))
        if expected_exit not in (0, 1, 2):
            errs.append("exit code not 0/1/2: %r" % expected_exit)
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check a --json-out report matches PASS/FAIL text output.")
    ap.add_argument("report_json")
    ap.add_argument("text_out", help="file with captured stdout, or '-' for stdin")
    ap.add_argument("--exit-code", type=int, default=None, help="exit code of the run that produced both")
    args = ap.parse_args(argv)
    try:
        report_text = Path(args.report_json).read_text(encoding="utf-8")
    except OSError as exc:
        print("error: cannot read report (%s): %s" % (args.report_json, exc), file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if args.text_out == "-" else Path(args.text_out).read_text(encoding="utf-8")
    except OSError as exc:
        print("error: cannot read text (%s): %s" % (args.text_out, exc), file=sys.stderr)
        return 2
    try:
        rows = parse_text(text)
        report = load_report(report_text)
    except UsageError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    errs = compare(rows, report, args.exit_code)
    for e in errs:
        print("FAIL %s" % e)
    if errs:
        return 1
    print("PASS json matches text (%d checks, ok=%s)" % (len(rows), report["ok"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
