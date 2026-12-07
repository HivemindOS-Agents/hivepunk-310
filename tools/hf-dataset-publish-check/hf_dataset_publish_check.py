"""hf_dataset_publish_check.py - validate a folder is ready for Hugging Face upload.

Usage:
    python3 hf_dataset_publish_check.py <dataset-folder> [--min-rows N] [--json]
    python3 hf_dataset_publish_check.py --help

A folder is ready when all of these hold:
  - README.md exists, is non-empty, and starts with YAML front matter
    (--- ... ---) containing non-empty `license` and `title` keys.
  - README.md contains the marking UNTESTED.
  - At least one *.csv file (directly in the folder, not recursive) is
    non-empty, has a header row, has at least one data row, and every
    row has the same number of columns as the header.

Default output is one PASS/FAIL line per check plus a summary line. With
--json it prints one JSON object instead:

    {"checks": [{"name": ..., "passed": true, "detail": ...}, ...],
     "folder": ..., "min_rows": 1, "ready": true, "reasons": [],
     "row_count": 3}

`reasons` lists every failing check. Exit codes: 0 ready, 2 usage error /
missing folder / not ready. Nothing is written or uploaded. No network,
no third-party packages.
"""
import csv
import json
import sys
from pathlib import Path


def parse_front_matter(text):
    """Return dict of YAML front matter, or None if absent/unclosed."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    data = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return data
        if ":" in line and not line[0:1].isspace():
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip().strip('"').strip("'")
    return None


def check_csv(path):
    """Return (ok, row_count, detail) for one CSV file."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return False, 0, "unreadable: %s" % exc
    if not text.strip():
        return False, 0, "empty file"
    try:
        rows = list(csv.reader(text.splitlines()))
    except csv.Error as exc:
        return False, 0, "parse error: %s" % exc
    if not rows or not any(c.strip() for c in rows[0]):
        return False, 0, "no header row"
    width = len(rows[0])
    if width == 0:
        return False, 0, "empty header"
    bad = [i + 1 for i, r in enumerate(rows) if len(r) != width]
    if bad:
        return False, 0, "inconsistent column count on line(s) %s (expected %d)" % (
            ",".join(str(b) for b in bad), width)
    data_rows = rows[1:]
    if not data_rows:
        return False, 0, "header only, no data rows"
    return True, len(data_rows), "header=%d col(s), %d data row(s)" % (width, len(data_rows))


def validate(folder, min_rows=1):
    """Validate a dataset folder. Return (ready, checks, total_rows).

    checks is a list of (label, ok, detail) tuples.
    """
    folder = Path(folder)
    checks = []
    total_rows = 0
    if not folder.is_dir():
        return False, [("folder exists", False, "not a folder: %s" % folder)], 0
    checks.append(("folder exists", True, str(folder)))
    readme = folder / "README.md"
    if not readme.is_file():
        checks.append(("README.md present", False, "missing"))
    elif readme.stat().st_size == 0:
        checks.append(("README.md present", False, "empty"))
    else:
        checks.append(("README.md present", True, "%d bytes" % readme.stat().st_size))
        text = readme.read_text(encoding="utf-8", errors="replace")
        fm = parse_front_matter(text)
        if fm is None:
            checks.append(("YAML front matter", False, "no --- ... --- block at top"))
        else:
            checks.append(("YAML front matter", True, "keys: %s" % ",".join(sorted(fm))))
            checks.append(("license present", bool(fm.get("license")), fm.get("license", "")))
            checks.append(("title present", bool(fm.get("title")), fm.get("title", "")))
        checks.append(("UNTESTED marking", "UNTESTED" in text, "required in README.md"))
    csvs = sorted(p for p in folder.glob("*.csv") if p.is_file())
    if not csvs:
        checks.append(("at least one CSV", False, "no *.csv in folder"))
    else:
        checks.append(("at least one CSV", True, "%d file(s)" % len(csvs)))
        for path in csvs:
            ok, n, detail = check_csv(path)
            checks.append(("CSV %s" % path.name, ok, detail))
            if ok:
                total_rows += n
    checks.append(("row count >= %d" % min_rows, total_rows >= min_rows,
                   "%d data row(s)" % total_rows))
    ready = all(ok for _label, ok, _detail in checks)
    return ready, checks, total_rows


def reason(label, detail):
    return "%s -- %s" % (label, detail) if detail else label


def build_report(folder, min_rows=1):
    """Return a machine-readable readiness report as a plain dict."""
    ready, checks, total_rows = validate(folder, min_rows=min_rows)
    return {
        "folder": str(folder),
        "ready": bool(ready),
        "row_count": int(total_rows),
        "min_rows": int(min_rows),
        "checks": [{"name": label, "passed": bool(ok), "detail": detail}
                   for label, ok, detail in checks],
        "reasons": [reason(label, detail) for label, ok, detail in checks if not ok],
    }


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    min_rows = 1
    as_json = False
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            as_json = True
            i += 1
            continue
        if a == "--min-rows":
            if i + 1 >= len(argv):
                print("error: --min-rows needs a number", file=sys.stderr)
                return 2
            try:
                min_rows = int(argv[i + 1])
            except ValueError:
                print("error: --min-rows must be an integer", file=sys.stderr)
                return 2
            if min_rows < 1:
                print("error: --min-rows must be >= 1", file=sys.stderr)
                return 2
            i += 2
            continue
        if a.startswith("-") and len(a) > 1:
            print("error: unknown option %s" % a, file=sys.stderr)
            return 2
        rest.append(a)
        i += 1
    if len(rest) != 1:
        print("usage: python3 hf_dataset_publish_check.py <dataset-folder> "
              "[--min-rows N] [--json]", file=sys.stderr)
        return 2
    if as_json:
        report = build_report(rest[0], min_rows=min_rows)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["ready"] else 2
    ready, checks, total_rows = validate(rest[0], min_rows=min_rows)
    for label, ok, detail in checks:
        print("%s %s%s" % ("PASS" if ok else "FAIL", label, (" -- " + detail) if detail else ""))
    print("rows=%d ready=%s" % (total_rows, "yes" if ready else "no"))
    return 0 if ready else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
