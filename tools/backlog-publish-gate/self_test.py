#!/usr/bin/env python3
"""Offline self-test for backlog_publish_gate.py v2. Run alone in this folder."""
import csv, hashlib, json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import backlog_publish_gate as g
checks = 0; failures = []
def check(name, cond):
    global checks; checks += 1
    if not cond: failures.append(name); print("FAIL: %s" % name)

def make_bundle(root, evidence="SELFTEST PASS\n", url=True, tamper=False, readme=None):
    b = Path(root); b.mkdir(parents=True, exist_ok=True)
    rows = [["id","title","status","priority","owner"],["B-001","A","done","high","amy"],["B-002","B","open","low","lee"]]
    with (b/"backlog_inventory.csv").open("w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)
    (b/"README.md").write_text(readme if readme is not None else "# Backlog Inventory\nRows: 2\nFile: backlog_inventory.csv\nSources: sample_backlog.csv (local sample)\n", encoding="utf-8")
    files = {}
    for n in g.BUNDLE:
        d = (b/n).read_bytes(); files[n] = {"bytes": len(d), "sha256": hashlib.sha256(d).hexdigest()}
    if tamper: files["backlog_inventory.csv"]["sha256"] = "0"*64
    (b/"manifest.json").write_text(json.dumps({"columns": g.COLUMNS, "files": files, "row_count": 2}, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    (b/"selftest_evidence.txt").write_text(evidence, encoding="utf-8")
    if url: (b/"ARTIFACTS.md").write_text("Dataset: https://huggingface.co/datasets/hivepunk-310-42f12b5d/backlog-inventory\nself-test: SELFTEST PASS\n", encoding="utf-8")
    return b

with tempfile.TemporaryDirectory() as td:
    good = make_bundle(Path(td)/"good")
    r = g.check_bundle(good)
    check("good ready", r["ready"] and r["verdict"] == "READY_TO_PUBLISH" and r["row_count"] == 2)
    check("good url", r["url"] == "https://huggingface.co/datasets/hivepunk-310-42f12b5d/backlog-inventory")
    bad_hash = make_bundle(Path(td)/"badhash", tamper=True)
    check("tampered hash blocked", not g.check_bundle(bad_hash)["ready"])
    fail_ev = make_bundle(Path(td)/"failev", evidence="SELFTEST FAIL\n")
    rf = g.check_bundle(fail_ev)
    check("selftest fail blocked", not rf["ready"] and any("SELFTEST FAIL" in x for x in rf["reasons"]))
    no_pass = make_bundle(Path(td)/"nopass", evidence="something else\n")
    check("no exact pass blocked", not g.check_bundle(no_pass)["ready"])
    no_url = make_bundle(Path(td)/"nourl", url=False)
    check("no url blocked", not g.check_bundle(no_url)["ready"])
    bad_readme = make_bundle(Path(td)/"badreadme", readme="# nothing\n")
    check("readme without rows/sources blocked", not g.check_bundle(bad_readme)["ready"])
    here = Path(__file__).resolve().parent
    ok_cli = subprocess.run([sys.executable, str(here/"backlog_publish_gate.py"), str(good), "--json"], capture_output=True, text=True)
    check("cli good exit 0", ok_cli.returncode == 0 and json.loads(ok_cli.stdout)["ready"])
    blocked_cli = subprocess.run([sys.executable, str(here/"backlog_publish_gate.py"), str(fail_ev)], capture_output=True, text=True)
    check("cli blocked exit 1", blocked_cli.returncode == 1 and "BLOCKED" in blocked_cli.stdout)
    miss_cli = subprocess.run([sys.executable, str(here/"backlog_publish_gate.py"), str(Path(td)/"nope")], capture_output=True, text=True)
    check("cli missing exit 2", miss_cli.returncode == 2)
    # v2: --report writes report.json for READY and BLOCKED, none for missing input
    report_ok = Path(td)/"out"/"report.json"
    rc = subprocess.run([sys.executable, str(here/"backlog_publish_gate.py"), str(good), "--report", str(report_ok)], capture_output=True, text=True)
    ok_report = report_ok.is_file()
    check("report ready exit 0 and file", rc.returncode == 0 and ok_report)
    if ok_report:
        data = json.loads(report_ok.read_text(encoding="utf-8"))
        check("report ready content", data["ready"] is True and data["verdict"] == "READY_TO_PUBLISH" and data["row_count"] == 2)
    report_blocked = Path(td)/"report_blocked.json"
    rb = subprocess.run([sys.executable, str(here/"backlog_publish_gate.py"), str(fail_ev), "--report", str(report_blocked)], capture_output=True, text=True)
    bb = report_blocked.is_file()
    check("report blocked exit 1 and file", rb.returncode == 1 and bb)
    if bb:
        data = json.loads(report_blocked.read_text(encoding="utf-8"))
        check("report blocked content", data["ready"] is False and data["verdict"] == "BLOCKED" and len(data["reasons"]) > 0)
    report_missing = Path(td)/"report_missing.json"
    rm = subprocess.run([sys.executable, str(here/"backlog_publish_gate.py"), str(Path(td)/"nope"), "--report", str(report_missing)], capture_output=True, text=True)
    check("missing input exit 2 no report", rm.returncode == 2 and not report_missing.exists() and "error:" in rm.stderr)
print("offline=true")
if failures:
    print("self-test: %d checks, %d failed: %s" % (checks, len(failures), ", ".join(failures))); print("SELFTEST FAIL"); sys.exit(1)
print("self-test: %d checks, all passed" % checks); print("SELFTEST PASS")
