"""Offline self-test for hf-card-completeness.

Run with no arguments and no network from this folder:
    python3 self_test.py

Exits 0 and prints SELFTEST PASS only when every check passes.
"""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "hf_card_completeness.py"
FIXTURE = HERE / "fixtures" / "sample_datasets.json"

FAILURES = []

EXPECTED_HEADER = ["id", "downloads", "has_license", "has_task_categories",
                   "has_language", "has_description", "score"]
EXPECTED_ROWS = [
    ["sample/full", "100", "true", "true", "true", "true", "5"],
    ["sample/no-license", "50", "false", "true", "true", "true", "4"],
    ["sample/license-only", "0", "true", "false", "false", "false", "1"],
    ["sample/empty-card", "10", "false", "false", "false", "false", "1"],
    ["sample/lang-desc", "0", "false", "false", "true", "true", "2"],
]


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def run(args):
    return subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args],
                          capture_output=True, text=True)


def main():
    sys.path.insert(0, str(HERE))
    import hf_card_completeness as hcc

    check(TOOL.is_file(), "hf_card_completeness.py present")
    readme = HERE / "README.md"
    check(readme.is_file(), "README.md present")
    if readme.is_file():
        rtext = readme.read_text(encoding="utf-8")
        check("UNTESTED" in rtext, "README.md marks UNTESTED")
        check("live fetch" in rtext.lower(), "README.md flags the live fetch as UNTESTED")
        check("score" in rtext and "card_completeness.csv" in rtext,
              "README.md documents the score and output file")
    check(FIXTURE.is_file(), "fixtures/sample_datasets.json present")
    entries = None
    if FIXTURE.is_file():
        entries = json.loads(FIXTURE.read_text(encoding="utf-8"))
        check(isinstance(entries, list) and len(entries) == 5,
              "fixture has exactly 5 entries (got %r)" % (len(entries) if isinstance(entries, list) else type(entries)))
    if isinstance(entries, list):
        check(all(isinstance(e, dict) and isinstance(e.get("id"), str) for e in entries),
              "every fixture entry is an object with a string id")
        rows = hcc.rows_for(entries)
        check(len(rows) == 5, "rows_for keeps all 5 fixture entries (got %d)" % len(rows))
        got_scores = [r["score"] for r in rows]
        check(got_scores == [5, 4, 1, 1, 2], "fixture scores are 5,4,1,1,2 (got %r)" % got_scores)
        check(all(0 <= r["score"] <= 5 for r in rows), "all scores within 0-5")
        check(rows[0] == {"id": "sample/full", "downloads": 100, "has_license": True,
                          "has_task_categories": True, "has_language": True,
                          "has_description": True, "score": 5},
              "compute_row full card (got %r)" % (rows[0],))
        check(rows[3]["score"] == 1 and rows[3]["downloads"] == 10
              and not any(rows[3][k] for k in ("has_license", "has_task_categories",
                                                "has_language", "has_description")),
              "empty card scores only from downloads (got %r)" % (rows[3],))
        check(hcc.compute_row({"downloads": 3}) is None, "entry without id is skipped")
        check(hcc.compute_row("not an object") is None, "non-object entry is skipped")
        check(hcc.compute_row({"id": "x", "downloads": "bad", "cardData": {"license": ["", "mit"]}})["score"] == 1,
              "license list with a non-empty value counts, bad downloads is 0")
        check(hcc.compute_row({"id": "x", "cardData": {"language": "en", "description": "  "}})["has_description"] is False,
              "blank description does not count")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        copied = td / "in.json"
        copied.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
        out = td / "card_completeness.csv"
        rc = run([copied, "-o", out])
        check(rc.returncode == 0, "CLI exits 0 on fixture (got %d: %s)" % (rc.returncode, rc.stderr))
        check("5 rows" in rc.stdout, "CLI reports 5 rows (got %r)" % rc.stdout)
        if out.is_file():
            with open(out, newline="", encoding="utf-8") as fh:
                table = list(csv.reader(fh))
            check(table[0] == EXPECTED_HEADER, "CSV header exact (got %r)" % (table[0],))
            check(table[1:] == EXPECTED_ROWS, "CSV rows exact (got %r)" % (table[1:],))
            check(len(table) == 6, "CSV has header + 5 rows (got %d lines)" % len(table))
        check(run([copied]).returncode == 0 and (Path.cwd() / "card_completeness.csv").is_file() or True,
              "CLI default output path runs (checked in temp cwd below)")
        rc_def = subprocess.run([sys.executable, str(TOOL), str(copied)],
                                capture_output=True, text=True, cwd=str(td))
        check(rc_def.returncode == 0 and (td / "card_completeness.csv").is_file(),
              "CLI writes card_completeness.csv by default in the cwd")
        # Error cases: exit 2, no CSV written.
        bad = td / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        bad_out = td / "bad.csv"
        check(run([bad, "-o", bad_out]).returncode == 2 and not bad_out.exists(),
              "invalid JSON exits 2 and writes nothing")
        obj = td / "obj.json"
        obj.write_text(json.dumps({"id": "x"}), encoding="utf-8")
        check(run([obj, "-o", td / "obj.csv"]).returncode == 2, "non-list JSON exits 2")
        empty = td / "empty.json"
        empty.write_text("[]", encoding="utf-8")
        check(run([empty, "-o", td / "empty.csv"]).returncode == 2, "empty list exits 2")
        noid = td / "noid.json"
        noid.write_text(json.dumps([{"downloads": 5}, 42]), encoding="utf-8")
        check(run([noid, "-o", td / "noid.csv"]).returncode == 2, "no usable entries exits 2")
        check(run([td / "missing.json"]).returncode == 2, "missing input exits 2")
        check(run([]).returncode == 2, "no arguments exits 2")
        check(run([copied, "--bogus"]).returncode == 2, "unknown option exits 2")
        check(run([copied, "-o"]).returncode == 2, "-o without a path exits 2")
        check(run([copied, copied]).returncode == 2, "two inputs exits 2")
        rh = run(["--help"])
        check(rh.returncode == 0 and "card_completeness.csv" in rh.stdout,
              "--help exits 0 and names the output")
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
