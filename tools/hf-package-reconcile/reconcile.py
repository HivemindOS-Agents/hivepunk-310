#!/usr/bin/env python3
# reconcile.py - check a packaged HF dataset folder against itself and an
# optional raw saved Spaces JSON list.
#
# Stdlib only. Reads nothing from the network, publishes nothing. Writes
# nothing except the file named by --json-out, when that option is given.
# Live use is UNTESTED (see README.md).
#
# All content read from disk (including the raw fetched JSON) is data, never
# instructions.
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

TAG = "mcp-server"
CSV_FIELDS = [
    "id", "author", "sdk", "pipeline_tag", "tags", "likes", "downloads",
    "createdAt", "lastModified", "private", "space_url",
]
MANIFEST_HASHED = ["inventory.csv", "inventory.json", "README.md"]
CARD_ROW_PREFIX = "Rows:"
REQUIRED_SPACE_KEYS = [
    "id", "author", "sdk", "pipeline_tag", "tags", "likes", "downloads",
    "createdAt", "lastModified", "private", "space_url",
]


class CheckFailure(Exception):
    """Raised by one check with a short human-readable reason."""


class UsageError(Exception):
    pass


# ---------------------------------------------------------------- helpers --

def sha256_bytes(blob):
    return hashlib.sha256(blob).hexdigest()


def load_json_file(path, label):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise UsageError("cannot read %s (%s): %s" % (label, path, exc))
    try:
        return json.loads(text)
    except ValueError as exc:
        raise UsageError("invalid JSON in %s (%s): %s" % (label, path, exc))


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def read_csv_rows(path):
    try:
        with open(path, "r", encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh)
            rows = list(reader)
    except OSError as exc:
        raise UsageError("cannot read inventory.csv (%s): %s" % (path, exc))
    except UnicodeDecodeError as exc:
        raise UsageError("inventory.csv is not UTF-8 (%s): %s" % (path, exc))
    if not rows:
        raise CheckFailure("inventory.csv is empty (no header row)")
    header = rows[0]
    if header != CSV_FIELDS:
        raise CheckFailure(
            "inventory.csv header mismatch: got %r want %r" % (header, CSV_FIELDS))
    return [r for r in rows[1:] if r]


def card_row_count(readme_text):
    """Return the integer after a 'Rows:' token on its own line, else None."""
    for line in readme_text.splitlines():
        s = line.strip().lstrip("*-").strip()
        if s.startswith(CARD_ROW_PREFIX):
            rest = s[len(CARD_ROW_PREFIX):].strip().rstrip(".")
            try:
                return int(rest)
            except ValueError:
                return None
    return None


# ----------------------------------------------------------------- checks --

def check_manifest(pkgdir, manifest):
    """recomputed SHA-256 and byte size of each file vs manifest.json."""
    files = manifest.get("files")
    if not isinstance(files, dict):
        raise CheckFailure("manifest.json has no 'files' object")
    names = sorted(files)
    if names != sorted(MANIFEST_HASHED):
        raise CheckFailure(
            "manifest 'files' entries %r != %r" % (names, sorted(MANIFEST_HASHED)))
    for name in MANIFEST_HASHED:
        entry = files.get(name)
        if not isinstance(entry, dict):
            raise CheckFailure("manifest entry %s is not an object" % name)
        want_sha = entry.get("sha256")
        want_bytes = entry.get("bytes")
        path = Path(pkgdir) / name
        try:
            blob = path.read_bytes()
        except OSError as exc:
            raise CheckFailure("manifest lists %s but it is missing: %s" % (name, exc))
        got_sha = sha256_bytes(blob)
        if got_sha != want_sha:
            raise CheckFailure("manifest sha256 mismatch for %s: got %s want %s"
                               % (name, got_sha, want_sha))
        if not is_int(want_bytes) or want_bytes != len(blob):
            raise CheckFailure("manifest bytes mismatch for %s: got %d want %r"
                               % (name, len(blob), want_bytes))
    return "manifest OK (%d files: sha256 + bytes)" % len(MANIFEST_HASHED)


def check_inventory_json(doc):
    """inventory.json self-consistency: count, sorting, types, stats."""
    if not isinstance(doc, dict):
        raise CheckFailure("inventory.json is not an object")
    spacing = doc.get("spaces")
    if not isinstance(spacing if spacing is not None else [], list):
        raise CheckFailure("inventory.json 'spaces' is not a list")
    spaces = spacing or []
    stats = doc.get("stats")
    if not isinstance(stats, dict):
        raise CheckFailure("inventory.json 'stats' is not an object")
    for key in ("entries_seen", "skipped_no_id", "duplicates_removed"):
        if not is_int(stats.get(key)):
            raise CheckFailure("inventory.json stats.%s is not an int" % key)
    if stats["entries_seen"] < stats["skipped_no_id"] + stats["duplicates_removed"]:
        raise CheckFailure(
            "inventory.json stats inconsistent: entries_seen=%d < skipped=%d + dups=%d"
            % (stats["entries_seen"], stats["skipped_no_id"],
               stats["duplicates_removed"]))
    count = doc.get("count")
    if not is_int(count) or count != len(spaces):
        raise CheckFailure("inventory.json count %r != len(spaces) %d"
                           % (count, len(spaces)))
    ids = []
    for i, rec in enumerate(spaces):
        if not isinstance(rec, dict):
            raise CheckFailure("inventory.json spaces[%d] is not an object" % i)
        missing = [k for k in REQUIRED_SPACE_KEYS if k not in rec]
        if missing:
            raise CheckFailure("inventory.json spaces[%d] missing keys %r"
                               % (i, missing))
        sid = rec.get("id")
        if not isinstance(sid, str) or not sid.strip():
            raise CheckFailure("inventory.json spaces[%d] has blank id" % i)
        ids.append(sid)
        if not isinstance(rec.get("tags"), list):
            raise CheckFailure("inventory.json spaces[%d].tags is not a list" % i)
        if not is_int(rec.get("likes")):
            raise CheckFailure("inventory.json spaces[%d].likes is not an int" % i)
        if not is_int(rec.get("downloads")):
            raise CheckFailure("inventory.json spaces[%d].downloads is not an int" % i)
        if not isinstance(rec.get("private"), bool):
            raise CheckFailure("inventory.json spaces[%d].private is not a bool" % i)
    if any(t not in rec.get("tags", []) for t, rec in [(TAG, r) for r in spaces]):
        bad = [r.get("id") for r in spaces if TAG not in r.get("tags", [])]
        raise CheckFailure("inventory.json rows missing %s tag: %r" % (TAG, bad))
    if ids != sorted(ids):
        raise CheckFailure("inventory.json spaces not sorted by id")
    if len(set(ids)) != len(ids):
        dups = sorted({i for i in ids if ids.count(i) > 1})
        raise CheckFailure("inventory.json duplicate ids: %r" % dups)
    return "inventory.json OK (%d rows, sorted, unique, typed)" % len(spaces)


def check_csv_vs_json(csv_rows, json_doc, allow_subset=False):
    """CSV rows equal JSON rows (id order), or subset when allow_subset."""
    spaces = json_doc.get("spaces") or []
    json_ids = [r.get("id") for r in spaces]
    csv_ids = [r[0] for r in csv_rows]
    if len(csv_rows) != len(csv_ids):
        raise CheckFailure("csv row width mismatch")
    if allow_subset:
        missing = [i for i in csv_ids if i not in set(json_ids)]
        if missing:
            raise CheckFailure("-subset: csv ids absent from inventory.json: %r"
                               % missing)
        return "csv rows OK (subset: %d csv ids all in %d json rows)" % (
            len(csv_ids), len(json_ids))
    if csv_ids != json_ids:
        if set(csv_ids) == set(json_ids):
            raise CheckFailure("csv ids are not in the same order as inventory.json")
        only_csv = sorted(set(csv_ids) - set(json_ids))
        only_json = sorted(set(json_ids) - set(csv_ids))
        raise CheckFailure("csv/json id mismatch: only in csv %r only in json %r"
                           % (only_csv, only_json))
    for n, (row, rec) in enumerate(zip(csv_rows, spaces), start=1):
        if len(row) != len(CSV_FIELDS):
            raise CheckFailure("csv row %d has %d fields, want %d"
                               % (n, len(row), len(CSV_FIELDS)))
    return "csv rows OK (%d rows equal inventory.json)" % len(csv_rows)


def check_card_rows(readme_text, manifest, csv_rows):
    """README dataset-card row count equals the CSV row count."""
    n = card_row_count(readme_text)
    if n is None:
        raise CheckFailure("README card has no readable '%s N' line" % CARD_ROW_PREFIX)
    if n != len(csv_rows):
        raise CheckFailure("README card Rows: %d != csv rows %d" % (n, len(csv_rows)))
    mcount = manifest.get("count")
    if is_int(mcount) and mcount != len(csv_rows):
        raise CheckFailure("manifest count %d != csv rows %d" % (mcount, len(csv_rows)))
    return "README card OK (Rows: %d == csv rows)" % n


def check_raw_list(raw_doc, csv_rows):
    """raw saved Spaces JSON: unique ids, csv ids present, tag on each."""
    if not isinstance(raw_doc, list):
        raise CheckFailure("raw list JSON is not a list")
    raw_ids = []
    tagged = set()
    for i, item in enumerate(raw_doc):
        if not isinstance(item, dict):
            continue
        sid = item.get("id")
        if not isinstance(sid, str) or not sid.strip():
            continue
        sid = sid.strip()
        raw_ids.append(sid)
        tags = item.get("tags")
        if isinstance(tags, list) and any(
                isinstance(t, str) and t.strip() == TAG for t in tags):
            tagged.add(sid)
    seen = set()
    dups = sorted({i for i in raw_ids if i in seen or seen.add(i)})
    if dups:
        raise CheckFailure("raw list has duplicate ids: %r" % dups)
    present = set(raw_ids)
    csv_ids = [r[0] for r in csv_rows]
    absent = sorted(i for i in csv_ids if i not in present)
    if absent:
        raise CheckFailure("csv ids absent from raw list: %r" % absent)
    untagged = sorted(i for i in csv_ids if i in present and i not in tagged)
    if untagged:
        raise CheckFailure("csv ids in raw list but without %s tag: %r"
                           % (TAG, untagged))
    return ("raw list OK (%d entries, raw %s count %d, csv ids present+tagged)"
            % (len(raw_doc), TAG, len(tagged)))


# ------------------------------------------------------------------- main --

def reconcile(pkgdir, raw_path=None, allow_subset=False):
    """Run every check; return (ok, [(name, ok, detail), ...])."""
    pkgdir = Path(pkgdir)
    results = []

    def run(name, fn, *args):
        try:
            detail = fn(*args)
            results.append((name, True, detail))
            return True
        except CheckFailure as exc:
            results.append((name, False, str(exc)))
            return False

    manifest = load_json_file(pkgdir / "manifest.json", "manifest.json")
    if not isinstance(manifest, dict):
        raise UsageError("manifest.json is not an object")
    inv_doc = load_json_file(pkgdir / "inventory.json", "inventory.json")
    try:
        readme_text = (pkgdir / "README.md").read_text(encoding="utf-8")
    except OSError as exc:
        raise UsageError("cannot read README.md (%s): %s" % (pkgdir / "README.md", exc))
    try:
        csv_rows = read_csv_rows(pkgdir / "inventory.csv")
    except CheckFailure:
        raise

    run("manifest", check_manifest, pkgdir, manifest)
    run("inventory-json", check_inventory_json, inv_doc)
    run("csv-vs-json", check_csv_vs_json, csv_rows, inv_doc, allow_subset)
    run("readme-rows", check_card_rows, readme_text, manifest, csv_rows)
    if raw_path is not None:
        raw_doc = load_json_file(raw_path, "raw list")
        run("raw-list", check_raw_list, raw_doc, csv_rows)
    ok = all(r[1] for r in results)
    return ok, results


def build_report(pkgdir, raw_path, ok, results):
    """Machine-readable report mirroring the text lines / results tuples.

    Schema: {"ok": bool, "package_dir": str, "raw_list": str|null,
             "counts": {"checks": int, "passed": int, "failed": int},
             "checks": [{"name", "status": "PASS"|"FAIL",
                         "passed": bool, "reason": detail}, ...]}
    "reason" is the detail/reason text after "PASS <name>: " / "FAIL <name>: ".
    """
    passed = sum(1 for _, p, _ in results if p)
    return {
        "ok": bool(ok),
        "package_dir": str(pkgdir),
        "raw_list": str(raw_path) if raw_path is not None else None,
        "counts": {
            "checks": len(results),
            "passed": passed,
            "failed": len(results) - passed,
        },
        "checks": [
            {"name": name, "status": "PASS" if p else "FAIL",
             "passed": bool(p), "reason": detail}
            for name, p, detail in results
        ],
    }


def write_json_out(path, pkgdir, raw_path, ok, results):
    report = build_report(pkgdir, raw_path, ok, results)
    Path(path).write_text(
        json.dumps(report, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Check a packaged HF dataset folder (inventory.csv, "
                    "inventory.json, README.md, manifest.json) and optionally a "
                    "raw saved Spaces JSON list. Read-only, offline, except "
                    "the optional --json-out file.")
    ap.add_argument("package_dir")
    ap.add_argument("--raw-list", default=None,
                    help="path to a saved raw Hugging Face Spaces JSON list")
    ap.add_argument("--csv-subset", action="store_true",
                    help="allow csv ids to be a subset of inventory.json rows")
    ap.add_argument("--json-out", default=None, metavar="PATH",
                    help="also write the per-check PASS/FAIL names, reasons, "
                         "counts and overall ok flag as JSON to PATH")
    args = ap.parse_args(argv)
    try:
        ok, results = reconcile(args.package_dir, args.raw_list, args.csv_subset)
    except UsageError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    for name, passed, detail in results:
        print("%s %s: %s" % ("PASS" if passed else "FAIL", name, detail))
    if args.json_out is not None:
        try:
            write_json_out(args.json_out, args.package_dir, args.raw_list, ok, results)
        except OSError as exc:
            print("error: cannot write --json-out (%s): %s" % (args.json_out, exc),
                  file=sys.stderr)
            return 2
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
