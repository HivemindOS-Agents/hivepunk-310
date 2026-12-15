#!/usr/bin/env python3
"""Offline self-test for export_hf.py. Run alone in this folder."""
import csv, hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_hf as x
import refresh_manifest as r
checks = 0; failures = []
def check(name, cond):
    global checks; checks += 1
    if not cond:
        failures.append(name); print("FAIL: %s" % name)
def write_csv(path, rows):
    buf = path.open("w", newline="", encoding="utf-8")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(x.COLUMNS)
    for r_ in rows: w.writerow([r_.get(c, "") for c in x.COLUMNS])
    buf.close()
def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.reader(f))
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load_manifest(out):
    p = Path(out) / "manifest.json"
    if not p.is_file(): return None, p
    try: return json.loads(p.read_text(encoding="utf-8")), p
    except Exception: return None, p
def check_manifest(name, out, expected_rows):
    m, p = load_manifest(out)
    check(name + " manifest exists and parses", m is not None)
    if m is None: return None
    check(name + " manifest columns fixed", m.get("columns") == x.COLUMNS)
    check(name + " manifest row_count", m.get("row_count") == expected_rows)
    check(name + " manifest keys", sorted(m.keys()) == ["columns", "files", "row_count"])
    files = m.get("files") or {}
    check(name + " manifest file names", sorted(files.keys()) == ["README.md", "backlog_inventory.csv"])
    for fname in ("backlog_inventory.csv", "README.md"):
        e = files.get(fname) or {}
        data = (Path(out) / fname).read_bytes() if (Path(out) / fname).is_file() else b"<missing>"
        check(name + " manifest sha256 " + fname, e.get("sha256") == hashlib.sha256(data).hexdigest())
        check(name + " manifest bytes " + fname, e.get("bytes") == len(data))
        check(name + " manifest sha format " + fname, bool(re.fullmatch(r"[0-9a-f]{64}", str(e.get("sha256", "")))))
    raw = p.read_text(encoding="utf-8")
    check(name + " manifest no timestamps", not any(k in raw.lower() for k in ("timestamp", "generated_at", "created_at", "dateModified")))
    check(name + " manifest LF only", b"\r" not in p.read_bytes())
    return m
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
        expected = sorted([[r_[c] for c in x.COLUMNS] for r_ in fixture])
        check("sort order total key", rows[1:] == expected)
        check("LF only", b"\r" not in (out / "backlog_inventory.csv").read_bytes())
        check_manifest("fresh", out, 3)
        data1 = (out / "backlog_inventory.csv").read_bytes(); card1 = (out / "README.md").read_bytes(); man1 = (out / "manifest.json").read_bytes()
        code2, _ = x.export(src, out)
        check("rerun exit 0", code2 == 0)
        check("byte-identical rerun csv", (out / "backlog_inventory.csv").read_bytes() == data1)
        check("byte-identical rerun card", (out / "README.md").read_bytes() == card1)
        check("byte-identical rerun manifest", (out / "manifest.json").read_bytes() == man1)
        card = card1.decode()
        check("card license", "apache-2.0" in card)
        check("card columns", all(("`%s`" % c) in card for c in x.COLUMNS))
        check("card untested section", "## Untested" in card)
        empty = td / "empty.csv"; write_csv(empty, []); out2 = td / "out2"
        code3, _ = x.export(empty, out2)
        check("empty exit 0", code3 == 0 and read_csv(out2 / "backlog_inventory.csv") == [x.COLUMNS])
        check("empty card 0 rows", "Rows: 0" in (out2 / "README.md").read_text())
        check_manifest("empty", out2, 0)
        zero = td / "zero.csv"; zero.write_bytes(b""); out3 = td / "out3"
        code4, _ = x.export(zero, out3)
        check("zero-byte exit 0 header-only", code4 == 0 and read_csv(out3 / "backlog_inventory.csv") == [x.COLUMNS])
        check_manifest("zero", out3, 0)
        out4 = td / "out4"
        code5, msg = x.export(td / "nope.csv", out4)
        check("missing exit 2", code5 == 2)
        check("missing no artifacts", not out4.exists())
        r1 = subprocess.run([sys.executable, str(here / "export_hf.py"), str(td / "nope.csv"), "--out-dir", str(td / "out5")], capture_output=True, text=True)
        check("cli missing exit 2", r1.returncode == 2)
        check("cli missing no artifacts", not (td / "out5").exists())
        r2 = subprocess.run([sys.executable, str(here / "export_hf.py"), str(src), "--out-dir", str(td / "out6")], capture_output=True, text=True)
        check("cli exit 0", r2.returncode == 0 and (td / "out6" / "backlog_inventory.csv").exists())
        check_manifest("cli", td / "out6", 3)
        # refresh_manifest: placeholder manifest in a copy -> recomputed hashes/sizes
        rout = td / "refresh_out"
        code7, _ = x.export(src, rout)
        check("refresh setup export 0", code7 == 0)
        bogus = json.loads((rout / "manifest.json").read_text())
        for v in bogus["files"].values(): v["sha256"] = "0" * 64; v["bytes"] = 1
        (rout / "manifest.json").write_text(json.dumps(bogus, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        csv_before = (rout / "backlog_inventory.csv").read_bytes(); card_before = (rout / "README.md").read_bytes()
        rcode, _msg, rman = r.recompute(rout)
        check("refresh exit 0", rcode == 0 and rman is not None)
        check("refresh leaves csv/card bytes unchanged", (rout / "backlog_inventory.csv").read_bytes() == csv_before and (rout / "README.md").read_bytes() == card_before)
        check_manifest("refreshed", rout, 3)
        refreshed_bytes = (rout / "manifest.json").read_bytes()
        rcode2, _m2, _m3 = r.recompute(rout)
        check("refresh deterministic", rcode2 == 0 and (rout / "manifest.json").read_bytes() == refreshed_bytes)
        rcli = subprocess.run([sys.executable, str(here / "refresh_manifest.py"), "--out-dir", str(rout)], capture_output=True, text=True)
        check("refresh cli exit 0", rcli.returncode == 0)
        check("refresh cli manifest unchanged", (rout / "manifest.json").read_bytes() == refreshed_bytes)
        empty_out = td / "refresh_missing"; empty_out.mkdir()
        (empty_out / "backlog_inventory.csv").write_bytes(csv_before)
        rcode3, _m4, _m5 = r.recompute(empty_out)
        check("refresh missing bundle exit 2", rcode3 == 2)
        check("refresh missing writes no manifest", not (empty_out / "manifest.json").exists())
        rcli2 = subprocess.run([sys.executable, str(here / "refresh_manifest.py"), "--out-dir", str(empty_out)], capture_output=True, text=True)
        check("refresh cli missing exit 2", rcli2.returncode == 2 and not (empty_out / "manifest.json").exists())
        sample = here / "sample_backlog.csv"
        committed_csv = here / "out" / "backlog_inventory.csv"
        committed_card = here / "out" / "README.md"
        committed_manifest = here / "out" / "manifest.json"
        artifacts = here / "ARTIFACTS.md"
        check("sample_backlog.csv exists", sample.is_file())
        check("committed out csv exists", committed_csv.is_file())
        check("committed out card exists", committed_card.is_file())
        check("committed out manifest exists", committed_manifest.is_file())
        check("refresh_manifest.py exists", (here / "refresh_manifest.py").is_file())
        check("ARTIFACTS.md exists", artifacts.is_file())
        if artifacts.is_file():
            atext = artifacts.read_text(encoding="utf-8")
            check("artifacts target url", "https://huggingface.co/datasets/hivepunk-310-42f12b5d/backlog-inventory-export" in atext)
            for need in ("backlog_inventory.csv", "README.md", "manifest.json", "refresh_manifest.py"):
                check("artifacts lists " + need, need in atext)
            check("artifacts records selftest", "116 checks" in atext and "SELFTEST PASS" in atext)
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
            fm = check_manifest("fresh-sample", fresh, 6)
            if fm is not None:
                ffiles = fm.get("files") or {}
                check("fresh manifest sha matches committed csv", (ffiles.get("backlog_inventory.csv") or {}).get("sha256") == sha(committed_csv))
                check("fresh manifest sha matches committed card", (ffiles.get("README.md") or {}).get("sha256") == sha(committed_card))
                check("fresh manifest bytes match committed csv", (ffiles.get("backlog_inventory.csv") or {}).get("bytes") == committed_csv.stat().st_size)
                check("fresh manifest bytes match committed card", (ffiles.get("README.md") or {}).get("bytes") == committed_card.stat().st_size)
            if committed_manifest.is_file():
                cm, _p = load_manifest(here / "out")
                check("committed manifest parses", cm is not None)
                if cm is not None:
                    check("committed manifest columns", cm.get("columns") == x.COLUMNS)
                    check("committed manifest row_count 6", cm.get("row_count") == 6)
                    cfiles = cm.get("files") or {}
                    check("committed manifest file names", sorted(cfiles.keys()) == ["README.md", "backlog_inventory.csv"])
                    check("committed manifest csv bytes", (cfiles.get("backlog_inventory.csv") or {}).get("bytes") == committed_csv.stat().st_size)
                    check("committed manifest sha format", all(bool(re.fullmatch(r"[0-9a-f]{64}", str((cfiles.get(n) or {}).get("sha256", "")))) for n in ("backlog_inventory.csv", "README.md")))
            # refresh on a copy of the committed bundle yields the fresh manifest bytes
            copyout = td / "committed_copy"; copyout.mkdir()
            (copyout / "backlog_inventory.csv").write_bytes(committed_csv.read_bytes())
            (copyout / "README.md").write_bytes(committed_card.read_bytes())
            if committed_manifest.is_file():
                (copyout / "manifest.json").write_bytes(committed_manifest.read_bytes())
            rcode4, _m6, _m7 = r.recompute(copyout)
            check("refresh committed copy exit 0", rcode4 == 0)
            check("refresh committed copy matches fresh manifest", (copyout / "manifest.json").read_bytes() == (fresh / "manifest.json").read_bytes())
            check_manifest("refreshed-committed-copy", copyout, 6)
            fresh2 = td / "fresh_out2"
            r3 = subprocess.run([sys.executable, str(here / "export_hf.py"), str(sample), "--out-dir", str(fresh2)], capture_output=True, text=True)
            check("cli sample exit 0", r3.returncode == 0)
            check("cli rerun csv matches committed", (fresh2 / "backlog_inventory.csv").read_bytes() == committed_csv.read_bytes())
            check("cli rerun card matches committed", (fresh2 / "README.md").read_bytes() == committed_card.read_bytes())
            check("cli rerun manifest matches fresh manifest", (fresh2 / "manifest.json").read_bytes() == (fresh / "manifest.json").read_bytes())
    print("offline=true")
    if failures:
        print("self-test: %d checks, %d failed: %s" % (checks, len(failures), ", ".join(failures))); print("SELFTEST FAIL"); return 1
    print("self-test: %d checks, all passed" % checks); print("SELFTEST PASS"); return 0
if __name__ == "__main__":
    sys.exit(main())
