"""Offline self-test for hf-dataset-publish-check.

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
TOOL = HERE / "hf_dataset_publish_check.py"
FIXTURE_DIR = HERE / "fixtures" / "qwen-backlog-inventory"
FIXTURE_CSV = FIXTURE_DIR / "backlog_inventory.csv"
FIXTURE_README_FILE = FIXTURE_DIR / "README.md"

FAILURES = []


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def run(args):
    return subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args],
                          capture_output=True, text=True)


def make_fixture(folder, readme="__fixture__", csv_text=None, with_csv=True):
    folder.mkdir(parents=True, exist_ok=True)
    if readme == "__fixture__":
        readme = FIXTURE_README_FILE.read_text(encoding="utf-8") if FIXTURE_README_FILE.is_file() else None
    if readme is not None:
        (folder / "README.md").write_text(readme, encoding="utf-8")
    if with_csv:
        text = csv_text if csv_text is not None else FIXTURE_CSV.read_text(encoding="utf-8")
        (folder / "backlog_inventory.csv").write_text(text, encoding="utf-8")
    return folder


def main():
    sys.path.insert(0, str(HERE))
    import hf_dataset_publish_check as hfc

    check(TOOL.is_file(), "hf_dataset_publish_check.py present")
    readme_here = HERE / "README.md"
    check(readme_here.is_file(), "README.md present")
    if readme_here.is_file():
        rtext = readme_here.read_text(encoding="utf-8")
        check("UNTESTED" in rtext, "README.md marks UNTESTED")
        check("hf_dataset_publish_check.py" in rtext, "README.md names the tool")
        check("--json" in rtext, "README.md documents --json")
    check(FIXTURE_CSV.is_file() and FIXTURE_CSV.stat().st_size > 0,
          "fixtures/qwen-backlog-inventory/backlog_inventory.csv present and non-empty")
    check(FIXTURE_README_FILE.is_file() and FIXTURE_README_FILE.stat().st_size > 0,
          "fixtures/qwen-backlog-inventory/README.md present as a real file and non-empty")
    if FIXTURE_README_FILE.is_file():
        ftext = FIXTURE_README_FILE.read_text(encoding="utf-8")
        fm = hfc.parse_front_matter(ftext)
        check(fm == {"license": "cc0-1.0", "title": "Qwen backlog inventory (sample)"},
              "fixture README front matter is license cc0-1.0 with title (got %r)" % (fm,))
        check("UNTESTED" in ftext, "fixture README.md marks UNTESTED")

    # Front matter parsing.
    check(hfc.parse_front_matter("---\nlicense: cc0-1.0\ntitle: T\n---\nbody") ==
          {"license": "cc0-1.0", "title": "T"}, "front matter parses")
    check(hfc.parse_front_matter("---\nlicense: 'cc0-1.0'\n---\n") == {"license": "cc0-1.0"},
          "front matter strips quotes")
    check(hfc.parse_front_matter("no front matter") is None, "no front matter returns None")
    check(hfc.parse_front_matter("---\nlicense: x\n") is None, "unclosed front matter returns None")

    if FIXTURE_CSV.is_file():
        ok, n, _d = hfc.check_csv(FIXTURE_CSV)
        check(ok and n == 3, "fixture CSV ok with 3 data rows (got %r, %r)" % (ok, n))

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        good = make_fixture(td / "good")
        ready, checks, rows = hfc.validate(good)
        check(ready, "valid dataset is ready (checks: %r)" % (checks,))
        check(rows == 3, "valid dataset row count is 3 (got %r)" % rows)
        check(all(c[1] for c in checks), "valid dataset: every check passes")
        check((good / "README.md").read_text(encoding="utf-8") == FIXTURE_README_FILE.read_text(encoding="utf-8"),
              "temp valid copy README.md is a copy of the fixture README.md file")

        rep = hfc.build_report(good)
        check(set(rep) == {"folder", "ready", "row_count", "min_rows", "checks", "reasons"},
              "report keys are the documented set (got %r)" % sorted(rep))
        check(rep["ready"] is True and rep["row_count"] == 3 and rep["min_rows"] == 1,
              "report: ready/row_count/min_rows (got %r)" % rep)
        check(rep["reasons"] == [], "report: no reasons when ready (got %r)" % rep["reasons"])
        check(rep["checks"] and all(c["passed"] and "name" in c and "detail" in c
                                    for c in rep["checks"]), "report: every check passed")
        check(all(isinstance(c["passed"], bool) for c in rep["checks"]),
              "report: passed values are booleans")
        rep2 = hfc.build_report(good, min_rows=4)
        check(rep2["ready"] is False and rep2["reasons"], "report: min_rows 4 not ready with reasons")

        rc = run(["--json", good])
        check(rc.returncode == 0, "CLI --json ready exits 0 (got %d)" % rc.returncode)
        try:
            parsed = json.loads(rc.stdout)
        except ValueError as exc:
            parsed = None
            check(False, "CLI --json prints valid JSON (%s)" % exc)
        if parsed is not None:
            check(parsed["ready"] is True and parsed["row_count"] == 3,
                  "CLI --json ready/row_count (got %r)" % parsed)
            check(parsed["reasons"] == [], "CLI --json reasons empty when ready")
        rc0 = run([good])
        check(rc0.returncode == 0 and "ready=yes" in rc0.stdout and "rows=3" in rc0.stdout,
              "CLI plain output unchanged (got %d: %r)" % (rc0.returncode, rc0.stdout))

        cases = {}
        cases["no front matter"] = make_fixture(td / "c1", readme="# No front matter\nUNTESTED\n")
        cases["missing license"] = make_fixture(td / "c2", readme="---\ntitle: T\n---\nUNTESTED\n")
        cases["missing title"] = make_fixture(td / "c3", readme="---\nlicense: cc0-1.0\n---\nUNTESTED\n")
        cases["no UNTESTED"] = make_fixture(
            td / "c4", readme="---\nlicense: cc0-1.0\ntitle: T\n---\nbody\n")
        cases["missing README"] = make_fixture(td / "c5", readme=None)
        cases["empty CSV"] = make_fixture(td / "c6", csv_text="")
        cases["header-only CSV"] = make_fixture(td / "c7", csv_text="a,b,c\n")
        cases["inconsistent CSV"] = make_fixture(td / "c8", csv_text="a,b,c\n1,2,3\n4,5\n")
        cases["no CSV"] = make_fixture(td / "c9", with_csv=False)
        for label, folder in cases.items():
            r, _checks, _rows = hfc.validate(folder)
            check(not r, "rejects: %s" % label)
            brep = hfc.build_report(folder)
            check(brep["ready"] is False, "report not ready for %s" % label)
            check(len(brep["reasons"]) >= 1, "report has reasons for %s (got %r)" % (label, brep["reasons"]))
            check(any(not c["passed"] for c in brep["checks"]),
                  "report has a failing check for %s" % label)
            check(all(isinstance(x, str) for x in brep["reasons"]), "reasons are strings")
            rcx = run(["--json", folder])
            check(rcx.returncode == 2, "CLI --json rejects %s with exit 2 (got %d)" % (label, rcx.returncode))
            try:
                bj = json.loads(rcx.stdout)
            except ValueError as exc:
                bj = None
                check(False, "CLI --json valid JSON for %s (%s)" % (label, exc))
            if bj is not None:
                check(bj["ready"] is False and bj["reasons"],
                      "CLI --json report for %s: not ready with reasons" % label)
            rp = run([folder])
            check(rp.returncode == 2 and "ready=no" in rp.stdout,
                  "CLI plain rejects %s exit 2 (got %d)" % (label, rp.returncode))

        done = run(["--json", good, "--min-rows", "3"])
        check(done.returncode == 0 and json.loads(done.stdout)["ready"] is True,
              "CLI --json --min-rows 3 still ready")
        rmiss = run(["--json", td / "does-not-exist"])
        check(rmiss.returncode == 2, "CLI --json missing folder exit 2")
        mj = json.loads(rmiss.stdout) if rmiss.stdout.strip().startswith("{") else None
        check(mj is not None and mj["ready"] is False and mj["reasons"],
              "CLI --json missing folder report has reasons (got %r)" % rmiss.stdout)
        check(run([]).returncode == 2, "CLI no arguments exit 2")
        check(run(["--json"]).returncode == 2, "CLI --json without a folder exit 2")
        check(run([good, "--bogus"]).returncode == 2, "CLI unknown option exit 2")
        check(run([good, "--min-rows"]).returncode == 2, "CLI --min-rows without value exit 2")
        check(run([good, "--min-rows", "x"]).returncode == 2, "CLI --min-rows non-integer exit 2")
        check(run([good, "--min-rows", "0"]).returncode == 2, "CLI --min-rows 0 exit 2")
        check(run([good, "extra"]).returncode == 2, "CLI two folders exit 2")
        rh = run(["--help"])
        check(rh.returncode == 0 and "dataset-folder" in rh.stdout and "--json" in rh.stdout,
              "CLI --help exits 0 and documents --json")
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
