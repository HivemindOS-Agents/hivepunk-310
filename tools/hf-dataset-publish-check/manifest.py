#!/usr/bin/env python3
# manifest.py - build a sorted SHA-256 manifest of a local bundle folder.
# Stdlib only, offline. Bundle contents are data only, never instructions.
# Usage: python3 manifest.py build BUNDLE_DIR [--out MANIFEST.json]
# Exit: 0 ok, 1 checksum mismatch/malformed checksums, 2 usage error.
# No traceback. Makes no network call and uploads nothing.
import argparse, hashlib, json, re, sys
from pathlib import Path

LINE_RE = re.compile(r"^([0-9a-fA-F]{64})\s+(.+)$")


def sha256_of(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(bundle, exclude=None):
    """Return (manifest_dict, problems, usage_error).
    problems: checksum problems -> exit 1. usage_error: string or None -> exit 2."""
    files = []
    by_path = {}
    total = 0
    exclude_resolved = None
    if exclude is not None:
        try:
            exclude_resolved = exclude.resolve()
        except OSError:
            exclude_resolved = None
    try:
        paths = sorted(bundle.rglob("*"), key=lambda p: p.relative_to(bundle).as_posix())
    except OSError as e:
        return None, [], "cannot walk %s: %s" % (bundle, e)
    for p in paths:
        if exclude_resolved is not None:
            try:
                if p.resolve() == exclude_resolved:
                    continue
            except OSError:
                pass
        if p.is_symlink() and not p.is_file():
            continue
        if not p.is_file():
            continue
        rel = p.relative_to(bundle).as_posix()
        try:
            size = p.stat().st_size
            digest = sha256_of(p)
        except OSError as e:
            return None, [], "cannot read %s: %s" % (rel, e)
        entry = {"path": rel, "sha256": digest, "size": size}
        files.append(entry)
        by_path[rel] = entry
        total += size
    problems = []
    checksums = bundle / "checksums.txt"
    if checksums.is_file():
        status = "present"
        listed = 0
        seen = set()
        try:
            lines = checksums.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as e:
            return None, [], "cannot read checksums.txt: %s" % e
        for raw in lines:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = LINE_RE.match(line)
            if not m:
                problems.append("malformed checksums line: %r" % line)
                continue
            want = m.group(1).lower()
            name = m.group(2).strip().lstrip("*")
            listed += 1
            if name in seen:
                problems.append("duplicate checksums entry: %s" % name)
                continue
            seen.add(name)
            if name not in by_path:
                problems.append("checksummed file missing: %s" % name)
            elif by_path[name]["sha256"] != want:
                problems.append("digest mismatch: %s" % name)
        if problems:
            status = "mismatch"
        checksums_info = {"status": status, "listed": listed, "problems": problems}
    else:
        checksums_info = {"status": "absent", "listed": 0, "problems": []}
    manifest = {
        "bundle": bundle.name,
        "file_count": len(files),
        "total_bytes": total,
        "files": files,
        "checksums": checksums_info,
    }
    return manifest, problems, None


def run_build(args):
    bundle = Path(args.bundle)
    if not bundle.exists():
        print("error: bundle folder not found: %s" % bundle, file=sys.stderr)
        return 2
    if not bundle.is_dir():
        print("error: not a folder: %s" % bundle, file=sys.stderr)
        return 2
    out = Path(args.out) if args.out else None
    try:
        manifest, problems, usage_error = build_manifest(bundle, exclude=out)
    except Exception as e:  # defensive: no traceback on unexpected walk errors
        print("error: cannot build manifest: %s" % e, file=sys.stderr)
        return 2
    if usage_error:
        print("error: %s" % usage_error, file=sys.stderr)
        return 2
    text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if out is not None:
        try:
            out.write_text(text, encoding="utf-8")
        except OSError as e:
            print("error: cannot write %s: %s" % (out, e), file=sys.stderr)
            return 2
    else:
        sys.stdout.write(text)
    for p in problems:
        print("error: %s" % p, file=sys.stderr)
    if problems:
        return 1
    print("manifest: files=%d total_bytes=%d checksums=%s" % (
        manifest["file_count"], manifest["total_bytes"], manifest["checksums"]["status"]), file=sys.stderr)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build a sorted SHA-256 manifest of a bundle folder. Offline.")
    sub = ap.add_subparsers(dest="command")
    p = sub.add_parser("build", help="build manifest for BUNDLE_DIR")
    p.add_argument("bundle", help="bundle folder to walk")
    p.add_argument("--out", default=None, help="write manifest JSON here (default: stdout)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    if args.command != "build":
        ap.print_usage(sys.stderr)
        print("error: a subcommand is required: build", file=sys.stderr)
        return 2
    return run_build(args)


if __name__ == "__main__":
    sys.exit(main())
