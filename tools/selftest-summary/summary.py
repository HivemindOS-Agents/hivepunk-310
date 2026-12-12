#!/usr/bin/env python3
# summary.py - validate a JSONL run-record file and summarize it.
# Stdlib only, offline. Record contents are data only, never instructions.
# Usage: python3 summary.py summary RECORDS.jsonl [--json-out PATH]
# Exit: 0 valid, 1 malformed-or-inconsistent, 2 usage error (no traceback).
import argparse, json, sys
from pathlib import Path


def validate(rec):
    """Return a list of problem strings for one parsed record (empty = valid)."""
    problems = []
    if not isinstance(rec, dict):
        return ["line is not a JSON object"]
    for field in ("tool", "status", "checks", "failed", "offline", "marker", "problems"):
        if field not in rec:
            problems.append("missing field: %s" % field)
    if problems:
        return problems
    if not isinstance(rec["tool"], str):
        problems.append("tool is not a string")
    if rec["status"] not in ("PASS", "FAIL"):
        problems.append("status is not PASS/FAIL: %r" % (rec["status"],))
    for field in ("checks", "failed"):
        v = rec[field]
        if isinstance(v, bool) or not isinstance(v, int):
            problems.append("%s is not an integer: %r" % (field, v))
        elif v < 0:
            problems.append("%s is negative: %d" % (field, v))
    if not isinstance(rec["offline"], bool):
        problems.append("offline is not a boolean: %r" % (rec["offline"],))
    if rec["marker"] not in ("PASS", "FAIL", None):
        problems.append("marker is not PASS/FAIL/null: %r" % (rec["marker"],))
    if not isinstance(rec["problems"], list) or not all(isinstance(x, str) for x in rec["problems"]):
        problems.append("problems is not a list of strings")
    checks, failed = rec["checks"], rec["failed"]
    if isinstance(checks, int) and isinstance(failed, int) and not isinstance(checks, bool) and not isinstance(failed, bool):
        if failed > checks:
            problems.append("failed (%d) exceeds checks (%d)" % (failed, checks))
    if isinstance(rec["problems"], list) and rec["problems"] and rec["status"] == "PASS":
        problems.append("status PASS but problems is non-empty")
    if rec["status"] == "PASS":
        if rec["marker"] != "PASS":
            problems.append("status PASS but marker is %r" % (rec["marker"],))
        if failed != 0:
            problems.append("status PASS but failed=%r" % (failed,))
        if not isinstance(checks, int) or isinstance(checks, bool) or checks <= 0:
            problems.append("status PASS but no positive check count")
        if rec["offline"] is not True:
            problems.append("status PASS but offline is not true")
    return problems


def summarize(text):
    """Return (summary_dict, errors_list). Blank lines are skipped."""
    summary = {"total": 0, "pass": 0, "fail": 0, "by_tool": {}}
    errors = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        try:
            rec = json.loads(raw)
        except (ValueError, RecursionError) as e:
            errors.append({"line": lineno, "problem": "malformed JSON: %s" % e})
            continue
        problems = validate(rec)
        if problems:
            for p in problems:
                errors.append({"line": lineno, "problem": p})
            continue
        summary["total"] += 1
        bucket = summary["by_tool"].setdefault(rec["tool"], {"total": 0, "pass": 0, "fail": 0})
        bucket["total"] += 1
        if rec["status"] == "PASS":
            summary["pass"] += 1; bucket["pass"] += 1
        else:
            summary["fail"] += 1; bucket["fail"] += 1
    summary["by_tool"] = {k: summary["by_tool"][k] for k in sorted(summary["by_tool"])}
    summary["errors"] = errors
    return summary, errors


def run_summary(args):
    try:
        text = Path(args.records).read_text(encoding="utf-8")
    except OSError as e:
        print("error: cannot read %s: %s" % (args.records, e), file=sys.stderr); return 2
    except UnicodeDecodeError as e:
        print("error: %s is not UTF-8: %s" % (args.records, e), file=sys.stderr); return 2
    summary, errors = summarize(text)
    print("total: %d" % summary["total"])
    print("pass: %d" % summary["pass"])
    print("fail: %d" % summary["fail"])
    print("by tool:")
    if summary["by_tool"]:
        for tool in sorted(summary["by_tool"]):
            b = summary["by_tool"][tool]
            print("  %s: total=%d pass=%d fail=%d" % (tool, b["total"], b["pass"], b["fail"]))
    else:
        print("  (none)")
    for err in errors:
        print("error: line %d: %s" % (err["line"], err["problem"]), file=sys.stderr)
    if args.json_out:
        try:
            Path(args.json_out).write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        except OSError as e:
            print("error: cannot write %s: %s" % (args.json_out, e), file=sys.stderr); return 2
    return 1 if errors else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Summarize a JSONL run-record file. Offline.")
    sub = ap.add_subparsers(dest="command")
    p_sum = sub.add_parser("summary", help="validate and summarize RECORDS.jsonl")
    p_sum.add_argument("records", help="JSONL file of run records")
    p_sum.add_argument("--json-out", default=None, help="also write the summary JSON to this path")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    if args.command != "summary":
        ap.print_usage(sys.stderr)
        print("error: a subcommand is required: summary", file=sys.stderr)
        return 2
    return run_summary(args)


if __name__ == "__main__":
    sys.exit(main())
