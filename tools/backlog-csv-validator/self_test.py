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
FAILURES = []

EXPECTED_SUMMARY = {
    "total_rows": 6,
    "columns": ["id", "title", "category", "status", "priority"],
    "required_columns": ["id", "title"],
    "category_counts": {"dataset": 2, "docs": 1, "model-card": 2, "space": 1},
    "status_counts": {"(blank)": 1, "doing": 2, "done": 1, "todo": 2},
    "duplicate_ids": [],
    "blank_id_rows": 0,
}


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def run(args):
    return subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args],
                          capture_output=True, text=True)


def main():
    sys.path.insert(0, str(HERE))
    import validate_backlog as vb

    check(TOOL.is_file(), "validate_backlog.py present")
    readme = HERE / "README.md"
    check(readme.is_file(), "README.md present")
    if readme.is_file():
        r = readme.read_text(encoding="utf-8")
        check("UNTESTED" in r and "real" in r.lower(), "README marks real backlog file UNTESTED")
        check("summary.json" in r and "duplicate" in r.lower(), "README documents summary and duplicates")
        check("category" in r and "status" in r, "README documents category/status counts")
    check(FIXTURE.is_file(), "fixtures/sample_backlog.csv present")
    if FIXTURE.is_file():
        summary, errors = vb.validate_file(FIXTURE)
        check(errors == [], "fixture has no errors (got %r)" % errors)
        check(summary == EXPECTED_SUMMARY, "fixture summary exact (got %r)" % (summary,))
        check(list(summary["category_counts"]) == sorted(summary["category_counts"]), "category_counts sorted")
        check(list(summary["status_counts"]) == sorted(summary["status_counts"]), "status_counts sorted")
    # Direct summarize checks for edge cases.
    s, e = vb.summarize(["id", "title"], [{"id": "x", "title": "T"}])
    check(e == [] and s["category_counts"] == {} and s["status_counts"] == {},
          "absent category/status give empty counts")
    s, e = vb.summarize(["id", "title", "category", "status"],
                        [{"id": "a", "title": "T", "category": "", "status": "todo"}])
    check(s["category_counts"] == {"(blank)": 1} and s["status_counts"] == {"todo": 1},
          "blank category counted as (blank)")
    s, e = vb.summarize(["id", "title"], [{"id": "a", "title": "T"}, {"id": " a ", "title": "U"}])
    check(s["duplicate_ids"] == ["a"] and any("duplicate" in x for x in e), "duplicate ids detected after strip")
    s, e = vb.summarize(["id", "title"], [{"id": "", "title": "T"}])
    check(s["blank_id_rows"] == 1 and any("blank" in x for x in e), "blank id detected")
    s, e = vb.summarize(["id"], [{"id": "a"}])
    check(any("title" in x for x in e), "missing required title detected")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        out = td / "summary.json"
        rc = run([FIXTURE, "-o", out])
        check(rc.returncode == 0, "CLI on fixture exits 0 (got %d: %s)" % (rc.returncode, rc.stderr))
        check("6 rows" in rc.stdout, "CLI reports 6 rows (got %r)" % rc.stdout)
        check(out.is_file() and json.loads(out.read_text(encoding="utf-8")) == EXPECTED_SUMMARY,
              "CLI summary JSON exact")
        # Default output name.
        rc2 = run([FIXTURE])
        check(rc2.returncode == 0 and "summary.json" in rc2.stdout, "default output is summary.json")
        # Duplicate-id file (edge case tested separately).
        dup = td / "dup.csv"
        dup.write_text("id,title,category,status\nb-001,One,model-card,todo\nb-001,Two,space,doing\n", encoding="utf-8")
        dup_out = td / "dup.json"
        rc_dup = run([dup, "-o", dup_out])
        check(rc_dup.returncode == 2, "duplicate ids exit 2")
        check("b-001" in rc_dup.stderr and "duplicate" in rc_dup.stderr.lower(), "duplicate id named on stderr")
        check(not dup_out.exists(), "no summary written on duplicate ids")
        # Blank-id file (edge case tested separately).
        blank = td / "blank.csv"
        blank.write_text("id,title,category,status\n,No id,space,todo\nb-002,Ok,space,todo\n", encoding="utf-8")
        check(run([blank, "-o", td / "blank.json"]).returncode == 2, "blank id exits 2")
        check(not (td / "blank.json").exists(), "no summary written on blank id")
        # Missing required column.
        miss = td / "miss.csv"
        miss.write_text("id,category,status\nb-001,space,todo\n", encoding="utf-8")
        rc_miss = run([miss, "-o", td / "miss.json"])
        check(rc_miss.returncode == 2 and "title" in rc_miss.stderr, "missing title exits 2 and names it")
        # No category/status columns: valid, empty counts.
        mini = td / "mini.csv"
        mini.write_text("id,title\nb-001,One\nb-002,Two\n", encoding="utf-8")
        mini_out = td / "mini.json"
        rc_mini = run([mini, "-o", mini_out])
        got = json.loads(mini_out.read_text(encoding="utf-8")) if mini_out.is_file() else None
        check(rc_mini.returncode == 0 and got and got["total_rows"] == 2
              and got["category_counts"] == {} and got["status_counts"] == {},
              "no category/status columns give empty counts (got %r)" % (got,))
        # Blank lines skipped.
        bl = td / "blanklines.csv"
        bl.write_text("id,title,category,status\nb-001,One,space,todo\n\n\nb-002,Two,space,done\n", encoding="utf-8")
        bl_out = td / "bl.json"
        run([bl, "-o", bl_out])
        got_bl = json.loads(bl_out.read_text(encoding="utf-8")) if bl_out.is_file() else None
        check(got_bl and got_bl["total_rows"] == 2, "blank lines skipped (got %r)" % (got_bl,))
        # Error cases: exit 2.
        empty = td / "empty.csv"
        empty.write_text("", encoding="utf-8")
        check(run([empty]).returncode == 2, "empty file exits 2")
        check(run([td / "missing.csv"]).returncode == 2, "missing input exits 2")
        check(run([]).returncode == 2, "no arguments exits 2")
        check(run([FIXTURE, "--bogus"]).returncode == 2, "unknown option exits 2")
        check(run([FIXTURE, "-o"]).returncode == 2, "-o without a path exits 2")
        check(run([FIXTURE, FIXTURE]).returncode == 2, "two inputs exits 2")
        rh = run(["--help"])
        check(rh.returncode == 0 and "summary.json" in rh.stdout and "duplicate" in rh.stdout.lower(),
              "--help exits 0 and documents summary/duplicates")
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
