"""dataset_card_check.py - stdlib checks for a small dataset folder.

Usage:
    python3 dataset_card_check.py <folder> [required-file ...]
    python3 dataset_card_check.py --help

Prints one PASS/FAIL line per check:
  - README.md exists;
  - README.md starts with '---' YAML front matter, closed by a '---' line,
    holding a non-empty 'license' and 'title' (flat key: value lines only);
  - every required file exists, is a file and is non-empty;
  - every *.csv directly in the folder (sorted, not recursive) has a
    non-blank header and every row has the header's column count.

Each FAIL line shows the first problem, with ' (+N more)' when there are
more. The last line is 'summary: N checks, P passed, F failed'.

Exit codes: 0 all checks passed, 1 at least one failed, 2 usage error or
missing folder. Reads only the folder given; no network, no uploads.
"""
import csv
import sys
from pathlib import Path

FRONT_KEYS = ("license", "title")


def front_matter_problems(text):
    """Problems with a README's leading YAML front matter (empty = fine)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ["does not start with a '---' YAML front matter line"]
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            end = i
            break
    if end is None:
        return ["front matter is not closed by a '---' line"]
    keys = {}
    for line in lines[1:end]:
        s = line.strip()
        if not s or s.startswith("#") or ":" not in s:
            continue
        k, v = s.split(":", 1)
        keys[k.strip().lower()] = v.strip().strip("'\"")
    return ["front matter has no non-empty %r" % k
            for k in FRONT_KEYS if not keys.get(k)]


def csv_problems(path):
    """Problems with one CSV file (empty = fine)."""
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return ["cannot read CSV: %s" % exc]
    if not rows:
        return ["CSV is empty (no header row)"]
    header = rows[0]
    problems = []
    if not any(c.strip() for c in header):
        problems.append("header row is blank")
    width = len(header)
    for n, row in enumerate(rows[1:], start=2):
        if not row:
            problems.append("line %d is blank" % n)
        elif len(row) != width:
            problems.append("line %d has %d columns, header has %d"
                            % (n, len(row), width))
    return problems


def run_checks(folder, required):
    """Return a list of (label, problems) in check order."""
    folder = Path(folder)
    checks = []
    readme = folder / "README.md"
    checks.append(("README.md exists",
                   [] if readme.is_file() else ["missing README.md"]))
    if readme.is_file():
        try:
            problems = front_matter_problems(readme.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as exc:
            problems = ["cannot read README.md: %s" % exc]
        checks.append(("README.md front matter (license, title)", problems))
    for name in required:
        p = folder / name
        if not p.is_file():
            problems = ["missing file"]
        elif p.stat().st_size == 0:
            problems = ["file is empty"]
        else:
            problems = []
        checks.append(("required file %s exists and is non-empty" % name, problems))
    for p in sorted(folder.glob("*.csv")):
        if p.is_file():
            checks.append(("CSV %s header and column counts" % p.name,
                           csv_problems(p)))
    return checks


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    if not argv:
        print("usage: python3 dataset_card_check.py <folder> "
              "[required-file ...]", file=sys.stderr)
        return 2
    folder = Path(argv[0])
    required = argv[1:]
    if not folder.is_dir():
        print("error: not a folder: %s" % folder, file=sys.stderr)
        return 2
    checks = run_checks(folder, required)
    failed = 0
    for label, problems in checks:
        if problems:
            failed += 1
            extra = ""
            if len(problems) > 1:
                extra = " (+%d more)" % (len(problems) - 1)
            print("FAIL %s: %s%s" % (label, problems[0], extra))
        else:
            print("PASS %s" % label)
    print("summary: %d checks, %d passed, %d failed"
          % (len(checks), len(checks) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
