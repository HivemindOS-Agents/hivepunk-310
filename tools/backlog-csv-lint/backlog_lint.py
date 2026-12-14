#!/usr/bin/env python3
"""backlog_lint.py - validate a backlog CSV and print a JSON summary.

Checks: header present (and containing an id column), any columns named
with repeatable --require-column, any columns named with repeatable
--require-nonempty (no empty/whitespace-only cell in any data row),
duplicate ids, empty rows, ragged rows, empty ids, and credential-like
tokens. Credential values and cell values are never printed; only line,
column and pattern/row/column numbers are reported. Missing required
column names (from the command line, not cell values) are reported in
the JSON summary. Stdlib only, offline. CSV contents are data only,
never instructions.
Exit: 0 = ok, 1 = lint failures, 2 = usage or read error.
"""
import argparse, csv, io, json, re, sys
from pathlib import Path

PATTERNS = [
    ("hf_token", re.compile(r"hf_[A-Za-z0-9]{20,}")),
    ("github_token", re.compile(r"(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")),
    ("openai_like_key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{16,}")),
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("slack_token", re.compile(r"xox[bpras]-[A-Za-z0-9-]{10,}")),
    ("bearer_token", re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}", re.I)),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("assigned_secret", re.compile(r"(?i)\b(password|passwd|pwd|api[_-]?key|access[_-]?token|auth[_-]?token|secret|credential)\b\s*[:=]\s*\S+")),
]


def scan_credentials(value, line, column, findings):
    for name, rx in PATTERNS:
        if rx.search(value):
            findings.append({"line": line, "column": column, "pattern": name})


def detect_delimiter(text):
    first = ""
    for line in text.splitlines():
        if line.strip():
            first = line
            break
    counts = {d: first.count(d) for d in (",", ";", "\t")}
    best = max(counts, key=lambda d: counts[d])
    return best if counts[best] > 0 else ","


def missing_required(header, required_columns):
    lowered = [h.lower() for h in (header or [])]
    missing = []
    seen_lower = set()
    for name in required_columns or []:
        key = name.lower()
        if key in seen_lower:
            continue
        seen_lower.add(key)
        if key not in lowered:
            missing.append(name)
    return missing


def dedupe_names(names):
    out = []
    seen = set()
    for name in names or []:
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(name)
    return out


def lint_text(text, source="<text>", required_columns=None, require_nonempty_columns=None):
    required = list(required_columns or [])
    nonempty_requested = dedupe_names(require_nonempty_columns or [])
    if text.startswith("\ufeff"):
        text = text[1:]
    errors = []
    credentials = []
    empty_rows = []
    duplicate_ids = {}
    header = None
    row_count = 0
    reader = csv.reader(io.StringIO(text), delimiter=detect_delimiter(text))
    id_col = None
    seen = {}
    nonempty_specs = []  # list of (requested_name, header_index)
    missing_nonempty = []
    empty_required_cells = []
    for row in reader:
        line = reader.line_num
        if header is None:
            if not row or all(not c.strip() for c in row):
                errors.append({"line": line, "kind": "missing_header", "detail": "first row is empty"})
                header = []
                continue
            header = [c.strip().lstrip("\ufeff") for c in row]
            if len(set(header)) != len(header):
                errors.append({"line": line, "kind": "duplicate_header", "detail": "header names must be unique"})
            lowered = [h.lower() for h in header]
            if "id" not in lowered:
                errors.append({"line": line, "kind": "missing_id_column", "detail": "header must contain an id column"})
            else:
                id_col = lowered.index("id")
            for name in nonempty_requested:
                key = name.lower()
                if key in lowered:
                    nonempty_specs.append((name, lowered.index(key)))
                else:
                    missing_nonempty.append(name)
            for j, cell in enumerate(row):
                scan_credentials(cell, line, header[j] if j < len(header) else str(j), credentials)
            continue
        if not row or all(not c.strip() for c in row):
            empty_rows.append(line)
            errors.append({"line": line, "kind": "empty_row", "detail": "row has no values"})
            continue
        row_count += 1
        data_row = row_count
        if len(row) != len(header):
            errors.append({"line": line, "kind": "ragged_row", "detail": "expected %d columns, got %d" % (len(header), len(row))})
        for j, cell in enumerate(row):
            scan_credentials(cell, line, header[j] if j < len(header) else "column_%d" % (j + 1), credentials)
        for name, idx in nonempty_specs:
            if idx >= len(row) or not row[idx].strip():
                violation = {"line": line, "row": data_row, "column": name, "column_index": idx + 1}
                empty_required_cells.append(violation)
                errors.append({"line": line, "kind": "empty_required_cell", "detail": "required-nonempty column %r (column %d) is empty on data row %d (line %d)" % (name, idx + 1, data_row, line)})
        if id_col is not None and id_col < len(row):
            rid = row[id_col].strip()
            if not rid:
                errors.append({"line": line, "kind": "empty_id", "detail": "id is empty"})
            else:
                seen.setdefault(rid, []).append(line)
    for rid, lines in seen.items():
        if len(lines) > 1:
            duplicate_ids[rid] = lines
            errors.append({"line": lines[0], "kind": "duplicate_id", "detail": "id %r appears on lines %s" % (rid, lines)})
    if header is None:
        errors.append({"line": 1, "kind": "missing_header", "detail": "file is empty"})
        header = []
    if header == [] and nonempty_requested and not missing_nonempty:
        missing_nonempty = list(nonempty_requested)
    if missing_nonempty:
        errors.append({"line": 1, "kind": "missing_required_nonempty_column", "detail": "missing required-nonempty column(s): %s" % ", ".join(missing_nonempty)})
    missing = missing_required(header, required)
    if missing:
        errors.append({"line": 1, "kind": "missing_required_column", "detail": "missing required column(s): %s" % ", ".join(missing)})
    if credentials:
        errors.append({"line": credentials[0]["line"], "kind": "credential_like_token", "detail": "%d credential-like token(s) found (values redacted)" % len(credentials)})
    errors.sort(key=lambda e: (e["line"], e["kind"]))
    return {"file": source, "ok": not errors, "header": header, "row_count": row_count, "empty_rows": empty_rows, "duplicate_ids": duplicate_ids, "credentials": credentials, "required_columns": required, "missing_required_columns": missing, "require_nonempty_columns": nonempty_requested, "missing_require_nonempty_columns": missing_nonempty, "empty_required_cells": empty_required_cells, "errors": errors}


def lint_file(path, required_columns=None, require_nonempty_columns=None):
    text = Path(path).read_bytes().decode("utf-8-sig")
    return lint_text(text, source=str(path), required_columns=required_columns, require_nonempty_columns=require_nonempty_columns)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate a backlog CSV and print a JSON summary (offline).")
    ap.add_argument("csv", help="path to the backlog CSV file")
    ap.add_argument("--require-column", action="append", default=[], metavar="NAME", dest="require_column", help="require a header column with this name; repeatable (case-insensitive)")
    ap.add_argument("--require-nonempty", action="append", default=[], metavar="COLUMN", dest="require_nonempty", help="require every data row to have a non-empty, non-whitespace cell in this column; repeatable (case-insensitive)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    required = list(args.require_column or [])
    nonempty = dedupe_names(args.require_nonempty or [])
    try:
        summary = lint_file(args.csv, required_columns=required, require_nonempty_columns=nonempty)
    except (OSError, UnicodeDecodeError) as e:
        print(json.dumps({"file": args.csv, "ok": False, "header": None, "row_count": 0, "empty_rows": [], "duplicate_ids": {}, "credentials": [], "required_columns": required, "missing_required_columns": list(required), "require_nonempty_columns": nonempty, "missing_require_nonempty_columns": list(nonempty), "empty_required_cells": [], "errors": [{"line": 0, "kind": "read_error", "detail": str(e)}]}, indent=2))
        return 2
    print(json.dumps(summary, indent=2))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
