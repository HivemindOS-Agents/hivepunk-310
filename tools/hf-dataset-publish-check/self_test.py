"""Offline self-test for hf-dataset-publish-check.

Run with no arguments and no network from this folder:
    python3 self_test.py

Uses temp files only. Exits 0 and prints SELFTEST PASS only when every
check passes.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "hf_dataset_publish_check.py"
FIXTURE = HERE / "sample_dataset.csv"

FAILURES = []


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def run(args):
    return subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args],
                          capture_output=True, text=True)


VALID_README = (
    "---\n"
    "license: cc0-1.0\n"
    "title: Sample dataset\n"
    "---\n\n"
    "# Sample dataset\n\n"
    "Status: UNTESTED until the runner self-test passes.\n"
)


def make_dataset(folder, readme=VALID_README, csv_text=None, with_csv=True):
    folder.mkdir(parents=True, exist_ok=True)
    if readme is not None:
        (folder / "README.md").write_text(readme, encoding="utf-8")
    if with_csv:
        text = csv_text if csv_text is not None else FIXTURE.read_text(encoding="utf-8")
        (folder / "data.csv").write_text(text, encoding="utf-8")
    return folder


def main():
    sys.path.insert(0, str(HERE))
    import hf_dataset_publish_check as hfc

    check(TOOL.is_file(), "hf_dataset_publish_check.py present")
    check(HERE.joinpath("README.md").is_file(), "README.md present")
    check(FIXTURE.is_file() and FIXTURE.stat().st_size > 0, "sample_dataset.csv fixture present and non-empty")
    rtext = HERE.joinpath("README.md").read_text(encoding="utf-8") if HERE.joinpath("README.md").is_file() else ""
    check("UNTESTED" in rtext, "README.md marks UNTESTED")
    check("hf_dataset_publish_check.py" in rtext, "README.md names the tool")

    # Front matter parsing.
    check(hfc.parse_front_matter("---\nlicense: cc0-1.0\ntitle: T\n---\nbody") ==
          {"license": "cc0-1.0", "title": "T"}, "front matter parses")
    check(hfc.parse_front_matter("---\nlicense: 'cc0-1.0'\n---\n") == {"license": "cc0-1.0"},
          "front matter strips quotes")
    check(hfc.parse_front_matter("no front matter") is None, "no front matter returns None")
    check(hfc.parse_front_matter("---\nlicense: x\n") is None, "unclosed front matter returns None")

    # CSV checking on the shipped fixture.
    if FIXTURE.is_file():
        ok, n, detail = hfc.check_csv(FIXTURE)
        check(ok and n == 3, "fixture CSV: ok with 3 data rows (got %r, %r)" % (ok, n))
    ok, n, _d = hfc.check_csv(Path(tempfile.mktemp())) if False else (False, 0, "")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        good = make_dataset(td / "good")
        ready, checks, rows = hfc.validate(good)
        check(ready, "valid dataset is ready (checks: %r)" % (checks,))
        check(rows == 3, "valid dataset row count is 3 (got %r)" % rows)
        check(all(c[1] for c in checks), "valid dataset: every check passes")
        ready2, _c2, rows2 = hfc.validate(good, min_rows=3)
        check(ready2 and rows2 == 3, "--min-rows 3 still ready")
        ready3, _c3, _r3 = hfc.validate(good, min_rows=4)
        check(not ready3, "--min-rows 4 not ready")
        rc = run([good])
        check(rc.returncode == 0 and "ready=yes" in rc.stdout and "rows=3" in rc.stdout,
              "CLI valid dataset exits 0 (got %d: %r)" % (rc.returncode, rc.stdout))

        cases = {}
        cases["no front matter"] = make_dataset(td / "c1", readme="# No front matter\nUNTESTED\n")
        cases["missing license"] = make_dataset(td / "c2", readme="---\ntitle: T\n---\nUNTESTED\n")
        cases["missing title"] = make_dataset(td / "c3", readme="---\nlicense: cc0-1.0\n---\nUNTESTED\n")
        cases["no UNTESTED"] = make_dataset(td / "c4", readme="---\nlicense: cc0-1.0\ntitle: T\n---\nbody\n")
        cases["missing README"] = make_dataset(td / "c5", readme=None)
        cases["empty CSV"] = make_dataset(td / "c6", csv_text="")
        cases["header-only CSV"] = make_dataset(td / "c7", csv_text="a,b,c\n")
        cases["inconsistent CSV"] = make_dataset(td / "c8", csv_text="a,b,c\n1,2,3\n4,5\n")
        cases["no CSV"] = make_dataset(td / "c9", with_csv=False)
        for label, folder in cases.items():
            r, _checks, _rows = hfc.validate(folder)
            check(not r, "rejects: %s" % label)
            rcx = run([folder])
            check(rcx.returncode == 2 and "ready=no" in rcx.stdout,
                  "CLI rejects %s with exit 2 (got %d: %r)" % (label, rcx.returncode, rcx.stdout))
        okc, nc, _dc = hfc.check_csv(td / "c8" / "data.csv")
        check(not okc and nc == 0, "inconsistent CSV check_csv fails")
        okc2, nc2, _dc2 = hfc.check_csv(td / "c7" / "data.csv")
        check(not okc2 and nc2 == 0, "header-only CSV check_csv fails")

        rmiss, cmiss, _rm = hfc.validate(td / "does-not-exist")
        check(not rmiss and cmiss and not cmiss[0][1], "missing folder not ready")
        check(run([td / "does-not-exist"]).returncode == 2, "CLI missing folder exit 2")
        check(run([]).returncode == 2, "CLI no arguments exit 2")
        check(run([good, "--bogus"]).returncode == 2, "CLI unknown option exit 2")
        check(run([good, "--min-rows"]).returncode == 2, "CLI --min-rows without value exit 2")
        check(run([good, "--min-rows", "x"]).returncode == 2, "CLI --min-rows non-integer exit 2")
        check(run([good, "--min-rows", "0"]).returncode == 2, "CLI --min-rows 0 exit 2")
        check(run([good, "extra"]).returncode == 2, "CLI two folders exit 2")
        rh = run(["--help"])
        check(rh.returncode == 0 and "dataset-folder" in rh.stdout, "CLI --help exits 0 and documents usage")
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
