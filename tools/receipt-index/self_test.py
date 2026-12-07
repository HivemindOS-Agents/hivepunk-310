"""Offline self-test for receipt-index.

Run with no arguments and no network from this folder:
    python3 self_test.py

Uses temp files only. Exits 0 and prints SELFTEST PASS only when every
check passes.
"""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "receipt_index.py"

GOOD = {
    "thesis": "A small, honest thesis.",
    "claims": [
        {"text": "Sourced fact one", "label": "FACT", "source": "https://example.invalid/a"},
        {"text": "Sourced fact two", "label": "FACT", "url": "https://example.invalid/b"},
        {"text": "An inference", "label": "DERIVED"},
        {"text": "Something not known", "label": "UNKNOWN"},
    ],
    "risks": ["A risk"],
    "unknowns": ["An unknown"],
    "what_would_change_my_mind": "Better evidence.",
    "decidedBy": "agent",
}

BAD = {
    "thesis": "",
    "claims": [
        {"text": "A FACT with no source, with a comma", "label": "FACT"},
        {"text": "Bad label", "label": "MAYBE"},
        {"text": "Fine derived", "label": "DERIVED"},
    ],
    "risks": [],
    "unknowns": [],
    "decidedBy": "human",
}

FAILURES = []


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return reader.fieldnames, list(reader)


def run(args, cwd):
    return subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args],
                          cwd=str(cwd), capture_output=True, text=True)


def main():
    sys.path.insert(0, str(HERE))
    import receipt_index

    check(TOOL.is_file(), "receipt_index.py present")
    check(HERE.joinpath("README.md").is_file(), "README.md present")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        folder = td / "receipts"
        folder.mkdir()
        good_bytes = json.dumps(GOOD).encode("utf-8")
        bad_bytes = json.dumps(BAD).encode("utf-8")
        broken_bytes = b"{ not json"
        list_bytes = b"[1, 2, 3]"
        (folder / "b-good.json").write_bytes(good_bytes)
        (folder / "a-bad.json").write_bytes(bad_bytes)
        (folder / "c-broken.json").write_bytes(broken_bytes)
        (folder / "d-list.json").write_bytes(list_bytes)
        (folder / "notes.txt").write_text("ignore me", encoding="utf-8")
        sub = folder / "sub"
        sub.mkdir()
        (sub / "nested.json").write_bytes(good_bytes)
        (folder / "dir.json").mkdir()  # a folder named *.json must be skipped

        # ---- CLI run, default output in cwd ----
        work = td / "work"
        work.mkdir()
        r = run([folder], work)
        check(r.returncode == 0, "CLI exits 0 (got %d: %s)" % (r.returncode, r.stderr))
        out = work / "receipts_index.csv"
        check(out.is_file(), "default receipts_index.csv written in cwd")
        check(not (folder / "receipts_index.csv").exists(), "nothing written inside the receipts folder")
        check("4 files, 1 valid, 3 invalid" in r.stdout, "CLI summary line is right (got %r)" % r.stdout)

        if out.is_file():
            fields, rows = read_rows(out)
            check(fields == list(receipt_index.COLUMNS), "CSV header columns are right (got %r)" % fields)
            check([x["filename"] for x in rows] == ["a-bad.json", "b-good.json", "c-broken.json", "d-list.json"],
                  "rows sorted by name, skip txt, nested and dir (got %r)" % [x["filename"] for x in rows])
            by = {x["filename"]: x for x in rows}

            g = by.get("b-good.json", {})
            check(g.get("sha256") == sha(good_bytes), "good: sha256 matches raw bytes")
            check(g.get("claims") == "4", "good: claim count 4 (got %r)" % g.get("claims"))
            check((g.get("fact"), g.get("derived"), g.get("unknown")) == ("2", "1", "1"),
                  "good: FACT/DERIVED/UNKNOWN = 2/1/1")
            check(g.get("decided_by") == "agent", "good: decided_by agent")
            check(g.get("valid") == "yes" and g.get("first_problem") == "", "good: valid yes, no problem")

            b = by.get("a-bad.json", {})
            check(b.get("sha256") == sha(bad_bytes), "bad: sha256 matches raw bytes")
            check(b.get("claims") == "3", "bad: claim count 3")
            check((b.get("fact"), b.get("derived"), b.get("unknown")) == ("1", "1", "0"),
                  "bad: bad-label claim not counted (1/1/0)")
            check(b.get("decided_by") == "human", "bad: decided_by human")
            check(b.get("valid") == "no", "bad: valid no")
            check(b.get("first_problem", "").startswith("thesis:"), "bad: first problem is thesis (got %r)" % b.get("first_problem"))

            k = by.get("c-broken.json", {})
            check(k.get("sha256") == sha(broken_bytes), "broken: sha256 still computed")
            check(k.get("valid") == "no" and k.get("first_problem", "").startswith("invalid JSON"),
                  "broken: valid no with invalid JSON problem")
            check((k.get("claims"), k.get("fact"), k.get("decided_by")) == ("0", "0", ""),
                  "broken: zero counts, empty decided_by")

            l = by.get("d-list.json", {})
            check(l.get("sha256") == sha(list_bytes) and l.get("valid") == "no", "list top level: hashed and invalid")
            check("top level must be a JSON object" in l.get("first_problem", ""), "list top level: right problem")
            check(l.get("claims") == "0", "list top level: zero claims")

        # a one-byte change changes the hash
        (folder / "b-good.json").write_bytes(good_bytes + b" ")
        rows2 = receipt_index.index_folder(folder)
        g2 = [x for x in rows2 if x["filename"] == "b-good.json"][0]
        check(g2["sha256"] == sha(good_bytes + b" ") and g2["sha256"] != sha(good_bytes),
              "one-byte change changes sha256")
        check(g2["valid"] == "yes", "trailing whitespace stays valid")
        (folder / "b-good.json").write_bytes(good_bytes)

        # ---- -o option and library API ----
        custom = td / "custom.csv"
        r2 = run([folder, "-o", custom], work)
        check(r2.returncode == 0 and custom.is_file(), "-o writes the named CSV")
        r2b = run(["--output", td / "custom2.csv", folder], work)
        check(r2b.returncode == 0 and (td / "custom2.csv").is_file(), "--output before folder works")
        api_rows = receipt_index.index_folder(folder)
        check(len(api_rows) == 4, "index_folder() returns 4 rows")
        api_out = td / "api.csv"
        receipt_index.write_csv(api_rows, api_out)
        _, back = read_rows(api_out)
        check(back[0]["first_problem"] == api_rows[0]["first_problem"], "CSV round trip keeps first_problem")
        check(receipt_index.validate(GOOD) == [], "validate() accepts good receipt")
        check(len(receipt_index.validate(BAD)) >= 5, "validate() flags bad receipt at least 5 times")

        # ---- decidedBy that is not a string ----
        odd = td / "odd"
        odd.mkdir()
        weird = dict(GOOD)
        weird["decidedBy"] = {"who": "x"}
        (odd / "w.json").write_text(json.dumps(weird), encoding="utf-8")
        wrow = receipt_index.index_file(odd / "w.json")
        check(wrow["valid"] == "no" and "who" in wrow["decided_by"], "non-string decidedBy shown as JSON and invalid")

        # ---- usage errors write no CSV ----
        empty = td / "empty"
        empty.mkdir()
        (empty / "readme.txt").write_text("no json", encoding="utf-8")
        e1 = run([empty, "-o", td / "never1.csv"], work)
        check(e1.returncode == 2 and not (td / "never1.csv").exists(), "folder with no *.json: exit 2, no CSV")
        e2 = run([td / "nope", "-o", td / "never2.csv"], work)
        check(e2.returncode == 2 and not (td / "never2.csv").exists(), "missing folder: exit 2, no CSV")
        e3 = run([], work)
        check(e3.returncode == 2, "no arguments exit 2")
        e4 = run(["--bogus", folder], work)
        check(e4.returncode == 2, "unknown option exit 2")
        e5 = run([folder, "-o"], work)
        check(e5.returncode == 2, "-o without a name exit 2")
        e6 = run([folder, empty], work)
        check(e6.returncode == 2, "two folders exit 2")
        e7 = run(["--help"], work)
        check(e7.returncode == 0 and "receipts_index.csv" in e7.stdout, "--help exits 0 and documents the CSV")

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
