#!/usr/bin/env python3
"""Self-test for backlog_publish_gate (stdlib only, offline, temp dirs only). UNTESTED until host runner passes it."""
import csv, hashlib, json, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "backlog_publish_gate.py"
COLS = ["id", "title", "status", "priority", "owner"]
URL = "https://huggingface.co/datasets/example/backlog-inventory"
count = 0; failures = []
def check(name, ok):
    global count; count += 1
    if not ok:
        failures.append(name); print("FAIL:", name)
def sha(p):
    d = Path(p).read_bytes(); return {"bytes": len(d), "sha256": hashlib.sha256(d).hexdigest()}
def make_bundle(root, rows=2, url=True, evidence="SELFTEST PASS\n"):
    b = Path(root) / "bundle"; b.mkdir(parents=True, exist_ok=True)
    with (b / "backlog_inventory.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(COLS)
        for i in range(rows): w.writerow([str(i+1), "t", "open", "p1", "o"])
    (b / "README.md").write_text("Rows: %d\nSources: sample\nFile: backlog_inventory.csv\n" % rows, encoding="utf-8")
    manifest = {"columns": COLS, "row_count": rows, "files": {"backlog_inventory.csv": sha(b/"backlog_inventory.csv"), "README.md": sha(b/"README.md")}}
    (b / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (b / "selftest_evidence.txt").write_text(evidence, encoding="utf-8")
    if url: (b / "ARTIFACTS.md").write_text("Dataset: %s\n" % URL, encoding="utf-8")
    return b
def run(bundle, cwd, extra=None):
    return subprocess.run([sys.executable, str(SCRIPT), str(bundle)] + (extra or []), cwd=str(cwd), capture_output=True, text=True)
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    b = make_bundle(td)
    r = run(b, td); check("ready exit 0", r.returncode == 0)
    check("default report.json exists", (td/"report.json").is_file())
    rep = json.loads((td/"report.json").read_text()) if (td/"report.json").is_file() else {}
    check("report ready", rep.get("verdict") == "READY_TO_PUBLISH" and rep.get("row_count") == 2 and rep.get("url") == URL)
    r = run(b, td, ["--min-rows", "2"]); check("min-rows met exit 0", r.returncode == 0)
    r = run(b, td, ["--min-rows", "5"]); check("min-rows unmet exit 1", r.returncode == 1)
    rep = json.loads((td/"report.json").read_text()); check("min-rows reason", any("min-rows" in x for x in rep.get("reasons", [])))
    r = run(b, td, ["--min-rows", "-1"]); check("min-rows negative exit 2", r.returncode == 2)
    r = run(b, td, ["--no-report"]); check("no-report exit 0", r.returncode == 0)
    b2 = make_bundle(td/"x", url=False)
    r = run(b2, td/"x"); check("blocked no url exit 1", r.returncode == 1)
    check("blocked report written", (td/"x"/"report.json").is_file())
    b3 = make_bundle(td/"y", evidence="SELFTEST FAIL\n")
    r = run(b3, td/"y"); check("blocked fail evidence exit 1", r.returncode == 1)
    missing = td/"nope"
    r = run(missing, td)
    check("missing exit nonzero", r.returncode != 0)
    check("missing stderr clear", "input missing" in r.stderr and "error:" in r.stderr)
    # missing run must not overwrite/leave a fresh report in a clean cwd
    clean = td/"clean"; clean.mkdir(); r = run(missing, clean); check("missing no report", not (clean/"report.json").exists() and r.returncode == 2)
    r = subprocess.run([sys.executable, str(SCRIPT)], cwd=str(td), capture_output=True, text=True); check("no args exit 2", r.returncode == 2)
print("offline=true")
print("self-test: %d checks, %s" % (count, "all passed" if not failures else "failed: %s" % failures))
if failures:
    print("SELFTEST FAIL"); sys.exit(1)
print("SELFTEST PASS")
