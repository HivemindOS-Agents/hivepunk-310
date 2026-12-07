"""Offline self-test for qwen-backlog-check.

Run with no arguments and no network from this folder:
    python3 self_test.py

Uses temp files only. Exits 0 and prints SELFTEST PASS only when every
check passes.
"""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "qwen_backlog_check.py"
DATASET = HERE / "datasets" / "qwen-backlog-inventory"

FAILURES = []


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def run(args, cwd):
    return subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args],
                          cwd=str(cwd), capture_output=True, text=True)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        r = csv.DictReader(fh)
        return r.fieldnames, list(r)


def front_matter(text):
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return None
    data = {}
    for line in lines[1:]:
        if line == "---":
            return data
        if ":" in line:
            k, v = line.split(":", 1)
            data[k.strip()] = v.strip().strip('"').strip("'")
    return None


def main():
    sys.path.insert(0, str(HERE))
    import qwen_backlog_check as qbc

    check(TOOL.is_file(), "qwen_backlog_check.py present")
    check(HERE.joinpath("README.md").is_file(), "README.md present")
    check(HERE.joinpath("sample_backlog.csv").is_file(), "sample_backlog.csv present")

    check(qbc.normalise({"id": " x ", "name": " T "}) ==
          {"id": "x", "title": "T", "kind": "backlog", "source_url": "",
           "status": "open", "priority": "medium"},
          "normalise: defaults and name alias")
    check(qbc.normalise({"id": "", "title": "t"}) is None, "normalise: blank id unusable")
    check(qbc.normalise({"id": "a", "title": ""}) is None, "normalise: blank title unusable")
    check(qbc.normalise("nope") is None, "normalise: non-dict unusable")
    r = qbc.normalise({"key": "k", "summary": "s", "type": "Space",
                       "source": "https://example.invalid/", "state": "DONE",
                       "prio": "HIGH"})
    check(r and (r["id"], r["title"], r["kind"], r["status"], r["priority"]) ==
          ("k", "s", "Space", "done", "high"), "normalise: aliases and lower-casing")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        src = td / "src"
        src.mkdir()
        (src / "a.csv").write_text(
            "id,title,kind,url,status,priority,extra\n"
            "item-2,Second row,dataset,https://example.invalid/2,Open,High,x\n"
            "item-1,First row,,,,,\n"
            "item-2,Duplicate id,dataset,,open,low,x\n"
            ",No id row,,,,,\n"
            "item-3,,dataset,,open,low,x\n", encoding="utf-8")
        (src / "b.json").write_text(json.dumps([
            {"id": "item-0", "name": "Zeroth", "type": "space",
             "source": "https://example.invalid/0", "state": "Planned",
             "priority": "LOW"},
            {"id": "item-4", "title": "Fourth, with comma", "kind": "model-card"},
        ]), encoding="utf-8")
        (src / "c.json").write_text(json.dumps({"items": [
            {"id": "item-5", "title": "Fifth"}]}), encoding="utf-8")
        (src / "d.json").write_text("{ broken", encoding="utf-8")
        (src / "ignore.txt").write_text("ignore", encoding="utf-8")
        sub = src / "sub"
        sub.mkdir()
        (sub / "nested.csv").write_text("id,title\nnested,Nested\n", encoding="utf-8")
        work = td / "work"
        work.mkdir()
        rc = run([src], work)
        check(rc.returncode == 0, "CLI exits 0 (got %d: %s)" % (rc.returncode, rc.stderr))
        out = work / "backlog_inventory.csv"
        check(out.is_file(), "default backlog_inventory.csv written in cwd")
        check("5 rows from 4 files, 3 skipped" in rc.stdout,
              "CLI summary line is right (got %r)" % rc.stdout)
        if out.is_file():
            fields, rows = read_csv(out)
            check(fields == list(qbc.COLUMNS), "header is the fixed COLUMNS (got %r)" % fields)
            check([x["id"] for x in rows] == ["item-0", "item-1", "item-2", "item-4", "item-5"],
                  "rows sorted by id, deduped, nested ignored (got %r)" % [x["id"] for x in rows])
            by = {x["id"]: x for x in rows}
            check(by["item-2"]["title"] == "Second row" and by["item-2"]["status"] == "open"
                  and by["item-2"]["priority"] == "high", "item-2: first wins, normalised")
            check(by["item-1"]["kind"] == "backlog" and by["item-1"]["status"] == "open"
                  and by["item-1"]["priority"] == "medium", "item-1: defaults applied")
            check(by["item-0"]["kind"] == "space" and by["item-0"]["status"] == "planned"
                  and by["item-0"]["source_url"] == "https://example.invalid/0",
                  "item-0: JSON aliases")
            check(by["item-4"]["title"] == "Fourth, with comma", "item-4: quoted comma survives")
            check(all(len(x) == 6 for x in rows), "every row has 6 columns")
        srows, n, _sk, errs = qbc.collect(HERE)
        sample_ids = {x["id"] for x in srows}
        check({"sample-001", "sample-002", "sample-003", "sample-004"} <= sample_ids,
              "shipped sample_backlog.csv parses (got %r, errs %r)" % (sample_ids, errs))
        ds = td / "dataset"
        rc2 = run(["--make-dataset", ds], work)
        check(rc2.returncode == 0, "--make-dataset exits 0 (got %d: %s)" % (rc2.returncode, rc2.stderr))
        readme = ds / "README.md"
        inv = ds / "backlog_inventory.csv"
        check(readme.is_file() and inv.is_file(), "dataset folder has README.md and backlog_inventory.csv")
        if readme.is_file():
            fm = front_matter(readme.read_text(encoding="utf-8"))
            check(fm is not None, "dataset README front matter parses")
            check(fm and fm.get("license") == "cc0-1.0", "dataset README license is cc0-1.0 (got %r)" % (fm,))
            check(fm and bool(fm.get("title")), "dataset README title non-empty")
        if inv.is_file():
            fields, rows = read_csv(inv)
            check(fields == list(qbc.COLUMNS), "dataset CSV header is consistent")
            check(len(rows) == 4 and all(x["status"] == "sample" for x in rows),
                  "dataset CSV holds 4 sample rows")
            check([x["id"] for x in rows] == sorted(x["id"] for x in rows), "dataset CSV sorted by id")
        # Shipped dataset artifact must match a fresh --make-dataset exactly
        shipped_readme = DATASET / "README.md"
        shipped_csv = DATASET / "backlog_inventory.csv"
        check(shipped_readme.is_file() and shipped_readme.stat().st_size > 0,
              "shipped datasets/qwen-backlog-inventory/README.md present and non-empty")
        check(shipped_csv.is_file() and shipped_csv.stat().st_size > 0,
              "shipped datasets/qwen-backlog-inventory/backlog_inventory.csv present and non-empty")
        if shipped_readme.is_file() and readme.is_file():
            check(shipped_readme.read_text(encoding="utf-8") == readme.read_text(encoding="utf-8"),
                  "shipped dataset README matches --make-dataset output")
        if shipped_csv.is_file() and inv.is_file():
            check(shipped_csv.read_bytes() == inv.read_bytes(),
                  "shipped dataset backlog_inventory.csv matches --make-dataset output")
        if shipped_readme.is_file():
            fm2 = front_matter(shipped_readme.read_text(encoding="utf-8"))
            check(fm2 and fm2.get("license") == "cc0-1.0" and bool(fm2.get("title")),
                  "shipped dataset README passes dataset-card-check front matter (license cc0-1.0, title)")
        if shipped_csv.is_file():
            raw = shipped_csv.read_text(encoding="utf-8").splitlines()
            check(bool(raw) and raw[0] == ",".join(qbc.COLUMNS), "shipped CSV header line")
            # consistent column counts via csv module (dataset-card-check rule)
            import io
            rows2 = list(csv.reader(io.StringIO(shipped_csv.read_text(encoding="utf-8"))))
            check(bool(rows2) and all(len(r) == len(rows2[0]) for r in rows2),
                  "shipped CSV has consistent column counts")
        readme_here = HERE / "README.md"
        check(readme_here.is_file() and readme_here.stat().st_size > 0,
              "README.md present in the folder")
        if readme_here.is_file():
            rtext = readme_here.read_text(encoding="utf-8")
            check("UNTESTED" in rtext, "README.md marks UNTESTED")
            check("qwen_backlog_check.py" in rtext, "README.md names the tool")
        rc3 = run(["--make-dataset", ds], work)
        check(rc3.returncode == 2, "--make-dataset refuses to overwrite (exit 2)")
        empty = td / "empty"
        empty.mkdir()
        (empty / "only.txt").write_text("x", encoding="utf-8")
        e1 = run([empty, "-o", td / "never1.csv"], work)
        check(e1.returncode == 2 and not (td / "never1.csv").exists(), "no inputs: exit 2, no CSV")
        badonly = td / "badonly"
        badonly.mkdir()
        (badonly / "bad.json").write_text("{ broken", encoding="utf-8")
        e2 = run([badonly, "-o", td / "never2.csv"], work)
        check(e2.returncode == 2 and not (td / "never2.csv").exists(), "no usable rows: exit 2, no CSV")
        check(run([], work).returncode == 2, "no arguments exit 2")
        check(run([td / "nope"], work).returncode == 2, "missing folder exit 2")
        check(run([src, "--bogus"], work).returncode == 2, "unknown option exit 2")
        check(run([src, "-o"], work).returncode == 2, "-o without a name exit 2")
        e7 = run(["--help"], work)
        check(e7.returncode == 0 and "backlog_inventory.csv" in e7.stdout, "--help exits 0 and documents the CSV")
    if FAILURES:
        print("selftest failures (%d):" % len(FAILURES))
        for f in FAILURES:
            print(" - " + f)
        return 1
    print("offline=true")
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
