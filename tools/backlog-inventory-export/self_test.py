#!/usr/bin/env python3
"""Offline self-test for export_hf.py. Run alone in this folder."""
import csv, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_hf as x
checks = 0; failures = []
def check(name, cond):
    global checks; checks += 1
    if not cond:
        failures.append(name); print("FAIL: %s" % name)
def write_csv(path, rows):
    buf = path.open("w", newline="", encoding="utf-8")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(x.COLUMNS)
    for r in rows: w.writerow([r.get(c, "") for c in x.COLUMNS])
    buf.close()
def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.reader(f))
def main():
    here = Path(__file__).resolve().parent
    fixture = [
        {"id": "B-2", "title": "Second", "status": "open", "priority": "high", "owner": "zoe"},
        {"id": "B-1", "title": "First", "status": "done", "priority": "low", "owner": "amy"},
        {"id": "B-1", "title": "Alpha", "status": "done", "priority": "low", "owner": "amy"},
    ]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); src = td / "in.csv"; out = td / "out"
        write_csv(src, fixture)
        code, _ = x.export(src, out)
        check("exit 0", code == 0)
        rows = read_csv(out / "backlog_inventory.csv")
        check("header fixed", rows[0] == x.COLUMNS)
        check("row count", len(rows) - 1 == 3)
        check("card row count from written csv", ("Rows: 3" in (out / "README.md").read_text()))
        expected = sorted([[r[c] for c in x.COLUMNS] for r in fixture])
        check("sort order total key", rows[1:] == expected)
        check("LF only", b"\r" not in (out / "backlog_inventory.csv").read_bytes())
        data1 = (out / "backlog_inventory.csv").read_bytes(); card1 = (out / "README.md").read_bytes()
        code2, _ = x.export(src, out)
        check("rerun exit 0", code2 == 0)
        check("byte-identical rerun csv", (out / "backlog_inventory.csv").read_bytes() == data1)
        check("byte-identical rerun card", (out / "README.md").read_bytes() == card1)
        card = card1.decode()
        check("card license", "apache-2.0" in card)
        check("card columns", all(("`%s`" % c) in card for c in x.COLUMNS))
        check("card untested section", "## Untested" in card)
        # empty input: header only
        empty = td / "empty.csv"; write_csv(empty, []); out2 = td / "out2"
        code3, _ = x.export(empty, out2)
        check("empty exit 0", code3 == 0 and read_csv(out2 / "backlog_inventory.csv") == [x.COLUMNS])
        check("empty card 0 rows", "Rows: 0" in (out2 / "README.md").read_text())
        # zero-byte input also yields header-only
        zero = td / "zero.csv"; zero.write_bytes(b""); out3 = td / "out3"
        code4, _ = x.export(zero, out3)
        check("zero-byte exit 0 header-only", code4 == 0 and read_csv(out3 / "backlog_inventory.csv") == [x.COLUMNS])
        # missing input: exit 2, no partial artifacts
        out4 = td / "out4"
        code5, msg = x.export(td / "nope.csv", out4)
        check("missing exit 2", code5 == 2)
        check("missing no artifacts", not out4.exists())
        # CLI missing input
        r = subprocess.run([sys.executable, str(here / "export_hf.py"), str(td / "nope.csv"), "--out-dir", str(td / "out5")], capture_output=True, text=True)
        check("cli missing exit 2", r.returncode == 2)
        check("cli missing no artifacts", not (td / "out5").exists())
        # CLI happy path
        r2 = subprocess.run([sys.executable, str(here / "export_hf.py"), str(src), "--out-dir", str(td / "out6")], capture_output=True, text=True)
        check("cli exit 0", r2.returncode == 0 and (td / "out6" / "backlog_inventory.csv").exists())
    print("offline=true")
    if failures:
        print("self-test: %d checks, %d failed: %s" % (checks, len(failures), ", ".join(failures))); print("SELFTEST FAIL"); return 1
    print("self-test: %d checks, all passed" % checks); print("SELFTEST PASS"); return 0
if __name__ == "__main__":
    sys.exit(main())
