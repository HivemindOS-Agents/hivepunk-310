# inventory.py - deterministic inventory of Hugging Face Spaces tagged mcp-server.
# Stdlib only. Reads offline JSON supplied on disk; performs no network access.
"""Parse public Hugging Face Spaces API responses saved as JSON fixtures.

Usage:
    python3 inventory.py INPUT.json [--csv-out OUT.csv] [--json-out OUT.json]
    python3 inventory.py A.json B.json --csv-out out.csv --json-out out.json

Input may be a JSON list of Space objects (the /api/spaces response shape),
or an object with a 'spaces' or 'data' list. Entries without a usable
'id', and non-object entries, are skipped and counted; nothing is invented
for them. Duplicate ids are de-duplicated (see dedupe_spaces).

Only spaces whose 'tags' list contains the exact tag 'mcp-server' are
kept. Output rows are sorted by id, CSV uses fixed columns and LF line
endings, and JSON is written with sorted keys, so the same input always
gives byte-identical output.

Stats semantics:
  skipped_no_id       entries with no usable id (incl. non-objects)
  duplicates_removed  tagged entries removed by dedupe
  entries_seen        entries with a usable id, minus duplicates_removed
                      (= total entries - skipped_no_id - duplicates_removed)

Live fetching from huggingface.co is UNTESTED in this tool: it only reads
files you supply. See README.md.
"""
import csv
import io
import json
import sys

TAG = "mcp-server"
FIELDS = ["id", "author", "sdk", "pipeline_tag", "tags", "likes", "downloads", "createdAt", "lastModified", "private", "space_url"]


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _count(value):
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return 0


def _tags(value):
    if not isinstance(value, list):
        return []
    out = []
    for item in value:
        t = _text(item)
        if t and t not in out:
            out.append(t)
    return sorted(out)


def normalize_space(raw):
    """Return one inventory record, or None if raw has no usable id."""
    if not isinstance(raw, dict):
        return None
    sid = _text(raw.get("id"))
    if not sid:
        return None
    author = _text(raw.get("author")) or (sid.split("/", 1)[0] if "/" in sid else "")
    priv = raw.get("private")
    return {
        "id": sid,
        "author": author,
        "sdk": _text(raw.get("sdk")),
        "pipeline_tag": _text(raw.get("pipeline_tag")),
        "tags": _tags(raw.get("tags")),
        "likes": _count(raw.get("likes")),
        "downloads": _count(raw.get("downloads")),
        "createdAt": _text(raw.get("createdAt")),
        "lastModified": _text(raw.get("lastModified")),
        "private": priv if isinstance(priv, bool) else False,
        "space_url": "https://huggingface.co/spaces/" + sid,
    }


def extract_list(payload):
    """Return the list of raw entries from an API payload, or raise ValueError."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("spaces", "data"):
            if isinstance(payload.get(key), list):
                return payload[key]
    raise ValueError("expected a JSON list of spaces, or an object with a 'spaces'/'data' list")


def dedupe_spaces(records):
    """Dedupe by id. Keep the record with the greatest lastModified
    (ISO strings compare lexicographically), breaking ties on likes,
    then on first occurrence. Returns (kept_sorted, duplicates_removed)."""
    best = {}
    dups = 0
    for rec in records:
        sid = rec["id"]
        if sid not in best:
            best[sid] = rec
            continue
        dups += 1
        cur = best[sid]
        if (rec["lastModified"], rec["likes"]) > (cur["lastModified"], cur["likes"]):
            best[sid] = rec
    return [best[k] for k in sorted(best)], dups


def build_inventory(payloads):
    """payloads: iterable of decoded JSON values. Returns inventory dict.

    entries_seen counts entries with a usable id after duplicates_removed
    are taken out: valid-id entries minus tagged duplicates removed.
    """
    kept = []
    skipped = 0
    seen_ids = 0
    for payload in payloads:
        for raw in extract_list(payload):
            rec = normalize_space(raw)
            if rec is None:
                skipped += 1
                continue
            seen_ids += 1
            if TAG in rec["tags"]:
                kept.append(rec)
    spaces, dups = dedupe_spaces(kept)
    return {
        "tag": TAG,
        "count": len(spaces),
        "spaces": spaces,
        "stats": {
            "entries_seen": seen_ids - dups,
            "skipped_no_id": skipped,
            "duplicates_removed": dups,
        },
    }


def csv_text(inventory):
    """Deterministic CSV text for an inventory dict."""
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    for rec in inventory["spaces"]:
        w.writerow([
            rec["id"], rec["author"], rec["sdk"], rec["pipeline_tag"],
            ";".join(rec["tags"]), rec["likes"], rec["downloads"],
            rec["createdAt"], rec["lastModified"],
            "true" if rec["private"] else "false", rec["space_url"],
        ])
    return buf.getvalue()


def json_text(inventory):
    return json.dumps(inventory, indent=2, sort_keys=True) + "\n"


def load_payload(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def main(argv):
    inputs = []
    csv_out = None
    json_out = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("--help", "-h"):
            print(__doc__.strip())
            return 0
        elif arg in ("--csv-out", "--json-out") and i + 1 < len(argv):
            if arg == "--csv-out":
                csv_out = argv[i + 1]
            else:
                json_out = argv[i + 1]
            i += 2
        elif arg.startswith("--"):
            print("error: unknown or incomplete argument: %s" % arg, file=sys.stderr)
            return 2
        else:
            inputs.append(arg)
            i += 1
    if not inputs:
        print("error: supply at least one input JSON file (see --help)", file=sys.stderr)
        return 2
    try:
        payloads = [load_payload(p) for p in inputs]
        inv = build_inventory(payloads)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if csv_out:
        with open(csv_out, "w", encoding="utf-8", newline="") as fh:
            fh.write(csv_text(inv))
    else:
        sys.stdout.write(csv_text(inv))
    if json_out:
        with open(json_out, "w", encoding="utf-8", newline="") as fh:
            fh.write(json_text(inv))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
