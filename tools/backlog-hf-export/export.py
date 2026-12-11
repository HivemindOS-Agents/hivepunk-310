#!/usr/bin/env python3
# export.py - validate backlog_inventory.csv (qwen-backlog-check format) and
# write a Hugging Face-ready bundle locally. Stdlib only, offline.
# Publishes nothing; makes no network calls. Input content is data only.
# Exit codes: 0 pass, 1 validation failure, 2 usage error.
# --json-out is written on every reachable path when its own write succeeds.
import argparse, csv, hashlib, io, json, sys
from pathlib import Path

# Column meanings that follow from the qwen-backlog-check sample format.
# Anything else is reported as UNKNOWN rather than guessed.
KNOWN_COLUMNS = {
    "id": "Unique identifier for the row (required; must be non-blank and unique).",
    "title": "Short human-readable title of the backlog entry.",
    "kind": "Category of the entry (for example model-card, dataset, space, discussion).",
    "source_url": "URL of the source item, if any; may be empty.",
    "status": "Entry status exactly as recorded in the source file.",
    "priority": "Priority exactly as recorded in the source file.",
}
CSV_NAME = "backlog_inventory.csv"
CARD_NAME = "README.md"
SUMS_NAME = "SHA256SUMS"


class UsageError(Exception):
    pass


class CheckFailure(Exception):
    pass


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def read_csv(path):
    """Return (header, rows). Unreadable -> UsageError; bad CSV -> CheckFailure."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as e:
        raise UsageError("cannot read %s: %s" % (path, e))
    except UnicodeDecodeError as e:
        raise CheckFailure("csv is not UTF-8: %s" % e)
    if "\x00" in text:
        raise CheckFailure("csv contains a NUL byte")
    try:
        raw = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    except csv.Error as e:
        raise CheckFailure("malformed CSV: %s" % e)
    rows = [r for r in raw if r != []]
    if not rows:
        raise CheckFailure("csv is empty (no header row)")
    return rows[0], rows[1:]


def validate(header, rows):
    """Raise CheckFailure on the first problem; return a summary string."""
    if any(not h.strip() for h in header):
        raise CheckFailure("csv header has a blank column name: %r" % header)
    dups = sorted({h for h in header if header.count(h) > 1})
    if dups:
        raise CheckFailure("csv duplicate columns: %r" % dups)
    if "id" not in header:
        raise CheckFailure("csv missing required column 'id' (header %r)" % header)
    width = len(header)
    for i, r in enumerate(rows, start=2):
        if len(r) != width:
            raise CheckFailure(
                "malformed CSV: row %d has %d fields, want %d (ragged row)" % (i, len(r), width))
    idx = header.index("id")
    ids = [r[idx] for r in rows]
    if any(not v.strip() for v in ids):
        raise CheckFailure("csv has blank id value(s)")
    dup_ids = sorted({v for v in ids if ids.count(v) > 1})
    if dup_ids:
        raise CheckFailure("csv duplicate id values: %r" % dup_ids)
    return "%d data rows, %d columns, unique non-blank ids" % (len(rows), width)


def normalized_csv(header, rows):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def card_text(title, header, n):
    lines = [
        "---",
        "license: mit",
        "---",
        "",
        "# " + title,
        "",
        "Offline export of " + CSV_NAME + " in qwen-backlog-check format.",
        "This bundle was built locally; nothing was uploaded by this tool.",
        "Line endings are normalized to LF and the file is UTF-8.",
        "",
        "Rows: %d" % n,
        "",
        "## Columns",
        "",
        "Each column is labelled FACT (meaning follows from the known",
        "qwen-backlog-check format) or UNKNOWN (not verified from the",
        "file alone; no meaning is claimed).",
        "",
        "| column | label | meaning |",
        "| --- | --- | --- |",
    ]
    for col in header:
        if col in KNOWN_COLUMNS:
            lines.append("| %s | FACT | %s |" % (col, KNOWN_COLUMNS[col]))
        else:
            lines.append("| %s | UNKNOWN | UNKNOWN: meaning not verified from this file alone. |" % col)
    lines += [
        "",
        "## Files",
        "",
        "- " + CSV_NAME + " - the normalized inventory CSV.",
        "- " + SUMS_NAME + " - SHA-256 of the CSV and of this card.",
        "",
        "Live Hugging Face upload: UNTESTED (this tool publishes nothing).",
        "",
    ]
    return "\n".join(lines)


def write_bundle(out_dir, header, rows, title):
    """Write CSV, card and SHA256SUMS; return list of file names written."""
    out = Path(out_dir)
    try:
        out.mkdir(parents=True, exist_ok=True)
        blob = normalized_csv(header, rows)
        # Round-trip the normalized bytes before trusting them.
        check_rows = list(csv.reader(io.StringIO(blob.decode("utf-8"), newline=""), strict=True))
        if not check_rows or check_rows[0] != header or check_rows[1:] != rows:
            raise CheckFailure("normalized csv does not round-trip")
        (out / CSV_NAME).write_bytes(blob)
        card = card_text(title, header, len(rows)).encode("utf-8")
        (out / CARD_NAME).write_bytes(card)
        sums = "%s  %s\n%s  %s\n" % (sha256(blob), CSV_NAME, sha256(card), CARD_NAME)
        (out / SUMS_NAME).write_text(sums, encoding="utf-8")
    except OSError as e:
        raise UsageError("cannot write bundle in %s: %s" % (out, e))
    return [CSV_NAME, CARD_NAME, SUMS_NAME]


def write_report(path, rep):
    try:
        p = Path(path)
        if str(p.parent) not in ("", "."):
            p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        return True
    except OSError as e:
        print("error: cannot write --json-out (%s): %s" % (path, e), file=sys.stderr)
        return False


def report(ok, status, source, out_dir, rows, columns, files, reason):
    return {
        "ok": bool(ok), "status": status, "source": str(source),
        "out_dir": str(out_dir), "rows": rows, "columns": columns,
        "files": files, "reason": reason,
    }


def extract_json_out(argv_list):
    for i, a in enumerate(argv_list):
        if a == "--json-out" and i + 1 < len(argv_list):
            return argv_list[i + 1]
        if a.startswith("--json-out="):
            return a.split("=", 1)[1]
    return None


def main(argv=None):
    argv_list = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(
        description="Validate backlog_inventory.csv and write an HF-ready bundle locally. Offline; publishes nothing.")
    ap.add_argument("source", help="input CSV (qwen-backlog-check format; id column required)")
    ap.add_argument("out_dir", help="folder to write the bundle into")
    ap.add_argument("--title", default="Backlog inventory")
    ap.add_argument("--json-out", default=None, metavar="PATH")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 2
        json_out = extract_json_out(argv_list)
        if json_out and code != 0:
            pos = [a for a in argv_list if not a.startswith("-")]
            write_report(json_out, report(False, "usage", pos[0] if pos else "",
                                           pos[1] if len(pos) > 1 else "", None, None, [],
                                           "usage error (exit %d)" % code))
        raise
    try:
        if not Path(args.source).is_file():
            raise UsageError("input not found: %s" % args.source)
        header, rows = read_csv(args.source)
        try:
            summary = validate(header, rows)
        except CheckFailure as e:
            print("FAIL validation: %s" % e)
            if args.json_out and not write_report(args.json_out, report(
                    False, "validation_failed", args.source, args.out_dir,
                    len(rows), header, [], str(e))):
                return 2
            return 1
        files = write_bundle(args.out_dir, header, rows, args.title)
        print("PASS export: %s" % summary)
        print("bundle: %s" % ", ".join(files))
        if args.json_out and not write_report(args.json_out, report(
                True, "ok", args.source, args.out_dir, len(rows), header, files, summary)):
            return 2
        return 0
    except UsageError as e:
        print("error: %s" % e, file=sys.stderr)
        if args.json_out:
            write_report(args.json_out, report(False, "usage", args.source, args.out_dir,
                                               None, None, [], str(e)))
        return 2
    except CheckFailure as e:
        print("FAIL validation: %s" % e)
        if args.json_out:
            write_report(args.json_out, report(False, "validation_failed", args.source,
                                               args.out_dir, None, None, [], str(e)))
        return 1


if __name__ == "__main__":
    sys.exit(main())
