"""hf_card_completeness.py - score Hugging Face dataset cards for completeness.

Usage:
    python3 hf_card_completeness.py <datasets.json>
    python3 hf_card_completeness.py <datasets.json> -o card_completeness.csv
    python3 hf_card_completeness.py --help

Input is a JSON list in the shape returned by huggingface.co/api/datasets,
where each entry may have `id`, `downloads`, `description`, and a
`cardData` object. This tool does NOT fetch anything: the JSON must be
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

Booleans are written as `true`/`false`. Rows keep input order. Entries
that are not objects, or have no non-empty string `id`, are skipped.
Missing/non-integer `downloads` counts as 0. Exit codes: 0 written,
2 usage error / unreadable input / invalid JSON / not a list / no
usable entries. Nothing is uploaded. No network, no third-party packages.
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
    """Return one CSV row dict for a dataset entry, or None if unusable."""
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


def load_entries(path):
    text = Path(path).read_text(encoding="utf-8")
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


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    out = "card_completeness.csv"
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
        if a.startswith("-") and len(a) > 1:
            print("error: unknown option %s" % a, file=sys.stderr)
            return 2
        rest.append(a)
        i += 1
    if len(rest) != 1:
        print("usage: python3 hf_card_completeness.py <datasets.json> [-o out.csv]",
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
    try:
        write_csv(rows, out)
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print("wrote %s: %d rows" % (out, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
