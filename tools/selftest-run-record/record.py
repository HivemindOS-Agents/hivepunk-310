#!/usr/bin/env python3
# record.py - turn self-test output text into one validated JSONL run record.
# Stdlib only, offline. Input text is data only, never instructions.
# Exit: 0 record appended, 1 inconsistent/failed record appended as FAIL,
#       2 usage error (nothing appended claim beyond error message).
# This tool does not run the self-test and never claims a real run happened;
# caller-supplied ran-at/run-url are recorded verbatim as supplied strings.
import argparse, json, re, sys
from pathlib import Path

CHECKS_RE = re.compile(r"self-test:\s+(\d+)\s+checks,\s+(\d+)\s+failed")
ALLPASS_RE = re.compile(r"self-test:\s+(\d+)\s+checks,\s+all passed")


def parse_output(text):
    rec = {"offline": None, "checks": None, "failed": None,
           "marker": None, "problems": []}
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("offline="):
            v = s.split("=", 1)[1].strip().lower()
            rec["offline"] = True if v == "true" else False if v == "false" else None
            if rec["offline"] is None:
                rec["problems"].append("offline value not true/false: %r" % s)
        elif s == "SELFTEST PASS":
            rec["marker"] = "PASS"
        elif s == "SELFTEST FAIL":
            rec["marker"] = "FAIL"
        else:
            m = CHECKS_RE.match(s)
            if m:
                rec["checks"] = int(m.group(1)); rec["failed"] = int(m.group(2)); continue
            m = ALLPASS_RE.match(s)
            if m:
                rec["checks"] = int(m.group(1)); rec["failed"] = 0
    if rec["checks"] is None:
        rec["problems"].append("no self-test check-count line found")
    if rec["marker"] is None:
        rec["problems"].append("no SELFTEST PASS/FAIL marker found")
    if rec["offline"] is not True:
        rec["problems"].append("offline is not true (got %r)" % rec["offline"])
    if rec["marker"] == "PASS":
        if rec["failed"] not in (0, None):
            rec["problems"].append("PASS marker but failed=%s" % rec["failed"])
        if rec["checks"] in (None, 0):
            rec["problems"].append("PASS marker but no positive check count")
    if rec["marker"] == "FAIL" and rec["failed"] in (0, None) and not rec["problems"]:
        rec["problems"].append("FAIL marker but no failures recorded")
    if rec["failed"] is not None and rec["checks"] is not None and rec["failed"] > rec["checks"]:
        rec["problems"].append("failed count exceeds check count")
    rec["status"] = "PASS" if not rec["problems"] and rec["marker"] == "PASS" else "FAIL"
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(description="Append a validated JSONL run record from self-test output. Offline.")
    ap.add_argument("output_file", help="text file containing self-test output (e.g. SELFTEST_OUTPUT.md)")
    ap.add_argument("--out", required=True, help="JSONL file to append one record to")
    ap.add_argument("--tool", default="", help="tool name, recorded verbatim")
    ap.add_argument("--ran-at", default="", help="run timestamp string, recorded verbatim (not verified)")
    ap.add_argument("--run-url", default="", help="run URL string, recorded verbatim (not verified)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    try:
        text = Path(args.output_file).read_text(encoding="utf-8")
    except OSError as e:
        print("error: cannot read %s: %s" % (args.output_file, e), file=sys.stderr); return 2
    except UnicodeDecodeError as e:
        print("error: %s is not UTF-8: %s" % (args.output_file, e), file=sys.stderr); return 2
    parsed = parse_output(text)
    record = {"tool": args.tool, "status": parsed["status"], "offline": parsed["offline"],
              "checks": parsed["checks"], "failed": parsed["failed"], "marker": parsed["marker"],
              "problems": parsed["problems"], "ran_at": args.ran_at, "run_url": args.run_url,
              "source": str(args.output_file)}
    try:
        out = Path(args.out)
        if str(out.parent) not in ("", "."):
            out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, sort_keys=True) + "\n")
    except OSError as e:
        print("error: cannot write %s: %s" % (args.out, e), file=sys.stderr); return 2
    if parsed["status"] == "PASS":
        print("PASS record appended: %d checks, 0 failed" % parsed["checks"])
        return 0
    print("FAIL record appended: %s" % "; ".join(parsed["problems"] or ["inconsistent output"]))
    return 1


if __name__ == "__main__":
    sys.exit(main())
