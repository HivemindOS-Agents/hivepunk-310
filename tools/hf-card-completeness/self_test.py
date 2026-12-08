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
EDGE = HERE / "fixtures" / "edge_datasets.json"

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
EXPECTED_SAMPLE_SUMMARY = {
    "entries_with_no_card_data": 0,
    "histogram": {"0": 0, "1": 2, "2": 1, "3": 0, "4": 1, "5": 1},
    "mean_score": 2.6,
    "total_entries": 5,
}
EXPECTED_EDGE_ROWS = [
    ["edge/no-carddata", "10", "false", "false", "false", "true", "2"],
    ["edge/null-fields", "0", "false", "false", "false", "false", "0"],
    ["edge/empty-strings", "0", "false", "false", "false", "false", "0"],
    ["edge/null-carddata", "5", "false", "false", "false", "false", "1"],
]
EXPECTED_EDGE_SUMMARY = {
    "entries_with_no_card_data": 2,
    "histogram": {"0": 2, "1": 1, "2": 1, "3": 0, "4": 0, "5": 0},
    "mean_score": 0.75,
    "total_entries": 4,
}


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def run(args):
    return subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args],
                          capture_output=True, text=True)


def read_table(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.reader(fh))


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
        check("--summary" in rtext and "--min-score" in rtext,
              "README.md documents --summary and --min-score")
        check("edge_datasets.json" in rtext, "README.md documents the edge fixture")
    check(FIXTURE.is_file(), "fixtures/sample_datasets.json present")
    entries = None
    if FIXTURE.is_file():
        entries = json.loads(FIXTURE.read_text(encoding="utf-8"))
        check(isinstance(entries, list) and len(entries) == 5,
              "fixture has exactly 5 entries")
    if isinstance(entries, list):
        rows = hcc.rows_for(entries)
        check(len(rows) == 5, "rows_for keeps all 5 fixture entries (got %d)" % len(rows))
        got_scores = [r["score"] for r in rows]
        check(got_scores == [5, 4, 1, 1, 2], "fixture scores are 5,4,1,1,2 (got %r)" % got_scores)
        s = hcc.summarize(entries, rows)
        check(s == EXPECTED_SAMPLE_SUMMARY, "sample summary exact (got %r)" % (s,))
        check(rows[0]["score"] == 5 and rows[3]["score"] == 1, "sample spot scores")
        check(hcc.compute_row({"downloads": 3}) is None, "entry without id is skipped")
        check(hcc.compute_row("not an object") is None, "non-object entry is skipped")

    check(EDGE.is_file(), "fixtures/edge_datasets.json present")
    edge_entries = None
    if EDGE.is_file():
        edge_entries = json.loads(EDGE.read_text(encoding="utf-8"))
        check(isinstance(edge_entries, list) and len(edge_entries) == 4,
              "edge fixture has exactly 4 entries")
    if isinstance(edge_entries, list):
        check(any("cardData" not in e for e in edge_entries),
              "edge fixture has an entry with no cardData key")
        check(any(e.get("cardData") is None for e in edge_entries),
              "edge fixture has an entry with null cardData")
        check(any(e.get("downloads") is None for e in edge_entries),
              "edge fixture has null downloads")
        check(any(e.get("description") == "" for e in edge_entries),
              "edge fixture has an empty-string description")
        erows = hcc.rows_for(edge_entries)
        check([r["score"] for r in erows] == [2, 0, 0, 1],
              "edge scores are 2,0,0,1 (got %r)" % ([r["score"] for r in erows],))
        es = hcc.summarize(edge_entries, erows)
        check(es == EXPECTED_EDGE_SUMMARY, "edge summary exact (got %r)" % (es,))

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        copied = td / "in.json"
        copied.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
        out = td / "card_completeness.csv"
        rc = run([copied, "-o", out])
        check(rc.returncode == 0, "CLI exits 0 on fixture (got %d: %s)" % (rc.returncode, rc.stderr))
        check("5 rows" in rc.stdout, "CLI reports 5 rows (got %r)" % rc.stdout)
        if out.is_file():
            table = read_table(out)
            check(table[0] == EXPECTED_HEADER, "CSV header exact (got %r)" % (table[0],))
            check(table[1:] == EXPECTED_ROWS, "CSV rows exact (got %r)" % (table[1:],))
        # --summary: stdout must be parseable JSON exactly equal to expected.
        out_s = td / "summary.csv"
        rc_s = run([copied, "-o", out_s, "--summary"])
        check(rc_s.returncode == 0, "--summary exits 0 (got %d: %s)" % (rc_s.returncode, rc_s.stderr))
        try:
            got_s = json.loads(rc_s.stdout)
        except ValueError:
            got_s = None
        check(got_s == EXPECTED_SAMPLE_SUMMARY, "--summary JSON exact (got %r)" % (got_s,))
        check(out_s.is_file() and read_table(out_s)[1:] == EXPECTED_ROWS,
              "--summary still writes the full CSV")
        # --summary on the edge fixture.
        edge_copy = td / "edge.json"
        edge_copy.write_text(EDGE.read_text(encoding="utf-8"), encoding="utf-8")
        out_e = td / "edge.csv"
        rc_e = run([edge_copy, "-o", out_e, "--summary"])
        check(rc_e.returncode == 0, "edge --summary exits 0 (got %d)" % rc_e.returncode)
        try:
            got_e = json.loads(rc_e.stdout)
        except ValueError:
            got_e = None
        check(got_e == EXPECTED_EDGE_SUMMARY, "edge --summary JSON exact (got %r)" % (got_e,))
        if out_e.is_file():
            check(read_table(out_e)[1:] == EXPECTED_EDGE_ROWS,
                  "edge CSV rows exact (got %r)" % (read_table(out_e)[1:],))
        # --min-score filters CSV rows; summary stays over all entries.
        out_f = td / "filtered.csv"
        rc_f = run([copied, "-o", out_f, "--min-score", "4", "--summary"])
        check(rc_f.returncode == 0, "--min-score 4 exits 0 (got %d)" % rc_f.returncode)
        if out_f.is_file():
            check(read_table(out_f)[1:] == EXPECTED_ROWS[:2],
                  "--min-score 4 keeps only the 5 and 4 rows (got %r)" % (read_table(out_f)[1:],))
        try:
            got_f = json.loads(rc_f.stdout)
        except ValueError:
            got_f = None
        check(got_f == EXPECTED_SAMPLE_SUMMARY,
              "summary is over all entries even with --min-score (got %r)" % (got_f,))
        out_f1 = td / "filtered1.csv"
        check(run([edge_copy, "-o", out_f1, "--min-score", "1"]).returncode == 0
              and read_table(out_f1)[1:] == [EXPECTED_EDGE_ROWS[0], EXPECTED_EDGE_ROWS[3]],
              "edge --min-score 1 keeps scores 2 and 1 only")
        out_f0 = td / "header_only.csv"
        rc_f0 = run([edge_copy, "-o", out_f0, "--min-score", "3"])
        check(rc_f0.returncode == 0 and out_f0.is_file() and read_table(out_f0) == [EXPECTED_HEADER],
              "--min-score 3 on edge writes header only (got %r, rc=%d)" % ((read_table(out_f0) if out_f0.is_file() else None), rc_f0.returncode))
        out_f5 = td / "only5.csv"
        check(run([copied, "-o", out_f5, "--min-score", "5"]).returncode == 0
              and read_table(out_f5)[1:] == EXPECTED_ROWS[:1],
              "--min-score 5 keeps only the score-5 row")
        # Default output path in cwd.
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
        check(run([copied, "--min-score"]).returncode == 2, "--min-score without a value exits 2")
        check(run([copied, "--min-score", "6"]).returncode == 2, "--min-score 6 exits 2")
        check(run([copied, "--min-score", "-1"]).returncode == 2, "--min-score -1 exits 2")
        check(run([copied, "--min-score", "x"]).returncode == 2, "--min-score x exits 2")
        rh = run(["--help"])
        check(rh.returncode == 0 and "card_completeness.csv" in rh.stdout
              and "--summary" in rh.stdout and "--min-score" in rh.stdout,
              "--help exits 0 and names output and new flags")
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
