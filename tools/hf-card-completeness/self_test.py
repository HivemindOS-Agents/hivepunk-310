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
JSONL = HERE / "fixtures" / "jsonl_input.jsonl"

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
EXPECTED_JSON_ROWS = [
    {"id": "sample/full", "downloads": 100, "has_license": True, "has_task_categories": True, "has_language": True, "has_description": True, "score": 5},
    {"id": "sample/no-license", "downloads": 50, "has_license": False, "has_task_categories": True, "has_language": True, "has_description": True, "score": 4},
    {"id": "sample/license-only", "downloads": 0, "has_license": True, "has_task_categories": False, "has_language": False, "has_description": False, "score": 1},
    {"id": "sample/empty-card", "downloads": 10, "has_license": False, "has_task_categories": False, "has_language": False, "has_description": False, "score": 1},
    {"id": "sample/lang-desc", "downloads": 0, "has_license": False, "has_task_categories": False, "has_language": True, "has_description": True, "score": 2},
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
EXPECTED_JSONL_ROWS = [
    ["jsonl/full", "7", "true", "true", "true", "true", "5"],
    ["jsonl/empty", "0", "false", "false", "false", "false", "0"],
    ["jsonl/partial", "0", "false", "false", "true", "true", "2"],
]
EXPECTED_JSONL_JSON = [
    {"id": "jsonl/full", "downloads": 7, "has_license": True, "has_task_categories": True, "has_language": True, "has_description": True, "score": 5},
    {"id": "jsonl/empty", "downloads": 0, "has_license": False, "has_task_categories": False, "has_language": False, "has_description": False, "score": 0},
    {"id": "jsonl/partial", "downloads": 0, "has_license": False, "has_task_categories": False, "has_language": True, "has_description": True, "score": 2},
]
EXPECTED_JSONL_SUMMARY = {
    "entries_with_no_card_data": 0,
    "histogram": {"0": 1, "1": 0, "2": 1, "3": 0, "4": 0, "5": 1},
    "mean_score": 2.3333,
    "total_entries": 3,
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
        check("--json-output" in rtext, "README.md documents --json-output")
        check("jsonl_input.jsonl" in rtext, "README.md documents the jsonl fixture")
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
        check(rows == EXPECTED_JSON_ROWS, "rows_for JSON rows exact (got %r)" % (rows,))
        check([list(r.keys()) for r in rows] == [EXPECTED_HEADER] * 5,
              "row field order matches CSV header")
        got_scores = [r["score"] for r in rows]
        check(got_scores == [5, 4, 1, 1, 2], "fixture scores are 5,4,1,1,2 (got %r)" % got_scores)
        s = hcc.summarize(entries, rows)
        check(s == EXPECTED_SAMPLE_SUMMARY, "sample summary exact (got %r)" % (s,))
        check(hcc.compute_row({"downloads": 3}) is None, "entry without id is skipped")
        check(hcc.compute_row("not an object") is None, "non-object entry is skipped")

    check(EDGE.is_file(), "fixtures/edge_datasets.json present")
    edge_entries = None
    if EDGE.is_file():
        edge_entries = json.loads(EDGE.read_text(encoding="utf-8"))
        check(isinstance(edge_entries, list) and len(edge_entries) == 4,
              "edge fixture has exactly 4 entries")
    if isinstance(edge_entries, list):
        erows = hcc.rows_for(edge_entries)
        check([r["score"] for r in erows] == [2, 0, 0, 1],
              "edge scores are 2,0,0,1 (got %r)" % ([r["score"] for r in erows],))
        es = hcc.summarize(edge_entries, erows)
        check(es == EXPECTED_EDGE_SUMMARY, "edge summary exact (got %r)" % (es,))

    check(JSONL.is_file(), "fixtures/jsonl_input.jsonl present")
    jsonl_entries = None
    if JSONL.is_file():
        lines = [ln for ln in JSONL.read_text(encoding="utf-8").splitlines() if ln.strip()]
        check(len(lines) == 3, "jsonl fixture has exactly 3 lines (got %d)" % len(lines))
        check(all(ln.strip().startswith("{") for ln in lines), "jsonl fixture lines are objects")
        jsonl_entries = hcc.load_entries(JSONL)
        check([e.get("id") for e in jsonl_entries] == ["jsonl/full", "jsonl/empty", "jsonl/partial"],
              "jsonl fixture ids exact (got %r)" % ([e.get("id") for e in jsonl_entries],))
    if isinstance(jsonl_entries, list):
        jrows = hcc.rows_for(jsonl_entries)
        check(jrows == EXPECTED_JSONL_JSON, "jsonl rows exact (got %r)" % (jrows,))
        check([r["score"] for r in jrows] == [5, 0, 2], "jsonl scores are 5,0,2")
        js = hcc.summarize(jsonl_entries, jrows)
        check(js == EXPECTED_JSONL_SUMMARY, "jsonl summary exact (got %r)" % (js,))

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        copied = td / "in.json"
        copied.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
        out = td / "card_completeness.csv"
        json_out = td / "rows.json"
        rc = run([copied, "-o", out, "--json-output", json_out])
        check(rc.returncode == 0, "CLI with --json-output exits 0 (got %d: %s)" % (rc.returncode, rc.stderr))
        check("5 rows" in rc.stdout, "CLI reports 5 rows (got %r)" % rc.stdout)
        if out.is_file():
            table = read_table(out)
            check(table[0] == EXPECTED_HEADER, "CSV header exact (got %r)" % (table[0],))
            check(table[1:] == EXPECTED_ROWS, "CSV rows exact (got %r)" % (table[1:],))
        if json_out.is_file():
            got_json = json.loads(json_out.read_text(encoding="utf-8"))
            check(got_json == EXPECTED_JSON_ROWS, "--json-output JSON rows exact (got %r)" % (got_json,))
            check([list(r.keys()) for r in got_json] == [EXPECTED_HEADER] * 5,
                  "JSON rows keep CSV field order")
            check(all(isinstance(r["has_license"], bool) and isinstance(r["downloads"], int)
                      and isinstance(r["score"], int) for r in got_json),
                  "JSON rows use native bool/int types")
        # --json-output on JSONL input, combined with --min-score and --summary.
        jsonl_copy = td / "in.jsonl"
        jsonl_copy.write_text(JSONL.read_text(encoding="utf-8"), encoding="utf-8")
        out_j = td / "jsonl.csv"
        json_j = td / "jsonl.json"
        rc_j = run([jsonl_copy, "-o", out_j, "--json-output", json_j, "--min-score", "2", "--summary"])
        check(rc_j.returncode == 0, "jsonl + --json-output + --min-score 2 + --summary exits 0 (got %d: %s)" % (rc_j.returncode, rc_j.stderr))
        try:
            got_js = json.loads(rc_j.stdout)
        except ValueError:
            got_js = None
        check(got_js == EXPECTED_JSONL_SUMMARY, "jsonl --summary JSON exact (got %r)" % (got_js,))
        if json_j.is_file():
            got_jj = json.loads(json_j.read_text(encoding="utf-8"))
            check(got_jj == [EXPECTED_JSONL_JSON[0], EXPECTED_JSONL_JSON[2]],
                  "jsonl --json-output with --min-score 2 keeps scores 5 and 2 only (got %r)" % (got_jj,))
            check([list(r.keys()) for r in got_jj] == [EXPECTED_HEADER] * 2,
                  "jsonl JSON rows keep CSV field order")
        if out_j.is_file():
            check(read_table(out_j)[1:] == [EXPECTED_JSONL_ROWS[0], EXPECTED_JSONL_ROWS[2]],
                  "jsonl CSV with --min-score 2 keeps scores 5 and 2 only (got %r)" % (read_table(out_j)[1:],))
        # Full unfiltered jsonl JSON output.
        json_full = td / "jsonl_full.json"
        check(run([jsonl_copy, "-o", td / "full.csv", "--json-output", json_full]).returncode == 0
              and json.loads(json_full.read_text(encoding="utf-8")) == EXPECTED_JSONL_JSON,
              "jsonl --json-output unfiltered JSON exact")
        # --summary still works and writes JSON output too.
        out_s = td / "summary.csv"
        json_s = td / "summary.json"
        rc_s = run([copied, "-o", out_s, "--summary", "--json-output", json_s])
        check(rc_s.returncode == 0, "--summary with --json-output exits 0 (got %d)" % rc_s.returncode)
        try:
            got_s = json.loads(rc_s.stdout)
        except ValueError:
            got_s = None
        check(got_s == EXPECTED_SAMPLE_SUMMARY, "--summary JSON exact (got %r)" % (got_s,))
        check(json_s.is_file() and json.loads(json_s.read_text(encoding="utf-8")) == EXPECTED_JSON_ROWS,
              "--json-output still writes all rows with --summary")
        # Edge fixture summary and min-score (existing behaviour).
        edge_copy = td / "edge.json"
        edge_copy.write_text(EDGE.read_text(encoding="utf-8"), encoding="utf-8")
        out_e = td / "edge.csv"
        rc_e = run([edge_copy, "-o", out_e, "--summary"])
        try:
            got_e = json.loads(rc_e.stdout)
        except ValueError:
            got_e = None
        check(got_e == EXPECTED_EDGE_SUMMARY, "edge --summary JSON exact (got %r)" % (got_e,))
        if out_e.is_file():
            check(read_table(out_e)[1:] == EXPECTED_EDGE_ROWS, "edge CSV rows exact")
        out_f = td / "filtered.csv"
        rc_f = run([copied, "-o", out_f, "--min-score", "4", "--summary"])
        check(rc_f.returncode == 0 and read_table(out_f)[1:] == EXPECTED_ROWS[:2],
              "--min-score 4 keeps only 5 and 4 rows")
        check(json.loads(rc_f.stdout) == EXPECTED_SAMPLE_SUMMARY, "summary over all entries with --min-score")
        out_f0 = td / "header_only.csv"
        rc_f0 = run([edge_copy, "-o", out_f0, "--min-score", "3"])
        check(rc_f0.returncode == 0 and read_table(out_f0) == [EXPECTED_HEADER], "--min-score 3 header only")
        # Error cases: exit 2.
        bad = td / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        bad_out = td / "bad.csv"
        check(run([bad, "-o", bad_out]).returncode == 2 and not bad_out.exists(), "invalid JSON exits 2")
        bad_jsonl = td / "bad.jsonl"
        bad_jsonl.write_text('{"id": "x"}\n{not json}\n', encoding="utf-8")
        check(run([bad_jsonl, "-o", td / "badjl.csv"]).returncode == 2, "invalid JSONL line exits 2")
        obj = td / "obj.json"
        obj.write_text(json.dumps({"id": "x"}), encoding="utf-8")
        check(run([obj, "-o", td / "obj.csv"]).returncode == 2, "non-list JSON exits 2")
        empty = td / "empty.json"
        empty.write_text("[]", encoding="utf-8")
        check(run([empty, "-o", td / "empty.csv"]).returncode == 2, "empty list exits 2")
        check(run([td / "missing.json"]).returncode == 2, "missing input exits 2")
        check(run([]).returncode == 2, "no arguments exits 2")
        check(run([copied, "--bogus"]).returncode == 2, "unknown option exits 2")
        check(run([copied, "-o"]).returncode == 2, "-o without a path exits 2")
        check(run([copied, "--json-output"]).returncode == 2, "--json-output without a path exits 2")
        check(run([copied, copied]).returncode == 2, "two inputs exits 2")
        check(run([copied, "--min-score", "6"]).returncode == 2, "--min-score 6 exits 2")
        check(run([copied, "--min-score", "x"]).returncode == 2, "--min-score x exits 2")
        rh = run(["--help"])
        check(rh.returncode == 0 and "card_completeness.csv" in rh.stdout
              and "--summary" in rh.stdout and "--min-score" in rh.stdout
              and "--json-output" in rh.stdout,
              "--help exits 0 and names output, --summary, --min-score, --json-output")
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
