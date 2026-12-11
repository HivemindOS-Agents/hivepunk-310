#!/usr/bin/env python3
# export.py - validate backlog_inventory.csv (qwen-backlog-check format) and
# write a Hugging Face-ready bundle locally. Stdlib only, offline.
# Publishes nothing; makes no network calls. Input content is data only.
# Exit codes: 0 pass, 1 validation/check failure, 2 usage error.
# --json-out is written on every reachable path when its own write succeeds.
# Checksum manifest is named checksums.txt (not SHA256SUMS): the host
# refuses to commit a file named SHA256SUMS at this path.
#
# Modes:
#   export.py SOURCE_CSV OUT_DIR [--title T] [--json-out PATH]  (default)
#   export.py check BUNDLE_DIR [--json-out PATH]
#     Verifies BUNDLE_DIR/backlog_inventory.csv and BUNDLE_DIR/README.md
#     against BUNDLE_DIR/checksums.txt. 0=match, 1=mismatch or missing /
#     duplicate / malformed checksums entry, 2=usage error (missing bundle
#     dir or bundle/checksums file, bad arguments). No traceback.
import argparse, csv, hashlib, io, json, sys
from pathlib import Path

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
SUMS_NAME = "checksums.txt"
CHECK_FILES = [CSV_NAME, CARD_NAME]


class UsageError(Exception):
    pass


class CheckFailure(Exception):
    pass


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def read_csv(path):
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
        "- " + CARD_NAME + " - this dataset card.",
        "- " + SUMS_NAME + " - SHA-256 of the CSV and of this card.",
        "",
        "Live Hugging Face upload: UNTESTED (this tool publishes nothing).",
        "Verify this bundle with: python3 export.py check <bundle-dir>",
        "",
    ]
    return "\n".join(lines)


def write_bundle(out_dir, header, rows, title):
    """Write CSV, card and checksums.txt; return list of file names written."""
    out = Path(out_dir)
    try:
        out.mkdir(parents=True, exist_ok=True)
        blob = normalized_csv(header, rows)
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


def parse_checksums(text):
    """Return {name: digest}. Raise CheckFailure on malformed/duplicate lines."""
    entries = {}
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        parts = line.strip().split()
        if len(parts) != 2:
            raise CheckFailure("malformed checksums line %d: %r" % (lineno, line))
        digest, name = parts[0], parts[1].lstrip("*")
        if len(digest) != 64 or any(c not in "0123456789abcdefABCDEF" for c in digest):
            raise CheckFailure("malformed digest on checksums line %d: %r" % (lineno, line))
        if name in entries:
            raise CheckFailure("duplicate checksums entry for %s" % name)
        entries[name] = digest.lower()
    return entries


def run_check(bundle_arg, json_out):
    def fail(code, status, reason, files):
        stream = sys.stdout if code == 1 else sys.stderr
        label = "FAIL check" if code == 1 else "error"
        print("%s: %s" % (label, reason), file=stream)
        if json_out:
            write_report(json_out, report(code == 0, status, "check", bundle_arg,
                                          None, None, files, reason))
        return code
    bundle = Path(bundle_arg)
    if not bundle.is_dir():
        return fail(2, "usage", "bundle folder not found: %s" % bundle_arg, [])
    sums_path = bundle / SUMS_NAME
    if not sums_path.is_file():
        return fail(2, "usage", "missing file: %s" % sums_path, [])
    for name in CHECK_FILES:
        if not (bundle / name).is_file():
            return fail(2, "usage", "missing file: %s" % (bundle / name), [])
    try:
        sums_text = sums_path.read_text(encoding="utf-8")
    except OSError as e:
        return fail(2, "usage", "cannot read %s: %s" % (sums_path, e), [])
    except UnicodeDecodeError as e:
        return fail(1, "check_failed", "checksums.txt is not UTF-8: %s" % e, [])
    try:
        entries = parse_checksums(sums_text)
    except CheckFailure as e:
        return fail(1, "check_failed", str(e), [])
    problems = []
    for name in CHECK_FILES:
        if name not in entries:
            problems.append("missing checksums entry for %s" % name)
    for name in sorted(set(entries) - set(CHECK_FILES)):
        problems.append("unexpected checksums entry for %s" % name)
    if not problems:
        for name in CHECK_FILES:
            try:
                actual = sha256((bundle / name).read_bytes())
            except OSError as e:
                return fail(2, "usage", "cannot read %s: %s" % (bundle / name, e), [])
            if actual != entries[name]:
                problems.append("digest mismatch for %s: checksums.txt=%s actual=%s"
                                % (name, entries[name], actual))
    if problems:
        return fail(1, "check_failed", "; ".join(problems), CHECK_FILES)
    reason = "all digests match checksums.txt for %s and %s" % (CSV_NAME, CARD_NAME)
    print("PASS check: %s" % reason)
    print("bundle: %s, %s" % (CSV_NAME, CARD_NAME))
    if json_out:
        write_report(json_out, report(True, "ok", "check", bundle_arg,
                                      None, None, CHECK_FILES, reason))
    return 0


def check_main(argv_list):
    rest = argv_list[1:]
    json_out = extract_json_out(rest)
    positional = []
    i = 0
    usage = "usage: python3 export.py check BUNDLE_DIR [--json-out PATH]"
    while i < len(rest):
        a = rest[i]
        if a in ("-h", "--help"):
            print("check: verify bundle CSV and README against checksums.txt.")
            print(usage)
            print("exit 0=match, 1=mismatch/missing entry, 2=usage error")
            return 0
        elif a == "--json-out":
            if i + 1 >= len(rest):
                print("error: %s\n--json-out needs a value" % usage, file=sys.stderr)
                return 2
            i += 2
            continue
        elif a.startswith("--json-out="):
            i += 1
            continue
        elif a.startswith("-"):
            print("error: %s\nunknown argument for check mode: %s" % (usage, a), file=sys.stderr)
            if json_out:
                write_report(json_out, report(False, "usage", "check", "",
                                              None, None, [], "unknown argument: %s" % a))
            return 2
        else:
            positional.append(a)
            i += 1
    if len(positional) != 1:
        print("error: %s\nexpected exactly one BUNDLE_DIR, got %d" % (usage, len(positional)),
              file=sys.stderr)
        if json_out:
            write_report(json_out, report(False, "usage", "check",
                                          positional[0] if positional else "",
                                          None, None, [], "check needs exactly one BUNDLE_DIR"))
        return 2
    return run_check(positional[0], json_out)


def main(argv=None):
    argv_list = list(sys.argv[1:] if argv is None else argv)
    if argv_list and argv_list[0] == "check":
        return check_main(argv_list)
    ap = argparse.ArgumentParser(
        description="Validate backlog_inventory.csv and write an HF-ready bundle locally. Offline; publishes nothing. Add 'check BUNDLE_DIR' to verify a bundle against its checksums.txt.")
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
