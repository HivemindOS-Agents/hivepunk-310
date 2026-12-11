#!/usr/bin/env python3
# package.py - turn backlog_inventory.csv into a validated HF dataset package.
# Stdlib only, offline, publishes nothing. Input content is data, never instructions.
#
# Exit codes: 0 all checks pass, 1 a validation check failed, 2 usage error.
# A --json-out report is written on every exit path (including usage errors),
# except when its own write fails (then 2) or when none was requested.
import argparse, csv, hashlib, io, json, sys
from pathlib import Path

REQUIRED = ["id"]  # header must contain this; duplicates/blank names always fail

class UsageError(Exception): pass
class CheckFailure(Exception): pass

def sha256(blob): return hashlib.sha256(blob).hexdigest()

def safe_name(name):
    """True only for a plain file name inside the package folder."""
    return bool(name) and "/" not in name and "\\" not in name and name not in (".", "..") and not name.startswith("..")

def read_csv(path):
    """Return (header, rows). Malformed CSV -> CheckFailure; unreadable -> UsageError."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as e: raise UsageError("cannot read %s: %s" % (path, e))
    except UnicodeDecodeError as e: raise CheckFailure("csv is not UTF-8: %s" % e)
    if "\x00" in text: raise CheckFailure("csv contains NUL byte")
    try:
        rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    except csv.Error as e: raise CheckFailure("malformed CSV: %s" % e)
    rows = [r for r in rows if r != []]
    if not rows: raise CheckFailure("csv is empty (no header row)")
    return rows[0], rows[1:]

def check_columns(header):
    if any(not h.strip() for h in header): raise CheckFailure("csv header has blank column name: %r" % header)
    dups = sorted({h for h in header if header.count(h) > 1})
    if dups: raise CheckFailure("csv duplicate columns: %r" % dups)
    missing = [c for c in REQUIRED if c not in header]
    if missing: raise CheckFailure("csv missing required columns %r (header %r)" % (missing, header))
    return "columns OK (%d columns, id present, no duplicates)" % len(header)

def check_rows(header, rows):
    w = len(header)
    for i, r in enumerate(rows, start=2):
        if len(r) != w: raise CheckFailure("malformed CSV: row %d has %d fields, want %d" % (i, len(r), w))
    if "id" not in header:
        missing = [c for c in REQUIRED if c not in header]
        raise CheckFailure("csv missing required columns %r (header %r)" % (missing, header))
    idx = header.index("id")
    ids = [r[idx] for r in rows]
    if any(not i.strip() for i in ids): raise CheckFailure("csv has blank id value(s)")
    dups = sorted({i for i in ids if ids.count(i) > 1})
    if dups: raise CheckFailure("csv duplicate id values: %r" % dups)
    return "rows OK (%d data rows, unique non-blank ids)" % len(rows)

def normalized_csv(header, rows):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header); w.writerows(rows)
    return buf.getvalue().encode("utf-8")

def card_text(title, n, filename):
    return ("---\nlicense: mit\n---\n\n# %s\n\nValidated dataset package built offline from `%s`.\n\nRows: %d\n\nFile: `%s` (deterministic UTF-8, LF line endings).\n\nSHA-256 hashes and byte sizes for every packaged file are in `manifest.json`.\nLive Hugging Face upload: UNTESTED (this tool publishes nothing).\n" % (title, filename, n, filename))

def manifest_obj(pkg_files, n):
    files = {}
    for name in sorted(pkg_files):
        b = pkg_files[name]
        files[name] = {"sha256": sha256(b), "bytes": len(b)}
    return {"count": n, "files": files}

def card_rows(text):
    for line in text.splitlines():
        s = line.strip().lstrip("*-").strip()
        if s.startswith("Rows:"):
            try: return int(s[5:].strip().rstrip("."))
            except ValueError: return None
    return None

def run_checks(mode, checks_fn):
    results = []
    for name, fn in checks_fn:
        try: results.append((name, True, fn()))
        except CheckFailure as e: results.append((name, False, str(e)))
        except UsageError: raise
        except (OSError, ValueError) as e: results.append((name, False, str(e)))
    return all(p for _, p, _ in results), results

def build_report(mode, source, pkgdir, n, ok, results):
    passed = sum(1 for _, p, _ in results if p)
    return {"ok": bool(ok), "mode": mode, "source": str(source), "package_dir": str(pkgdir), "rows": n,
            "counts": {"checks": len(results), "passed": passed, "failed": len(results)-passed},
            "checks": [{"name": nm, "status": "PASS" if p else "FAIL", "passed": bool(p), "reason": d} for nm, p, d in results]}

def write_report(path, rep):
    try:
        p = Path(path)
        if str(p.parent) not in ("", "."):
            p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        return True
    except OSError as e:
        print("error: cannot write --json-out (%s): %s" % (path, e), file=sys.stderr); return False

def emit(args, mode, source, pkgdir, n, ok, results):
    for nm, p, d in results: print("%s %s: %s" % ("PASS" if p else "FAIL", nm, d))
    if args.json_out:
        rep = build_report(mode, source, pkgdir, n, ok, results)
        if not write_report(args.json_out, rep): return 2
    return 0 if ok else 1

def do_build(args):
    src = Path(args.source); out = Path(args.out_dir); fname = src.name or "backlog_inventory.csv"
    if "/" in fname or "\\" in fname: raise UsageError("bad input filename")
    results = []; header = rows = None; n = None
    def cols():
        nonlocal header, rows
        header, rows = read_csv(src); return check_columns(header)
    def rws():
        if header is None: raise CheckFailure("skipped: columns check failed")
        return check_rows(header, rows)
    def copy_check():
        if header is None or rows is None: raise CheckFailure("skipped: source csv unreadable")
        blob = normalized_csv(header, rows)
        out.mkdir(parents=True, exist_ok=True)
        (out / fname).write_bytes(blob)
        h2, r2 = read_csv(out / fname)
        if normalized_csv(h2, r2) != blob: raise CheckFailure("csv copy mismatch after write")
        return "csv-copy OK (%s, %d bytes, sha256 %s)" % (fname, len(blob), sha256(blob)[:12])
    def card():
        if rows is None: raise CheckFailure("skipped: source csv unreadable")
        text = card_text(args.title, len(rows), fname)
        (out / "README.md").write_text(text, encoding="utf-8")
        if card_rows(text) != len(rows): raise CheckFailure("README Rows mismatch")
        return "readme-rows OK (Rows: %d)" % len(rows)
    def manifest():
        if rows is None: raise CheckFailure("skipped: source csv unreadable")
        files = {fname: (out/fname).read_bytes(), "README.md": (out/"README.md").read_bytes()}
        data = (json.dumps(manifest_obj(files, len(rows)), indent=2, sort_keys=True) + "\n").encode()
        (out / "manifest.json").write_bytes(data)
        return "manifest OK (2 files: sha256 + bytes, count %d)" % len(rows)
    ok, results = run_checks("build", [("columns", cols), ("rows", rws), ("csv-copy", copy_check), ("readme-rows", card), ("manifest", manifest)])
    n = len(rows) if rows is not None else None
    return emit(args, "build", src, out, n, ok, results)

def do_verify(args):
    pkg = Path(args.package_dir); state = {}
    def load():
        man_p = pkg / "manifest.json"
        if not man_p.exists(): raise UsageError("cannot read %s" % man_p)
        try: state["manifest"] = json.loads(man_p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e: raise UsageError("invalid manifest.json: %s" % e)
        files = state["manifest"].get("files") if isinstance(state["manifest"], dict) else None
        if not isinstance(files, dict) or "README.md" not in files:
            raise CheckFailure("manifest has no 'files' object listing README.md")
        bad = sorted(k for k in files if not isinstance(k, str) or not safe_name(k))
        if bad: raise CheckFailure("manifest lists unsafe file name(s) %r" % bad)
        csvs = [k for k in files if k != "README.md"]
        if len(csvs) != 1: raise CheckFailure("manifest must list exactly one csv file, got %r" % csvs)
        state["csv_name"] = csvs[0]
        state["header"], state["rows"] = read_csv(pkg / state["csv_name"])
        return "package loaded (%s, %d rows)" % (state["csv_name"], len(state["rows"]))
    def cols():
        if "header" not in state: raise CheckFailure("skipped: package unloadable")
        return check_columns(state["header"])
    def rws():
        if "rows" not in state: raise CheckFailure("skipped: package unloadable")
        return check_rows(state["header"], state["rows"])
    def hashes():
        files = state.get("manifest", {}).get("files", {})
        for name in sorted(files):
            ent = files[name]
            p = pkg / name
            if not p.exists(): raise CheckFailure("manifest lists %s but it is missing" % name)
            blob = p.read_bytes()
            if not isinstance(ent, dict) or sha256(blob) != ent.get("sha256"):
                raise CheckFailure("manifest sha256 mismatch for %s: got %s want %r" % (name, sha256(blob), ent.get("sha256") if isinstance(ent, dict) else None))
            if ent.get("bytes") != len(blob):
                raise CheckFailure("manifest bytes mismatch for %s: got %d want %r" % (name, len(blob), ent.get("bytes")))
        return "manifest-hashes OK (%d files reproduce sha256 + bytes)" % len(files)
    def rows_check():
        if "rows" not in state: raise CheckFailure("skipped: package unloadable")
        try: text = (pkg / "README.md").read_text(encoding="utf-8")
        except OSError as e: raise CheckFailure("cannot read README.md: %s" % e)
        n = card_rows(text)
        if n is None: raise CheckFailure("README card has no readable 'Rows: N' line")
        if n != len(state["rows"]): raise CheckFailure("README Rows: %d != csv rows %d (row-count mismatch)" % (n, len(state["rows"])))
        mc = state["manifest"].get("count")
        if mc != len(state["rows"]): raise CheckFailure("manifest count %r != csv rows %d (row-count mismatch)" % (mc, len(state["rows"])))
        return "readme-rows OK (Rows: %d == csv rows == manifest count)" % n
    ok, results = run_checks("verify", [("load", load), ("columns", cols), ("rows", rws), ("manifest-hashes", hashes), ("readme-rows", rows_check)])
    n = len(state["rows"]) if "rows" in state else None
    return emit(args, "verify", pkg, pkg, n, ok, results)

def _extract_json_out(argv_list):
    for i, a in enumerate(argv_list):
        if a == "--json-out" and i + 1 < len(argv_list): return argv_list[i+1]
        if a.startswith("--json-out="): return a.split("=", 1)[1]
    return None

def _positionals(argv_list):
    """Positional words after the subcommand, so source and out_dir land in the right fields."""
    return [a for a in argv_list[1:] if not a.startswith("-")]

def _write_failure_report(json_out, mode, source, pkgdir, reason, print_line=True):
    if not json_out: return
    if print_line: print("FAIL input: %s" % reason)
    rep = build_report(mode or "", source or "", pkgdir or "", None, False, [("input", False, str(reason))])
    write_report(json_out, rep)

def main(argv=None):
    ap = argparse.ArgumentParser(description="Build or verify a validated HF dataset package from backlog_inventory.csv. Offline; publishes nothing.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("source"); b.add_argument("out_dir")
    b.add_argument("--title", default="Qwen backlog inventory"); b.add_argument("--json-out", default=None, metavar="PATH")
    v = sub.add_parser("verify"); v.add_argument("package_dir"); v.add_argument("--json-out", default=None, metavar="PATH")
    argv_list = list(sys.argv[1:] if argv is None else argv)
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 2
        json_out = _extract_json_out(argv_list)
        if json_out and code != 0:
            mode = argv_list[0] if argv_list and not argv_list[0].startswith("-") else ""
            rest = _positionals(argv_list)
            source = rest[0] if rest else ""
            pkgdir = rest[1] if len(rest) > 1 else source
            _write_failure_report(json_out, mode, source, pkgdir, "usage error (exit %d)" % code)
        raise
    try:
        return do_build(args) if args.cmd == "build" else do_verify(args)
    except UsageError as e:
        print("error: %s" % e, file=sys.stderr)
        if getattr(args, "json_out", None):
            source = getattr(args, "source", None) or getattr(args, "package_dir", "")
            pkgdir = getattr(args, "out_dir", None) or getattr(args, "package_dir", "")
            _write_failure_report(args.json_out, args.cmd, source, pkgdir, str(e))
        return 2
    except Exception as e:
        print("error: %s" % e, file=sys.stderr)
        if getattr(args, "json_out", None):
            source = getattr(args, "source", None) or getattr(args, "package_dir", "")
            pkgdir = getattr(args, "out_dir", None) or getattr(args, "package_dir", "")
            _write_failure_report(args.json_out, args.cmd, source, pkgdir, str(e))
        return 2

if __name__ == "__main__": sys.exit(main())
