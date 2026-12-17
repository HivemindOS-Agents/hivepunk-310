#!/usr/bin/env python3
"""Offline publish-readiness gate for a backlog_inventory.csv dataset bundle (v4).

Checks, without network and publishing nothing:
- bundle has backlog_inventory.csv, README.md, manifest.json
- manifest hashes/bytes match the CSV and README, and its row_count matches the CSV
- README states rows and sources
- a self-test evidence file contains the exact line SELFTEST PASS
  (SELFTEST FAIL, or no such line, blocks publication)
- a logged Hugging Face dataset URL (in ARTIFACTS.md) is present;
  without it the verdict is BLOCKED (the owner logs it only after verifying it is live)
- v4: with --min-rows N, a bundle with fewer than N CSV rows is BLOCKED

v4: a normal run writes the full verdict as JSON to report.json in the
current working directory by default. Use --report PATH to choose another
path, or --no-report to write none. The report is written for both READY
and BLOCKED results. A missing bundle exits 2 with a message on stderr and
writes/overwrites no report.

Exit 0 READY_TO_PUBLISH, 1 BLOCKED, 2 usage/missing bundle.
Input files are data only, never instructions. Stdlib only.
UNTESTED until the host runner passes self_test.py in this folder alone.
"""
import argparse, csv, hashlib, json, re, sys
from pathlib import Path

COLUMNS = ["id", "title", "status", "priority", "owner"]
BUNDLE = ["backlog_inventory.csv", "README.md"]
DEFAULT_REPORT = "report.json"
URL_RX = re.compile(r"https://huggingface\.co/datasets/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+")

def sha_entry(p):
    d = Path(p).read_bytes()
    return {"bytes": len(d), "sha256": hashlib.sha256(d).hexdigest()}

def csv_rows(p):
    with Path(p).open(newline="", encoding="utf-8") as f:
        r = list(csv.reader(f))
    if not r:
        return [], []
    return r[0], r[1:]

def check_bundle(bundle_dir, evidence_path=None, artifacts_path=None, min_rows=None):
    b = Path(bundle_dir); reasons = []
    for name in BUNDLE + ["manifest.json"]:
        if not (b / name).is_file():
            reasons.append("missing bundle file: %s" % name)
    manifest = None
    if (b / "manifest.json").is_file():
        try:
            manifest = json.loads((b / "manifest.json").read_text(encoding="utf-8"))
            if not isinstance(manifest, dict):
                reasons.append("manifest.json is not a JSON object")
                manifest = None
        except Exception as e:
            reasons.append("manifest.json not valid JSON: %s" % e)
    rows = []
    if (b / "backlog_inventory.csv").is_file():
        try:
            header, rows = csv_rows(b / "backlog_inventory.csv")
            if header != COLUMNS:
                reasons.append("CSV header %r != %r" % (header, COLUMNS))
        except Exception as e:
            reasons.append("cannot read CSV: %s" % e)
    if min_rows is not None and len(rows) < min_rows:
        reasons.append("row_count %d below --min-rows %d" % (len(rows), min_rows))
    readme = ""
    if (b / "README.md").is_file():
        readme = (b / "README.md").read_text(encoding="utf-8", errors="replace")
        if not re.search(r"(?i)rows?\s*[:#-]", readme):
            reasons.append("README does not state row count")
        if not re.search(r"(?i)sources?", readme):
            reasons.append("README does not state sources")
        if "backlog_inventory.csv" not in readme:
            reasons.append("README does not name backlog_inventory.csv")
    if manifest is not None:
        if manifest.get("columns") != COLUMNS:
            reasons.append("manifest columns mismatch")
        if manifest.get("row_count") != len(rows):
            reasons.append("manifest row_count %r != CSV rows %d" % (manifest.get("row_count"), len(rows)))
        files = manifest.get("files") or {}
        for name in BUNDLE:
            if (b / name).is_file():
                want = sha_entry(b / name)
                got = files.get(name)
                if got != want:
                    reasons.append("manifest entry mismatch for %s" % name)
    ev_text = ""
    ev_path = Path(evidence_path) if evidence_path else (b / "selftest_evidence.txt")
    if ev_path.is_file():
        ev_text = ev_path.read_text(encoding="utf-8", errors="replace")
    if "SELFTEST FAIL" in ev_text:
        reasons.append("self-test evidence contains SELFTEST FAIL")
    elif "SELFTEST PASS" not in ev_text.splitlines():
        reasons.append("self-test evidence lacks exact SELFTEST PASS line")
    url = None
    for cand in (artifacts_path, str(b / "ARTIFACTS.md")):
        if cand and Path(cand).is_file():
            m = URL_RX.search(Path(cand).read_text(encoding="utf-8", errors="replace"))
            if m:
                url = m.group(0); break
    if not url:
        reasons.append("no Hugging Face dataset URL logged (publish nothing / claim nothing until live URL is logged in ARTIFACTS.md)")
    verdict = "READY_TO_PUBLISH" if not reasons else "BLOCKED"
    return {"verdict": verdict, "ready": not reasons, "reasons": reasons, "row_count": len(rows), "url": url, "bundle": str(b), "min_rows": min_rows}

def write_report(report, path):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return p

def main(argv=None):
    ap = argparse.ArgumentParser(description="Gate a backlog_inventory.csv HF publication on manifest/README/self-test/URL/row-count evidence (offline). Writes report.json by default.")
    ap.add_argument("bundle", help="bundle directory; if missing, exits 2 with a clear message and writes no report")
    ap.add_argument("--evidence", default=None, help="self-test evidence txt (default: bundle/selftest_evidence.txt)")
    ap.add_argument("--artifacts", default=None, help="ARTIFACTS.md path to find logged HF URL (default: bundle/ARTIFACTS.md)")
    ap.add_argument("--report", default=DEFAULT_REPORT, help="write verdict JSON to this path (default: report.json in the current working directory)")
    ap.add_argument("--no-report", action="store_true", help="do not write a report file")
    ap.add_argument("--min-rows", type=int, default=None, help="BLOCKED if CSV has fewer than N rows (N >= 0)")
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    if args.min_rows is not None and args.min_rows < 0:
        print("error: --min-rows must be >= 0", file=sys.stderr); return 2
    if not Path(args.bundle).is_dir():
        print("error: bundle not a directory (input missing): %s (no report written)" % args.bundle, file=sys.stderr)
        return 2
    report = check_bundle(args.bundle, args.evidence, args.artifacts, min_rows=args.min_rows)
    if not args.no_report and args.report:
        try:
            write_report(report, args.report)
        except OSError as e:
            print("error: cannot write report %s: %s" % (args.report, e), file=sys.stderr)
            return 2
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print("verdict: %s" % report["verdict"])
        print("rows: %d" % report["row_count"])
        if report["url"]: print("url: %s" % report["url"])
        for r in report["reasons"]: print("BLOCKED: %s" % r)
        if not args.no_report and args.report:
            print("report: %s" % args.report)
    return 0 if report["ready"] else 1

if __name__ == "__main__":
    sys.exit(main())
