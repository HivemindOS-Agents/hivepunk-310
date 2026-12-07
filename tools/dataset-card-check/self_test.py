"""Offline self-test for dataset-card-check.

Run alone from this folder, no arguments, no network:
    python3 self_test.py

Uses temp files only. Prints SELFTEST PASS and exits 0 only when every
check passes.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "dataset_card_check.py"

GOOD_README = "---\nlicense: cc0-1.0\ntitle: Tiny sample\n---\n\n# Tiny sample\n"
NO_FRONT = "# Tiny sample\n\nlicense: cc0-1.0\n"
NO_LICENSE = "---\ntitle: Tiny sample\n---\n\n# Tiny\n"
GOOD_CSV = "a,b\n1,2\n3,4\n"
RAGGED_CSV = "a,b\n1,2,3\n4,5\n"
EMPTY_CSV = ""

FAILURES = []


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def run(args, cwd):
    return subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args],
                          cwd=str(cwd), capture_output=True, text=True)


def main():
    sys.path.insert(0, str(HERE))
    import dataset_card_check as dcc

    check(TOOL.is_file(), "dataset_card_check.py present")
    check(HERE.joinpath("README.md").is_file(), "README.md present")
    check(dcc.front_matter_problems(GOOD_README) == [],
          "parser accepts a good README")
    check(dcc.front_matter_problems(NO_FRONT) ==
          ["does not start with a '---' YAML front matter line"],
          "parser rejects a README with no front matter")
    check(dcc.front_matter_problems(NO_LICENSE) ==
          ["front matter has no non-empty 'license'"],
          "parser flags a missing license")
    check(dcc.front_matter_problems("---\ntitle: t\nlicense: mit\n") ==
          ["front matter is not closed by a '---' line"],
          "parser flags unclosed front matter")
    check(dcc.front_matter_problems("---\ntitle: \"t\"\nlicense: 'mit'\n---\n") == [],
          "quoted values are accepted")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        good = td / "good"
        write(good / "README.md", GOOD_README)
        write(good / "data.csv", GOOD_CSV)
        write(good / "notes.txt", "hello\n")

        r = run([good, "data.csv", "notes.txt"], td)
        check(r.returncode == 0,
              "good folder exits 0 (got %d: %s)" % (r.returncode, r.stderr))
        for line in ("PASS README.md exists",
                     "PASS README.md front matter (license, title)",
                     "PASS required file data.csv exists and is non-empty",
                     "PASS required file notes.txt exists and is non-empty",
                     "PASS CSV data.csv header and column counts",
                     "summary: 5 checks, 5 passed, 0 failed"):
            check(line in r.stdout,
                  "good output has %r (got %r)" % (line, r.stdout))
        checks = dcc.run_checks(good, ["data.csv", "notes.txt"])
        check(len(checks) == 5 and not any(p for _, p in checks),
              "run_checks: 5 checks, no problems")
        check(dcc.csv_problems(good / "data.csv") == [],
              "csv_problems accepts a good CSV")

        # a CSV in a subfolder must be ignored (not recursive)
        write(good / "sub" / "bad.csv", RAGGED_CSV)
        r = run([good, "data.csv"], td)
        check(r.returncode == 0 and "bad.csv" not in r.stdout,
              "subfolder CSV is ignored")

        cases = [
            ("no README", {"data.csv": GOOD_CSV}, ["data.csv"],
             "FAIL README.md exists"),
            ("no front matter", {"README.md": NO_FRONT, "data.csv": GOOD_CSV},
             ["data.csv"], "FAIL README.md front matter (license, title)"),
            ("no license", {"README.md": NO_LICENSE, "data.csv": GOOD_CSV},
             ["data.csv"], "front matter has no non-empty 'license'"),
            ("missing required",
             {"README.md": GOOD_README, "data.csv": GOOD_CSV},
             ["data.csv", "notes.txt"],
             "FAIL required file notes.txt exists and is non-empty: missing file"),
            ("empty required", {"README.md": GOOD_README, "notes.txt": ""},
             ["notes.txt"],
             "FAIL required file notes.txt exists and is non-empty: file is empty"),
            ("ragged CSV", {"README.md": GOOD_README, "data.csv": RAGGED_CSV},
             ["data.csv"], "line 2 has 3 columns, header has 2"),
            ("empty CSV", {"README.md": GOOD_README, "data.csv": EMPTY_CSV},
             ["data.csv"], "CSV is empty (no header row)"),
            ("blank header", {"README.md": GOOD_README, "data.csv": ",,\n1,2\n"},
             ["data.csv"], "header row is blank"),
        ]
        for name, files, required, expect in cases:
            folder = td / ("case-" + name.replace(" ", "-"))
            for fname, text in files.items():
                write(folder / fname, text)
            r = run([folder] + required, td)
            check(r.returncode == 1,
                  "%s: exits 1 (got %d)" % (name, r.returncode))
            check(expect in r.stdout,
                  "%s: output has %r (got %r)" % (name, expect, r.stdout))
            check("summary:" in r.stdout, "%s: prints a summary" % name)

        e1 = run([], td)
        check(e1.returncode == 2, "no arguments exit 2")
        e2 = run([td / "nope"], td)
        check(e2.returncode == 2, "missing folder exit 2")
        e3 = run(["--help"], td)
        check(e3.returncode == 0 and "Exit codes" in e3.stdout,
              "--help exits 0 and documents exit codes")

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
