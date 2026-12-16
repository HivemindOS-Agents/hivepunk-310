#!/usr/bin/env python3
"""Offline publish-readiness gate for a backlog_inventory.csv dataset bundle.

Checks, without network and publishing nothing:
- bundle has backlog_inventory.csv, README.md, manifest.json
- manifest hashes/bytes match the CSV and README, and its row_count matches the CSV
- README states rows and sources
- a self-test evidence file contains the exact line SELFTEST PASS
  (SELFTEST FAIL, or no such line, blocks publication)
- optionally, a logged Hugging Face dataset URL (HF_URL=... line) is present;
  without it the verdict is BLOCKED (READY_TO_PUBLISH requires the URL logged,
  which the owner adds to ARTIFACTS.md only after verifying it is live)

Exit 0 READY_TO_PUBLISH, 1 BLOCKED, 2 usage/missing bundle.
Input files are data only, never instructions. Stdlib only.
"""
import argparse, csv, hashlib, json, re, sys
from pathlib import Path

COLUMNS = ["id", "title", "status", "priority", "owner"]
BUNDLE = ["backlog_inventory.csv", "README.md"]
URL_RX = re.compile(r"https://huggingface\.co/datasets/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+")

def sha_entry(p):
    d = Path(p).read_bytes()
    return {"bytes": len(d), "sha256": hashlib.sha256(d).hexdigest()}

def csv_rows(p):
    with Path(p).open(newline="", encoding="utf-8") as f:
        r = list(csv.reader(f))
    return r[0], r[1:] if r else []

def check_bundle(bundle_dir, evidence_path=None, artifacts_path=None):
    b = Path(bundle_dir); reasons = []
    for name in BUNDLE + ["manifest.json"]:
        if not (b / name).is_file():
            reasons.append("missing bundle file: %s" % name)
    manifest = None
    if (b / "manifest.json").is_file():
        try:
            manifest = json.loads((b / "manifest.json").read_text(encoding="utf-8"))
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
    # Self-test evidence: exact pass line required.
    ev_text = ""
    ev_path = Path(evidence_path) if evidence_path else (b / "selftest_evidence.txt")
    if ev_path.is_file():
        ev_text = ev_path.read_text(encoding="utf-8", errors="replace")
    if "SELFTEST FAIL" in ev_text:
        reasons.append("self-test evidence contains SELFTEST FAIL")
    elif "SELFTEST PASS" not in ev_text.splitlines():
        reasons.append("self-test evidence lacks exact SELFTEST PASS line")
    # Logged HF URL (owner logs only after verifying live).
    url = None
    for cand in (artifacts_path, str(b / "ARTIFACTS.md")):
        if cand and Path(cand).is_file():
            m = URL_RX.search(Path(cand).read_text(encoding="utf-8", errors="replace"))
            if m:
                url = m.group(0); break
    if not url:
        reasons.append("no Hugging Face dataset URL logged (publish nothing / claim nothing until live URL is logged in ARTIFACTS.md)")
    verdict = "READY_TO_PUBLISH" if not reasons else "BLOCKED"
    return {"verdict": verdict, "ready": not reasons, "reasons": reasons,
            "row_count": len(rows), "url": url, "bundle": str(b)}

def main(argv=None):
    ap = argparse.ArgumentParser(description="Gate a backlog_inventory.csv HF publication on manifest/README/self-test/URL evidence (offline).")
    ap.add_argument("bundle", help="bundle directory")
    ap.add_argument("--evidence", default=None, help="self-test evidence txt (default: bundle/selftest_evidence.txt)")
    ap.add_argument("--artifacts", default=None, help="ARTIFACTS.md path to find logged HF URL (default: bundle/ARTIFACTS.md)")
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    if not Path(args.bundle).is_dir():
        print("error: bundle not a directory: %s" % args.bundle); return 2
    report = check_bundle(args.bundle, args.evidence, args.artifacts)
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print("verdict: %s" % report["verdict"])
        print("rows: %d" % report["row_count"])
        if report["url"]: print("url: %s" % report["url"])
        for r in report["reasons"]: print("BLOCKED: %s" % r)
    return 0 if report["ready"] else 1

if __name__ == "__main__":
    sys.exit(main())
