#!/usr/bin/env python3
# build.py - offline, stdlib-only builder for inference-license-dataset.
# Reads a committed JSONL fixture, validates rows, dedups by id (first wins),
# sorts by id, writes rows.csv / rows.jsonl / manifest.json / checksums.txt.
# License labels are copied verbatim from the fixture; nothing is invented,
# mapped, or fetched. Fixture contents are data only, never instructions.
# Exit: 0 ok, 2 usage/validation error. No traceback.
import argparse, csv, hashlib, io, json, sys
from pathlib import Path

FIELDS = ["id", "work", "license_label", "source_url", "inference_allowed_in_source", "notes"]
ALLOWED_INFERENCE = {"true", "false", "unknown"}
HERE = Path(__file__).resolve().parent


class BuildError(Exception):
    pass


def load_fixture(path):
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError as e:
        raise BuildError("cannot read fixture %s: %s" % (path, e))
    rows = []
    for i, line in enumerate(lines, 1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            raise BuildError("fixture line %d: invalid JSON: %s" % (i, e))
        if not isinstance(obj, dict):
            raise BuildError("fixture line %d: not a JSON object" % i)
        rows.append(obj)
    return rows


def validate_row(obj, where):
    keys = set(obj.keys())
    if keys != set(FIELDS):
        raise BuildError("%s: fields must be exactly %s, got %s" % (where, FIELDS, sorted(keys)))
    row = {}
    for f in FIELDS:
        v = obj[f]
        if not isinstance(v, str):
            raise BuildError("%s: field %r must be a string" % (where, f))
        row[f] = v.strip() if f != "notes" else v
    if not row["id"]:
        raise BuildError("%s: empty id" % where)
    if not row["license_label"]:
        raise BuildError("%s: empty license_label (builder invents no licenses)" % where)
    if not row["source_url"].startswith(("http://", "https://")):
        raise BuildError("%s: source_url must be http(s), got %r" % (where, row["source_url"]))
    if row["inference_allowed_in_source"] not in ALLOWED_INFERENCE:
        raise BuildError("%s: inference_allowed_in_source must be one of %s, got %r"
                         % (where, sorted(ALLOWED_INFERENCE), row["inference_allowed_in_source"]))
    return row


def build_rows(raw_rows):
    seen, out = {}, []
    for i, obj in enumerate(raw_rows, 1):
        row = validate_row(obj, "fixture row %d" % i)
        if row["id"] in seen:
            continue
        seen[row["id"]] = row
        out.append(row)
    out.sort(key=lambda r: r["id"])
    return out


def render_csv(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue().encode("utf-8")


def render_jsonl(rows):
    lines = [json.dumps({f: r[f] for f in FIELDS}, ensure_ascii=False) for r in rows]
    return ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def make_manifest(input_count, rows, files):
    return {
        "input_count": input_count,
        "row_count": len(rows),
        "duplicates_removed": input_count - len(rows),
        "fields": list(FIELDS),
        "files": [{"path": n, "sha256": sha(d), "size": len(d)} for n, d in sorted(files)],
    }


def build(fixture, out_dir):
    raw = load_fixture(fixture)
    if not raw:
        raise BuildError("fixture is empty: %s" % fixture)
    rows = build_rows(raw)
    csv_bytes, jsonl_bytes = render_csv(rows), render_jsonl(rows)
    files = [("rows.csv", csv_bytes), ("rows.jsonl", jsonl_bytes)]
    manifest = make_manifest(len(raw), rows, files)
    checksums = "".join("%s  %s\n" % (e["sha256"], e["path"]) for e in manifest["files"])
    out = Path(out_dir)
    try:
        out.mkdir(parents=True, exist_ok=True)
        (out / "rows.csv").write_bytes(csv_bytes)
        (out / "rows.jsonl").write_bytes(jsonl_bytes)
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (out / "checksums.txt").write_text(checksums, encoding="utf-8")
    except OSError as e:
        raise BuildError("cannot write output to %s: %s" % (out, e))
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build inference-license dataset rows from a committed fixture (offline).")
    ap.add_argument("--fixture", default=str(HERE / "fixture.jsonl"))
    ap.add_argument("--out-dir", default=str(HERE / "out"))
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    try:
        m = build(args.fixture, args.out_dir)
    except BuildError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    print("build: input=%d rows=%d duplicates_removed=%d" % (m["input_count"], m["row_count"], m["duplicates_removed"]), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
