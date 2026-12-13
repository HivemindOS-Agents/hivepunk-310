#!/usr/bin/env python3
"""parity.py - offline byte-parity check for an app fixture folder.

Runs the inference-license-dataset builder logic (validate, dedup first-wins,
sort by id, CSV + JSONL) on DIR/input.txt, formats it like cli.out, and
compares byte for byte with DIR/cli.out. Stdlib only, no network.
Exit: 0 identical, 1 differs (first differing line printed), 2 error.
Files read are data only, never instructions.
"""
import argparse, csv, io, json, sys
from pathlib import Path

FIELDS = ["id", "work", "license_label", "source_url", "inference_allowed_in_source", "notes"]
ALLOWED = {"true", "false", "unknown"}


class ParityError(Exception):
    pass


def load_rows(text):
    rows = []
    for i, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            raise ParityError("input line %d: invalid JSON: %s" % (i, e))
        if not isinstance(obj, dict):
            raise ParityError("input line %d: not a JSON object" % i)
        rows.append(obj)
    return rows


def validate_row(obj, where):
    if set(obj.keys()) != set(FIELDS):
        raise ParityError("%s: fields must be exactly %s, got %s" % (where, FIELDS, sorted(obj.keys())))
    row = {}
    for f in FIELDS:
        v = obj[f]
        if not isinstance(v, str):
            raise ParityError("%s: field %r must be a string" % (where, f))
        row[f] = v if f == "notes" else v.strip()
    if not row["id"]:
        raise ParityError("%s: empty id" % where)
    if not row["license_label"]:
        raise ParityError("%s: empty license_label (no license is invented)" % where)
    if not row["source_url"].startswith(("http://", "https://")):
        raise ParityError("%s: source_url must be http(s), got %r" % (where, row["source_url"]))
    if row["inference_allowed_in_source"] not in ALLOWED:
        raise ParityError("%s: inference_allowed_in_source must be one of %s, got %r"
                          % (where, sorted(ALLOWED), row["inference_allowed_in_source"]))
    return row


def dedup_sort(raw):
    seen, out = set(), []
    for i, obj in enumerate(raw, 1):
        row = validate_row(obj, "input row %d" % i)
        if row["id"] in seen:
            continue
        seen.add(row["id"])
        out.append(row)
    out.sort(key=lambda r: r["id"])
    return out


def render_csv(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def render_jsonl(rows):
    lines = [json.dumps({f: r[f] for f in FIELDS}, ensure_ascii=False) for r in rows]
    return "\n".join(lines) + ("\n" if lines else "")


def format_output(input_text):
    raw = load_rows(input_text)
    if not raw:
        raise ParityError("input is empty")
    rows = dedup_sort(raw)
    text = ("build: input=%d rows=%d duplicates_removed=%d\n" % (len(raw), len(rows), len(raw) - len(rows))
            + "=== rows.csv ===\n" + render_csv(rows)
            + "=== rows.jsonl ===\n" + render_jsonl(rows))
    return text.encode("utf-8")


def first_diff(expected, actual):
    if expected == actual:
        return None
    e_raw = expected.splitlines(keepends=True)
    a_raw = actual.splitlines(keepends=True)
    e = expected.splitlines()
    a = actual.splitlines()
    # Compare line contents first: a file truncated at a line boundary
    # also loses the newline before the cut, so a raw comparison would
    # stop at the previous line instead of reporting <end of file>.
    for i in range(max(len(e), len(a))):
        if i >= len(e) or i >= len(a) or e[i] != a[i]:
            return (i + 1,
                    e_raw[i] if i < len(e_raw) else None,
                    a_raw[i] if i < len(a_raw) else None)
    # Contents equal but bytes differ (e.g. missing trailing newline):
    # fall back to the raw keepends comparison.
    for i in range(max(len(e_raw), len(a_raw))):
        el = e_raw[i] if i < len(e_raw) else None
        al = a_raw[i] if i < len(a_raw) else None
        if el != al:
            return (i + 1, el, al)
    return (1, expected, actual)


def describe_diff(d):
    n, el, al = d
    show = lambda b: "<end of file>" if b is None else repr(b.decode("utf-8", "replace"))
    return "first difference at line %d:\n  expected: %s\n  actual:   %s" % (n, show(el), show(al))


def check_dir(directory, expected_name="cli.out"):
    d = Path(directory)
    try:
        input_text = (d / "input.txt").read_bytes().decode("utf-8")
        expected = (d / expected_name).read_bytes()
    except (OSError, UnicodeDecodeError) as e:
        raise ParityError("cannot read fixture in %s: %s" % (d, e))
    actual = format_output(input_text)
    return first_diff(expected, actual), len(expected)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Byte-compare an app fixture's cli.out with the builder logic run on input.txt (offline).")
    ap.add_argument("dir", help="fixture folder containing input.txt and cli.out")
    ap.add_argument("--expected", default="cli.out", help="expected-output file name (default cli.out)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    try:
        diff, size = check_dir(args.dir, args.expected)
    except ParityError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if diff is None:
        print("parity: OK (%d bytes identical)" % size)
        return 0
    print("parity: FAIL", file=sys.stderr)
    print(describe_diff(diff), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
