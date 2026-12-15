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
        # committed sample + out/ must match a fresh deterministic rerun
        sample = here / "sample_backlog.csv"
        committed_csv = here / "out" / "backlog_inventory.csv"
        committed_card = here / "out" / "README.md"
        check("sample_backlog.csv exists", sample.is_file())
        check("committed out csv exists", committed_csv.is_file())
        check("committed out card exists", committed_card.is_file())
        if sample.is_file() and committed_csv.is_file() and committed_card.is_file():
            expected_rows = sorted(read_csv(sample)[1:])
            committed_rows = read_csv(committed_csv)
            check("committed header fixed", committed_rows[0] == x.COLUMNS)
            check("committed row count matches sample", len(committed_rows) - 1 == len(expected_rows))
            check("committed row count is 6", len(committed_rows) - 1 == 6)
            check("committed sort order total key", committed_rows[1:] == expected_rows)
            check("committed LF only", b"\r" not in committed_csv.read_bytes())
            ccard = committed_card.read_text(encoding="utf-8")
            check("committed card license", "license: apache-2.0" in ccard and "- License: apache-2.0" in ccard)
            check("committed card row count", ("Rows: %d" % (len(committed_rows) - 1)) in ccard)
            check("committed card columns", all(("`%s`" % c) in ccard for c in x.COLUMNS))
            check("committed card untested section", "## Untested" in ccard)
            fresh = td / "fresh_out"
            code6, _ = x.export(sample, fresh)
            check("fresh rerun from sample exit 0", code6 == 0)
            check("committed csv matches fresh rerun", committed_csv.read_bytes() == (fresh / "backlog_inventory.csv").read_bytes())
            check("committed card matches fresh rerun", committed_card.read_bytes() == (fresh / "README.md").read_bytes())
            # CLI rerun into a second temp dir is also byte-identical
            fresh2 = td / "fresh_out2"
            r3 = subprocess.run([sys.executable, str(here / "export_hf.py"), str(sample), "--out-dir", str(fresh2)], capture_output=True, text=True)
            check("cli sample exit 0", r3.returncode == 0)
            check("cli rerun csv matches committed", (fresh2 / "backlog_inventory.csv").read_bytes() == committed_csv.read_bytes())
            check("cli rerun card matches committed", (fresh2 / "README.md").read_bytes() == committed_card.read_bytes())
    print("offline=true")
    if failures:
        print("self-test: %d checks, %d failed: %s" % (checks, len(failures), ", ".join(failures))); print("SELFTEST FAIL"); return 1
    print("self-test: %d checks, all passed" % checks); print("SELFTEST PASS"); return 0
if __name__ == "__main__":
    sys.exit(main())
