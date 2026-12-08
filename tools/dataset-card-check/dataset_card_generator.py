"""dataset_card_generator.py - scored summary -> HF dataset-card README.

Usage:
    python3 dataset_card_generator.py summary.json -o README.md
    python3 dataset_card_generator.py rows.csv -o README.md --title "My dataset"
    python3 dataset_card_generator.py rows.json -o README.md --license mit --language en --tag scored
    python3 dataset_card_generator.py --help

Inputs (local files only, no network, nothing uploaded):
  - JSON summary object: {"total_entries": int, "mean_score": float,
    "histogram": {"0".."5": int}, "entries_with_no_card_data": int}
    (the last key is optional; if absent it is reported as not
    provided, never invented).
  - JSON scored-rows array: objects with a "score" field (int 0-5)
    and optional has_* boolean fields. Histogram/total/mean and
    has_* counts are computed from the rows.
  - CSV with a "score" column (int 0-5) and optional has_* columns
    written as true/false/1/0. Same computation as rows.

Output is deterministic: same input and same flags give byte-equal
output. No timestamp, no absolute path, no invented value: title,
license, language and tags appear in front matter only if given
explicitly on the command line. Live upload is UNTESTED.

Score definitions (fixed text, matching the scorer's definitions):
  - has_license: cardData.license is a non-empty string or a non-empty
    list containing a non-empty string.
  - has_task_categories: cardData.task_categories likewise.
  - has_language: cardData.language likewise.
  - has_description: top-level description, or cardData.description,
    is a non-empty string after stripping whitespace.
  - score: 0-5, sum of the four has_* flags plus 1 when downloads > 0.

Exit codes: 0 written, 2 usage error / unreadable or invalid input /
score out of range / no usable rows.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

SCORES = ["0", "1", "2", "3", "4", "5"]
HAS_FIELDS = ["has_license", "has_task_categories", "has_language", "has_description"]
DEFINITIONS = (
    "- `has_license`: `cardData.license` is a non-empty string or a "
    "non-empty list containing a non-empty string.\n"
    "- `has_task_categories`: `cardData.task_categories` is a "
    "non-empty string or a non-empty list containing a non-empty string.\n"
    "- `has_language`: `cardData.language` is a non-empty string or a "
    "non-empty list containing a non-empty string.\n"
    "- `has_description`: the top-level `description`, or "
    "`cardData.description` if present, is a non-empty string after "
    "stripping whitespace.\n"
    "- `score`: 0-5, the sum of the four `has_*` flags plus 1 when "
    "`downloads > 0`."
)


def _score(value):
    n = int(value)
    if str(value).strip() != str(n) and not (isinstance(value, int)):
        # Accept e.g. "4" but reject "4.0" / "x" style values.
        if str(value).strip() not in SCORES:
            raise ValueError("bad score: %r" % (value,))
    if n < 0 or n > 5:
        raise ValueError("score out of range 0-5: %r" % (value,))
    return n


def _truthy(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes")
    return bool(value)


def _from_rows(rows):
    hist = Counter()
    has_counts = Counter()
    has_seen = {f: False for f in HAS_FIELDS}
    for row in rows:
        if not isinstance(row, dict) or "score" not in row:
            raise ValueError("row without a score field")
        hist[str(_score(row["score"]))] += 1
        for f in HAS_FIELDS:
            if f in row:
                has_seen[f] = True
                if _truthy(row[f]):
                    has_counts[f] += 1
    total = len(rows)
    if total == 0:
        raise ValueError("no usable rows")
    mean = round(sum(int(k) * v for k, v in hist.items()) / total, 4)
    return {
        "total_entries": total,
        "mean_score": mean,
        "histogram": {s: hist.get(s, 0) for s in SCORES},
        "entries_with_no_card_data": None,
        "has_counts": {f: (has_counts[f] if has_seen[f] else None) for f in HAS_FIELDS},
    }


def _from_summary(obj):
    if not isinstance(obj, dict):
        raise ValueError("JSON input must be an object or an array")
    if "histogram" not in obj or "total_entries" not in obj:
        raise ValueError("JSON summary needs total_entries and histogram")
    hist_in = obj["histogram"]
    if not isinstance(hist_in, dict):
        raise ValueError("histogram must be an object")
    hist = {s: int(hist_in.get(s, 0)) for s in SCORES}
    total = int(obj["total_entries"])
    mean = obj.get("mean_score")
    if mean is None:
        mean = round(sum(int(k) * v for k, v in hist.items()) / total, 4) if total else 0.0
    else:
        mean = round(float(mean), 4)
    no_cd = obj.get("entries_with_no_card_data")
    return {
        "total_entries": total,
        "mean_score": mean,
        "histogram": hist,
        "entries_with_no_card_data": (int(no_cd) if no_cd is not None else None),
        "has_counts": {f: None for f in HAS_FIELDS},
    }


def load_input(path):
    """Return (stats, fmt) where fmt is 'json-summary', 'json-rows' or 'csv'."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".csv":
        rows = list(csv.DictReader(text.splitlines()))
        rows = [r for r in rows if any((v or "").strip() for v in r.values())]
        if not rows or "score" not in rows[0]:
            raise ValueError("CSV needs a score column and at least one data row")
        return _from_rows(rows), "csv"
    obj = json.loads(text)
    if isinstance(obj, list):
        return _from_rows(obj), "json-rows"
    return _from_summary(obj), "json-summary"


def generate_card(stats, input_name, fmt, title=None, license_=None,
                  language=None, tags=(), source_note=None):
    """Return the deterministic dataset-card README text."""
    lines = ["---"]
    if license_ is not None:
        lines.append("license: %s" % license_)
    if language is not None:
        lines.append("language: [%s]" % language)
    tag_list = ["scored"] + [t for t in tags if t != "scored"]
    lines.append("tags: [%s]" % ", ".join(tag_list))
    lines.append("---")
    lines.append("")
    lines.append("# %s" % (title if title is not None else "Scored dataset summary"))
    lines.append("")
    lines.append("Deterministic dataset card generated from a local scored")
    lines.append("summary. No values were invented: every number below comes")
    lines.append("from the input file named in Provenance.")
    lines.append("")
    lines.append("## Score definitions")
    lines.append("")
    lines.append(DEFINITIONS)
    lines.append("")
    lines.append("## Counts")
    lines.append("")
    lines.append("- total_entries: %d" % stats["total_entries"])
    lines.append("- mean_score: %s" % stats["mean_score"])
    no_cd = stats["entries_with_no_card_data"]
    lines.append("- entries_with_no_card_data: %s" % (no_cd if no_cd is not None else "not provided in input"))
    for f in HAS_FIELDS:
        v = stats["has_counts"].get(f)
        lines.append("- %s_true: %s" % (f, v if v is not None else "not provided in input"))
    lines.append("")
    lines.append("## Score histogram")
    lines.append("")
    lines.append("| score | entries |")
    lines.append("| --- | --- |")
    for s in SCORES:
        lines.append("| %s | %d |" % (s, stats["histogram"][s]))
    lines.append("")
    lines.append("## Provenance")
    lines.append("")
    lines.append("- input_file: %s" % input_name)
    lines.append("- input_format: %s" % fmt)
    lines.append("- source_note: %s" % (source_note if source_note else "local hand-made fixture or local scored file"))
    lines.append("- live_upload: UNTESTED - nothing was uploaded; the live")
    lines.append("  Hugging Face upload step is UNTESTED and must be done by the owner.")
    lines.append("")
    return "\n".join(lines)


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    out = "README.md"
    title = license_ = language = source_note = None
    tags = []
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "--output"):
            if i + 1 >= len(argv):
                print("error: -o needs a path", file=sys.stderr); return 2
            out = argv[i + 1]; i += 2; continue
        if a in ("--title", "--license", "--language", "--source-note"):
            if i + 1 >= len(argv):
                print("error: %s needs a value" % a, file=sys.stderr); return 2
            if a == "--title": title = argv[i + 1]
            elif a == "--license": license_ = argv[i + 1]
            elif a == "--language": language = argv[i + 1]
            else: source_note = argv[i + 1]
            i += 2; continue
        if a == "--tag":
            if i + 1 >= len(argv):
                print("error: --tag needs a value", file=sys.stderr); return 2
            tags.append(argv[i + 1]); i += 2; continue
        if a.startswith("-") and len(a) > 1:
            print("error: unknown option %s" % a, file=sys.stderr); return 2
        rest.append(a); i += 1
    if len(rest) != 1:
        print("usage: python3 dataset_card_generator.py <summary.json|rows.json|rows.csv> "
              "[-o README.md] [--title T] [--license L] [--language L] [--tag T] [--source-note N]", file=sys.stderr)
        return 2
    try:
        stats, fmt = load_input(rest[0])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("error: %s" % exc, file=sys.stderr); return 2
    card = generate_card(stats, Path(rest[0]).name, fmt, title=title,
                         license_=license_, language=language, tags=tags,
                         source_note=source_note)
    try:
        Path(out).write_text(card, encoding="utf-8")
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr); return 2
    print("wrote %s from %s (%s): %d entries" % (out, Path(rest[0]).name, fmt, stats["total_entries"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
