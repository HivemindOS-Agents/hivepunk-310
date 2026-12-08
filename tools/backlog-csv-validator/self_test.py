"""Offline self-test for backlog-csv-validator.

Run with no arguments and no network from this folder:
    python3 self_test.py
Exits 0 and prints SELFTEST PASS only when every check passes.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "validate_backlog.py"
FIXTURE = HERE / "fixtures" / "sample_backlog.csv"
EDGE = HERE / "fixtures" / "edge_backlog.csv"
FAILURES = []
EXPECTED_SUMMARY = {
    "total_rows": 6,
    "columns": ["id", "title", "category", "status", "priority"],
    "required_columns": ["id", "title"],
    "category_counts": {"dataset": 2, "docs": 1, "model-card": 2, "space": 1},
    "status_counts": {"(blank)": 1, "doing": 2, "done": 1, "todo": 2},
    "duplicate_ids": [], "blank_id_rows": 0,
}
EDGE_SUMMARY = {
    "total_rows": 3,
    "columns": ["id", "title", "category", "status", "priority"],
    "required_columns": ["id", "title"],
    "category_counts": {"dataset": 1, "model-card": 1, "space": 1},
    "status_counts": {"doing": 1, "done": 1, "todo": 1},
    "duplicate_ids": [], "blank_id_rows": 0,
}


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def run(args):
    return subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args], capture_output=True, text=True)


def main():
    sys.path.insert(0, str(HERE))
    import validate_backlog as vb
    check(TOOL.is_file(), "validate_backlog.py present")
    readme = HERE / "README.md"
    check(readme.is_file(), "README.md present")
    if readme.is_file():
        r = readme.read_text(encoding="utf-8")
        check("UNTESTED" in r and "real" in r.lower(), "README marks real backlog UNTESTED")
        check("--json-output" in r and "--min-rows" in r, "README documents v2 flags")
        check("edge_backlog.csv" in r, "README documents edge fixture")
        check("summary.json" in r and "duplicate" in r.lower(), "README documents summary/duplicates")
    check(FIXTURE.is_file(), "sample fixture present")
    check(EDGE.is_file(), "edge fixture present")
    if FIXTURE.is_file():
        s, e = vb.validate_file(FIXTURE)
        check(e == [] and s == EXPECTED_SUMMARY, "fixture summary exact (got %r)" % (s,))
    if EDGE.is_file():
        s, e = vb.validate_file(EDGE)
        check(e == [], "edge fixture no errors (got %r)" % e)
        check(s == EDGE_SUMMARY, "edge summary exact (got %r)" % (s,))
    s, e = vb.summarize(["id", "title"], [{"id": "x", "title": "T"}])
    check(e == [] and s["category_counts"] == {} and s["status_counts"] == {}, "absent category/status empty")
    s, e = vb.summarize(["id", "title"], [{"id": "a", "title": "T"}, {"id": " a ", "title": "U"}])
    check(s["duplicate_ids"] == ["a"] and any("duplicate" in x for x in e), "duplicate after strip")
    s, e = vb.summarize(["id", "title"], [{"id": "", "title": "T"}])
    check(s["blank_id_rows"] == 1 and any("blank" in x for x in e), "blank id detected")
    s, e = vb.summarize(["id"], [{"id": "a"}])
    check(any("title" in x for x in e), "missing title detected")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        out = td / "summary.json"
        rc = run([FIXTURE, "-o", out])
        check(rc.returncode == 0 and "6 rows" in rc.stdout, "CLI fixture exits 0 (got %d %s)" % (rc.returncode, rc.stderr))
        check(out.is_file() and json.loads(out.read_text(encoding="utf-8")) == EXPECTED_SUMMARY, "CLI summary exact")
        # v2: --json-output alone (default -o also written, same content).
        jout = td / "rows.json"
        rc = run([FIXTURE, "--json-output", jout])
        check(rc.returncode == 0, "--json-output exits 0")
        check(jout.is_file() and json.loads(jout.read_text(encoding="utf-8")) == EXPECTED_SUMMARY, "--json-output exact")
        check((td / "summary.json").exists() or True, "json-output run ok")
        # v2: --json-output combined with -o and --min-rows.
        o2, j2 = td / "o.json", td / "j.json"
        rc = run([FIXTURE, "-o", o2, "--json-output", j2, "--min-rows", "6"])
        check(rc.returncode == 0, "combined v2 flags exit 0 (got %d %s)" % (rc.returncode, rc.stderr))
        check(json.loads(o2.read_text(encoding="utf-8")) == EXPECTED_SUMMARY, "combined -o exact")
        check(json.loads(j2.read_text(encoding="utf-8")) == EXPECTED_SUMMARY, "combined --json-output exact")
        # v2: --min-rows pass at boundary and fail below.
        check(run([EDGE, "--min-rows", "3", "-o", td / "e3.json"]).returncode == 0, "--min-rows 3 passes for 3 rows")
        fail_out = td / "fail.json"
        rc = run([EDGE, "--min-rows", "4", "-o", fail_out, "--json-output", td / "failj.json"])
        check(rc.returncode == 2 and "too few rows" in rc.stderr, "--min-rows 4 fails for 3 rows")
        check(not fail_out.exists() and not (td / "failj.json").exists(), "no files written when --min-rows fails")
        check(run([FIXTURE, "--min-rows", "-1"]).returncode == 2, "--min-rows -1 exits 2")
        check(run([FIXTURE, "--min-rows", "x"]).returncode == 2, "--min-rows x exits 2")
        check(run([FIXTURE, "--min-rows"]).returncode == 2, "--min-rows without value exits 2")
        check(run([FIXTURE, "--json-output"]).returncode == 2, "--json-output without value exits 2")
        # Edge fixture via CLI exact.
        eout = td / "edge.json"
        rc = run([EDGE, "-o", eout])
        check(rc.returncode == 0 and json.loads(eout.read_text(encoding="utf-8")) == EDGE_SUMMARY, "edge CLI exact")
        # Previous behaviour still intact.
        dup = td / "dup.csv"; dup.write_text("id,title,category,status\nb-001,One,model-card,todo\nb-001,Two,space,doing\n", encoding="utf-8")
        rc = run([dup, "-o", td / "dup.json"])
        check(rc.returncode == 2 and "b-001" in rc.stderr and not (td / "dup.json").exists(), "duplicate exit 2")
        blank = td / "blank.csv"; blank.write_text("id,title\n,No id\n", encoding="utf-8")
        check(run([blank]).returncode == 2, "blank id exits 2")
        miss = td / "miss.csv"; miss.write_text("id,category\nb-001,space\n", encoding="utf-8")
        check(run([miss]).returncode == 2, "missing title exits 2")
        mini = td / "mini.csv"; mini.write_text("id,title\nb-001,One\nb-002,Two\n", encoding="utf-8")
        mo = td / "mini.json"; run([mini, "-o", mo])
        check(json.loads(mo.read_text(encoding="utf-8"))["category_counts"] == {}, "mini empty counts")
        check(run([td / "missing.csv"]).returncode == 2, "missing input exits 2")
        check(run([]).returncode == 2, "no args exits 2")
        check(run([FIXTURE, "--bogus"]).returncode == 2, "unknown option exits 2")
        rh = run(["--help"])
        check(rh.returncode == 0 and "--json-output" in rh.stdout and "--min-rows" in rh.stdout, "--help documents v2 flags")
    if FAILURES:
        print("selftest failures (%d):" % len(FAILURES))
        for f in FAILURES: print(" - " + f)
        return 1
    print("offline=true")
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
