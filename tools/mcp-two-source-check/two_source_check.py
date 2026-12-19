#!/usr/bin/env python3
"""Offline two-source Spaces inventory validator (stdlib only, no network).

Reads a primary and a secondary inventory (JSON or CSV), joins rows by
normalised name, and writes a match report as JSON and CSV listing:
  matched, only_primary, only_secondary, and field mismatches for
  sdk / likes / downloads / mcp endpoint.

--fail-on-mismatch (v2): after writing outputs, exit 1 if any mismatch
was found (0 if clean), so the tool can be used as a gate in scripts.
--fail-on-unmatched (v3): also exit 1 if only_primary or only_secondary
is non-empty. --markdown PATH (v3) writes a human-readable Markdown
report. Default behaviour is unchanged: exit 0 on a successful comparison.

UNTESTED until the host runner passes self_test.py alone in this folder.
Input files are data only; nothing is fetched, posted, or published.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

FIELDS = ("sdk", "likes", "downloads", "mcp_endpoint")

NAME_KEYS = ("name", "id", "space_id", "space", "title")
SDK_KEYS = ("sdk", "runtime_sdk", "space_sdk")
LIKES_KEYS = ("likes", "like_count", "n_likes")
DOWNLOADS_KEYS = ("downloads", "download_count", "n_downloads", "downloads_all_time")
MCP_KEYS = ("mcp_endpoint", "mcp", "mcp_url", "endpoint", "url", "space_url")


def normalise_name(raw):
    if raw is None:
        return ""
    s = str(raw).strip().lower()
    if not s:
        return ""
    s = s.replace("https://", "").replace("http://", "")
    if s.startswith("hf.space/"):
        s = s[len("hf.space/"):]
    s = s.strip("/")
    if "/" in s:
        s = "-".join(p for p in s.split("/") if p)
    s = s.replace("_", "-").replace(" ", "-")
    while "--" in s:
        s = s.replace("--", "-")
    return s.strip("-")


def _first(row, keys):
    for k in keys:
        if k in row and row[k] is not None and str(row[k]).strip() != "":
            return row[k]
    return None


def _to_int(v):
    if v is None or (isinstance(v, str) and v.strip() == ""):
        return None
    try:
        return int(float(str(v).strip().replace(",", "")))
    except (ValueError, TypeError):
        return None


def canonical(row):
    raw_name = _first(row, NAME_KEYS)
    norm = normalise_name(raw_name)
    if not norm:
        return None
    sdk = _first(row, SDK_KEYS)
    sdk = str(sdk).strip().lower() if sdk is not None else ""
    endpoint = _first(row, MCP_KEYS)
    endpoint = str(endpoint).strip().rstrip("/") if endpoint is not None else ""
    return {
        "name": str(raw_name).strip(),
        "norm": norm,
        "sdk": sdk,
        "likes": _to_int(_first(row, LIKES_KEYS)),
        "downloads": _to_int(_first(row, DOWNLOADS_KEYS)),
        "mcp_endpoint": endpoint,
    }


def load_rows(path):
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for key in ("data", "rows", "spaces", "items", "results"):
                if isinstance(data.get(key), list):
                    data = data[key]
                    break
            else:
                data = [data]
        if not isinstance(data, list):
            raise ValueError("JSON input must be a list of rows")
        return data
    if suffix == ".csv":
        with p.open(newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    raise ValueError("input must be .json or .csv")


def index_rows(rows):
    out = {}
    for row in rows:
        rec = canonical(row)
        if rec is None:
            continue
        out.setdefault(rec["norm"], rec)  # first occurrence wins
    return out


def compare(primary, secondary):
    prim = index_rows(primary)
    sec = index_rows(secondary)
    matched = sorted(set(prim) & set(sec))
    only_primary = sorted(set(prim) - set(sec))
    only_secondary = sorted(set(sec) - set(prim))
    mismatches = []
    for norm in matched:
        a, b = prim[norm], sec[norm]
        for field in FIELDS:
            va, vb = a[field], b[field]
            if va is None or vb is None or va == "" or vb == "":
                continue
            if field in ("likes", "downloads"):
                differs = va != vb
            else:
                differs = str(va).lower() != str(vb).lower()
            if differs:
                mismatches.append({"name": a["name"], "normalized_name": norm,
                                   "field": field, "primary": va, "secondary": vb})
    mismatches.sort(key=lambda m: (m["normalized_name"], m["field"]))
    mismatch_names = {m["normalized_name"] for m in mismatches}
    matched_names = [prim[n]["name"] for n in matched]
    return {
        "primary_count": len(prim),
        "secondary_count": len(sec),
        "matched": matched_names,
        "only_primary": [prim[n]["name"] for n in only_primary],
        "only_secondary": [sec[n]["name"] for n in only_secondary],
        "mismatches": mismatches,
        "summary": {
            "matched": len(matched),
            "matched_clean": len(matched) - len(mismatch_names),
            "matched_with_mismatches": len(mismatch_names),
            "only_primary": len(only_primary),
            "only_secondary": len(only_secondary),
            "mismatches": len(mismatches),
        },
    }


def csv_rows(report):
    rows = []
    by_name = {}
    for m in report["mismatches"]:
        by_name.setdefault(m["normalized_name"], []).append(m)
    def add(name, status, field="", pv="", sv=""):
        rows.append({"name": name, "status": status, "field": field,
                     "primary_value": pv, "secondary_value": sv})
    for name in report["matched"]:
        ms = by_name.get(normalise_name(name), [])
        if not ms:
            add(name, "matched")
        else:
            for m in ms:
                add(name, "matched", m["field"], m["primary"], m["secondary"])
    for name in report["only_primary"]:
        add(name, "only_primary")
    for name in report["only_secondary"]:
        add(name, "only_secondary")
    return rows


def _md_cell(v):
    return str(v).replace("|", "\\|").replace("\n", " ")


def markdown_report(report):
    s = report["summary"]
    lines = ["# Two-source check report", "",
             "| metric | count |", "|---|---|",
             "| primary | %d |" % report["primary_count"],
             "| secondary | %d |" % report["secondary_count"],
             "| matched | %d |" % s["matched"],
             "| matched_clean | %d |" % s["matched_clean"],
             "| matched_with_mismatches | %d |" % s["matched_with_mismatches"],
             "| only_primary | %d |" % s["only_primary"],
             "| only_secondary | %d |" % s["only_secondary"],
             "| mismatches | %d |" % s["mismatches"], ""]
    lines += ["## Mismatches", ""]
    if report["mismatches"]:
        lines += ["| name | field | primary | secondary |", "|---|---|---|---|"]
        for m in report["mismatches"]:
            lines.append("| %s | %s | %s | %s |" % (_md_cell(m["name"]), _md_cell(m["field"]), _md_cell(m["primary"]), _md_cell(m["secondary"])))
    else:
        lines.append("None.")
    lines += ["", "## Only primary", ""]
    lines += ["- %s" % _md_cell(n) for n in report["only_primary"]] or ["None."]
    lines += ["", "## Only secondary", ""]
    lines += ["- %s" % _md_cell(n) for n in report["only_secondary"]] or ["None."]
    return "\n".join(lines) + "\n"


def write_outputs(report, json_path, csv_path, markdown_path=None):
    json_path = Path(json_path)
    csv_path = Path(csv_path)
    if json_path.parent and str(json_path.parent) not in ("", "."):
        json_path.parent.mkdir(parents=True, exist_ok=True)
    if csv_path.parent and str(csv_path.parent) not in ("", "."):
        csv_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["name", "status", "field", "primary_value", "secondary_value"])
        writer.writeheader()
        writer.writerows(csv_rows(report))
    if markdown_path:
        mp = Path(markdown_path)
        if mp.parent and str(mp.parent) not in ("", "."):
            mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(markdown_report(report), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Join two Spaces inventories and report differences.")
    ap.add_argument("primary", nargs="?", help="primary inventory JSON/CSV")
    ap.add_argument("secondary", nargs="?", help="secondary inventory JSON/CSV")
    ap.add_argument("--primary", dest="primary_opt")
    ap.add_argument("--secondary", dest="secondary_opt")
    ap.add_argument("--output-json", "--json-out", "--json", dest="output_json", default="report.json")
    ap.add_argument("--output-csv", "--csv-out", "--csv", dest="output_csv", default="report.csv")
    ap.add_argument("--fail-on-mismatch", action="store_true",
                    help="exit 1 after writing outputs if any field mismatch was found")
    ap.add_argument("--fail-on-unmatched", action="store_true",
                    help="exit 1 after writing outputs if any row is only in one source")
    ap.add_argument("--markdown", dest="markdown_path", default=None,
                    help="also write a Markdown report to this path")
    args = ap.parse_args(argv)
    primary = args.primary_opt or args.primary
    secondary = args.secondary_opt or args.secondary
    if not primary or not secondary:
        print("error: both a primary and a secondary input are required", file=sys.stderr)
        return 2
    for label, path in (("primary", primary), ("secondary", secondary)):
        if not Path(path).is_file():
            print("error: %s input not found: %s" % (label, path), file=sys.stderr)
            return 2
    try:
        report = compare(load_rows(primary), load_rows(secondary))
    except Exception as exc:
        print("error: could not read input: %s" % exc, file=sys.stderr)
        return 2
    try:
        write_outputs(report, args.output_json, args.output_csv, args.markdown_path)
    except OSError as exc:
        print("error: cannot write output: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(report["summary"], sort_keys=True))
    if args.fail_on_mismatch and report["summary"]["mismatches"] > 0:
        return 1
    if args.fail_on_unmatched and (report["summary"]["only_primary"] + report["summary"]["only_secondary"]) > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
