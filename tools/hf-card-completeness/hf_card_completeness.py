"""hf_card_completeness.py - score Hugging Face dataset cards for completeness.

Usage:
    python3 hf_card_completeness.py <datasets.json>
    python3 hf_card_completeness.py <datasets.json> -o card_completeness.csv
    python3 hf_card_completeness.py <datasets.json> --summary
    python3 hf_card_completeness.py <datasets.json> --min-score 3
    python3 hf_card_completeness.py <datasets.json> --json-output rows.json
    python3 hf_card_completeness.py <datasets.jsonl> --json-output rows.json
    python3 hf_card_completeness.py --help

Input is a local JSON list in the shape returned by
 huggingface.co/api/datasets, where each entry may have `id`,
`downloads`, `description`, and a `cardData` object. A file whose name
ends in `.jsonl` is instead read as JSON Lines: one JSON object per
non-blank line. This tool does NOT fetch anything: the input must be
supplied as a local file (the live fetch is UNTESTED).

Output CSV columns:
    id, downloads, has_license, has_task_categories, has_language,
    has_description, score

Definitions (all based on cardData unless noted):
  - has_license: cardData.license is a non-empty string or a non-empty
    list containing a non-empty string.
  - has_task_categories: cardData.task_categories is a non-empty string
    or a non-empty list containing a non-empty string.
  - has_language: cardData.language is a non-empty string or a non-empty
    list containing a non-empty string.
  - has_description: the top-level `description` field, or
    cardData.description if present, is a non-empty string after
    stripping whitespace.
  - score: 0-5, the sum of the four has_* flags plus 1 when
    downloads > 0.

Flags:
  --summary    Also print a JSON summary to stdout (and only the JSON;
               the `wrote ...` line is suppressed). The summary is
               computed over ALL usable input entries, before any
               --min-score filtering. Shape:
               {"total_entries": int, "mean_score": float,
                "histogram": {"0": int, "1": int, "2": int, "3": int,
                              "4": int, "5": int},
                "entries_with_no_card_data": int}
               `entries_with_no_card_data` counts usable entries whose
               `cardData` is missing or is not an object (e.g. null).
               `mean_score` is round(mean, 4).
  --min-score N  Only write rows with score >= N, where N is an
               integer 0-5. If no row qualifies, the CSV still contains
               the header line only and the exit code is 0.
  --json-output PATH  Also write the same filtered scored rows as a
               JSON array to PATH, with the same fields in the same
               order as the CSV columns. Values keep their native JSON
               types: id is a string, downloads and score are integers,
               and the has_* flags are true/false. The CSV is still
               written as usual; this flag adds the JSON file.

Booleans are written as `true`/`false` in the CSV and as JSON booleans
in the JSON output. Rows keep input order. Entries that are not objects,
or have no non-empty string `id`, are skipped and are not counted in
the summary. Missing/non-integer `downloads` counts as 0. Exit codes:
0 written, 2 usage error / unreadable input / invalid JSON / invalid
JSONL line / not a list / no usable entries / bad --min-score /
bad --json-output. Nothing is uploaded. No network, no third-party
packages.
"""
import csv
import json
import sys
from pathlib import Path

FIELDS = ["id", "downloads", "has_license", "has_task_categories",
          "has_language", "has_description", "score"]


def _nonempty(value):
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple)):
        return any(isinstance(v, str) and v.strip() for v in value)
    return False


def _downloads(entry):
    value = entry.get("downloads", 0)
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def compute_row(entry):
    """Return one scored row dict for a dataset entry, or None if unusable."""
    if not isinstance(entry, dict):
        return None
    ds_id = entry.get("id")
    if not isinstance(ds_id, str) or not ds_id.strip():
        return None
    card = entry.get("cardData")
    if not isinstance(card, dict):
        card = {}
    downloads = _downloads(entry)
    has_license = _nonempty(card.get("license"))
    has_task = _nonempty(card.get("task_categories"))
    has_lang = _nonempty(card.get("language"))
    desc = entry.get("description")
    if not (isinstance(desc, str) and desc.strip()):
        desc = card.get("description")
    has_desc = isinstance(desc, str) and bool(desc.strip())
    score = sum([has_license, has_task, has_lang, has_desc, downloads > 0])
    return {
        "id": ds_id,
        "downloads": downloads,
        "has_license": has_license,
        "has_task_categories": has_task,
        "has_language": has_lang,
        "has_description": has_desc,
        "score": score,
    }


def rows_for(entries):
    rows = []
    for entry in entries:
        row = compute_row(entry)
        if row is not None:
            rows.append(row)
    return rows


def summarize(entries, rows):
    """Return the --summary dict over all usable entries."""
    histogram = {str(i): 0 for i in range(6)}
    for row in rows:
        histogram[str(row["score"])] += 1
    total = len(rows)
    mean = round(sum(r["score"] for r in rows) / total, 4) if total else 0.0
    no_card = 0
    for entry in entries:
        if compute_row(entry) is None:
            continue
        if not isinstance(entry.get("cardData"), dict):
            no_card += 1
    return {
        "total_entries": total,
        "mean_score": mean,
        "histogram": histogram,
        "entries_with_no_card_data": no_card,
    }


def load_entries(path):
    text = Path(path).read_text(encoding="utf-8")
    if str(path).endswith(".jsonl"):
        entries = []
        for lineno, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                entries.append(json.loads(line))
            except ValueError as exc:
                raise ValueError("invalid JSON on line %d: %s" % (lineno, exc))
        return entries
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("top-level JSON must be a list of dataset entries")
    return data


def write_csv(rows, out_path):
    with open(out_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("true" if v is True else "false" if v is False else v)
                             for k, v in row.items()})


def write_json(rows, out_path):
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    out = "card_completeness.csv"
    json_out = None
    as_summary = False
    min_score = 0
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "--output"):
            if i + 1 >= len(argv):
                print("error: -o needs a path", file=sys.stderr)
                return 2
            out = argv[i + 1]
            i += 2
            continue
        if a == "--json-output":
            if i + 1 >= len(argv):
                print("error: --json-output needs a path", file=sys.stderr)
                return 2
            json_out = argv[i + 1]
            i += 2
            continue
        if a == "--summary":
            as_summary = True
            i += 1
            continue
        if a == "--min-score":
            if i + 1 >= len(argv):
                print("error: --min-score needs a number 0-5", file=sys.stderr)
                return 2
            try:
                min_score = int(argv[i + 1])
            except ValueError:
                print("error: --min-score must be an integer 0-5", file=sys.stderr)
                return 2
            if not 0 <= min_score <= 5:
                print("error: --min-score must be between 0 and 5", file=sys.stderr)
                return 2
            i += 2
            continue
        if a.startswith("-") and len(a) > 1:
            print("error: unknown option %s" % a, file=sys.stderr)
            return 2
        rest.append(a)
        i += 1
    if len(rest) != 1:
        print("usage: python3 hf_card_completeness.py <datasets.json|datasets.jsonl> "
              "[-o out.csv] [--summary] [--min-score N] [--json-output rows.json]",
              file=sys.stderr)
        return 2
    try:
        entries = load_entries(rest[0])
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    rows = rows_for(entries)
    if not rows:
        print("error: no usable entries (need objects with a non-empty id)",
              file=sys.stderr)
        return 2
    summary = summarize(entries, rows)
    filtered = [r for r in rows if r["score"] >= min_score]
    try:
        write_csv(filtered, out)
        if json_out is not None:
            write_json(filtered, json_out)
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if as_summary:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print("wrote %s: %d rows" % (out, len(filtered)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
