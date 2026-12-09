# inventory.py - deterministic inventory of Hugging Face Spaces tagged mcp-server.
# Stdlib only. Reads offline JSON supplied on disk; performs no network access.
"""Parse public Hugging Face Spaces API responses saved as JSON fixtures.

Usage:
    python3 inventory.py INPUT.json [--csv-out OUT.csv] [--json-out OUT.json]
    python3 inventory.py A.json B.json --csv-out out.csv --json-out out.json
    python3 inventory.py INPUT.json --package-out OUTDIR [--title TITLE]

Input may be a JSON list of Space objects (the /api/spaces response shape),
or an object with a 'spaces' or 'data' list. Entries without a usable
'id', and non-object entries, are skipped and counted; nothing is invented
for them. Duplicate ids are de-duplicated (see dedupe_spaces).

Only spaces whose 'tags' list contains the exact tag 'mcp-server' are
kept. Output rows are sorted by id, CSV uses fixed columns and LF line
endings, and JSON is written with sorted keys, so the same input always
gives byte-identical output.

Dataset packaging (--package-out DIR): also deterministic. Writes
inventory.csv, inventory.json, a Hugging Face dataset-card README.md,
and manifest.json holding SHA-256 hashes and byte counts of the first
three files. No timestamps, absolute paths, or network access are used,
so identical input (and title) gives byte-identical files. This tool
writes local files only; publishing is a separate step.

Custom title: a non-blank string title is placed verbatim (surrounding
and internal whitespace collapsed to single spaces so it stays one
line) as the card heading line '# <title>', immediately after the
YAML frontmatter. DEFAULT_TITLE is used only when title is None,
blank/whitespace-only, or not a string.

Stats semantics:
  skipped_no_id       entries with no usable id (incl. non-objects)
  duplicates_removed  tagged entries removed by dedupe
  entries_seen        entries with a usable id, minus duplicates_removed
                      (= total entries - skipped_no_id - duplicates_removed)

Live fetching from huggingface.co is UNTESTED in this tool: it only reads
files you supply. See README.md.
"""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

TAG = "mcp-server"
FIELDS = ["id", "author", "sdk", "pipeline_tag", "tags", "likes", "downloads", "createdAt", "lastModified", "private", "space_url"]
DEFAULT_TITLE = "Hugging Face Spaces tagged mcp-server - inventory"
PACKAGE_FILES = ("inventory.csv", "inventory.json", "README.md")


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


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _card_title(title):
    """One-line heading text for the dataset card.

    A string title with any non-whitespace content is used verbatim
    apart from collapsing surrounding/internal whitespace (including
    newlines) to single spaces, so e.g. 'My Title X' -> 'My Title X'
    and the heading line is exactly '# My Title X'. DEFAULT_TITLE is
    returned only when title is None, blank/whitespace-only, or not
    a string (numbers, bool, bytes, lists, dicts, objects, ...).
    """
    if not isinstance(title, str):
        return DEFAULT_TITLE
    clean = " ".join(title.split())
    return clean or DEFAULT_TITLE


def _heading_of(card):
    for line in card.splitlines():
        if line.startswith("# "):
            return line
    return ""


def dataset_card_text(inv, title=None):
    """Deterministic Hugging Face dataset-card README.md text.

    The heading is the first line after the YAML frontmatter (no blank
    line intervenes), i.e. splitlines()[10]: '---' is line 9. For a
    custom string title such as 'My Title X' that line is verbatim
    '# My Title X'; DEFAULT_TITLE is used only for blank/None/non-
    string titles (see _card_title).
    """
    clean = _card_title(title)
    stats = inv["stats"]
    lines = [
        "---",
        "tags:",
        "  - mcp-server",
        "  - huggingface-spaces",
        "configs:",
        "  - config_name: default",
        "    data_files:",
        "      - split: train",
        "        path: inventory.csv",
        "---",
        "# " + clean,
        "",
        "Deterministic inventory of public Hugging Face Spaces whose",
        "`tags` list contains the exact tag `mcp-server` (`MCP-SERVER`",
        "does not match). Rows are sorted by `id`; duplicate ids keep the",
        "record with the greatest `lastModified` (ties: `likes`, then",
        "first occurrence). Entries with no usable `id` are skipped,",
        "never invented.",
        "",
        "## Contents",
        "",
        "- `inventory.csv` - one row per kept Space.",
        "- `inventory.json` - the same inventory as JSON, with stats.",
        "- `manifest.json` - SHA-256 hashes and byte counts of",
        "  `inventory.csv`, `inventory.json`, and this card.",
        "- `README.md` - this dataset card.",
        "",
        "## Counts",
        "",
        "- records: %d" % inv["count"],
        "- entries_seen: %d" % stats["entries_seen"],
        "- skipped_no_id: %d" % stats["skipped_no_id"],
        "- duplicates_removed: %d" % stats["duplicates_removed"],
        "",
        "`entries_seen` is entries with a usable `id` minus",
        "`duplicates_removed`. CSV columns, in order:",
        "",
        "    " + ",".join(FIELDS),
        "",
        "Tags are joined with `;` in CSV. Missing/null fields default",
        "as documented in the generating tool (author derived from `id`,",
        "numeric counts 0, strings blank, `private` false).",
        "",
        "## Reproduce",
        "",
        "~~~",
        "python3 inventory.py INPUT.json --package-out OUTDIR",
        "~~~|".replace("|", ""),
        "",
        "Identical input (and title) gives byte-identical files:",
        "the card and manifest contain no timestamps or paths.",
        "",
        "## Provenance and limitations",
        "",
        "Built offline from saved Hugging Face Spaces API JSON",
        "(the `/api/spaces` response shape). UNTESTED live fetch:",
        "no live response from `https://huggingface.co/api/spaces`",
        "was fetched to build this package, so live shape drift,",
        "pagination, and rate limits are UNTESTED. Counts above are",
        "for the exact input used, not a claim about all live Spaces.",
        "",
    ]
    return "\n".join(lines)


def package_texts(inv, title=None):
    """Return {filename: text} for the four packaged files, deterministically.

    manifest.json hashes inventory.csv, inventory.json and README.md
    (the dataset card); it does not hash itself. `title` is passed
    through to dataset_card_text unchanged (custom verbatim heading,
    or DEFAULT_TITLE only when blank/None/non-string).
    """
    files = {
        "inventory.csv": csv_text(inv),
        "inventory.json": json_text(inv),
        "README.md": dataset_card_text(inv, title),
    }
    manifest = {
        "tag": inv["tag"],
        "count": inv["count"],
        "stats": dict(inv["stats"]),
        "files": {
            name: {
                "sha256": sha256_text(text),
                "bytes": len(text.encode("utf-8")),
            }
            for name, text in sorted(files.items())
        },
    }
    files["manifest.json"] = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    return files


def write_package(inv, out_dir, title=None):
    """Write package_texts(inv, title) into out_dir. Returns the manifest dict."""
    files = package_texts(inv, title)
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    for name in sorted(files):
        (dest / name).write_text(files[name], encoding="utf-8")
    return json.loads(files["manifest.json"])


def load_payload(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


_VALUE_FLAGS = ("--csv-out", "--json-out", "--package-out", "--title")


def main(argv):
    inputs = []
    csv_out = None
    json_out = None
    package_out = None
    title = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        # Support --flag=value as well as --flag value.
        inline = None
        flag = arg
        if arg.startswith("--") and "=" in arg:
            flag, inline = arg.split("=", 1)
        if flag in ("--help", "-h") and inline is None:
            print(__doc__.strip())
            return 0
        elif flag in _VALUE_FLAGS:
            if inline is not None:
                value = inline
                i += 1
            elif i + 1 < len(argv):
                value = argv[i + 1]
                i += 2
            else:
                print("error: unknown or incomplete argument: %s" % arg, file=sys.stderr)
                return 2
            if flag == "--csv-out":
                csv_out = value
            elif flag == "--json-out":
                json_out = value
            elif flag == "--package-out":
                package_out = value
            else:
                title = value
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
    if package_out:
        try:
            write_package(inv, package_out, title)
        except OSError as exc:
            print("error: %s" % exc, file=sys.stderr)
            return 2
        return 0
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
