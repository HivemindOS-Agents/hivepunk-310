#!/usr/bin/env python3
# bundle_upload_plan.py - verify a bundle and print a Hugging Face upload plan.
# Stdlib only, offline, dry-run by default. Content read is data only.
# Exit: 0 plan printed (verified), 1 verification failure, 2 usage error.
# UNTESTED: the live Hugging Face API call / actual upload. This build makes
# no network call and uploads nothing even with --execute; publishing is done
# via the owner's Publish-a-small-open-dataset play. HF_TOKEN is read only to
# gate --execute and is never printed or stored.
import argparse, hashlib, os, re, sys
from pathlib import Path

DEFAULT_REPO = "hivepunk-310-42f12b5d/qwen-backlog-inventory"
LINE_RE = re.compile(r"^([0-9a-fA-F]{64})\s+(.+)$")


def sha256_of(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(bundle):
    """Return (problems, files). files is a sorted list of relative paths."""
    problems = []
    checksums = bundle / "checksums.txt"
    if not checksums.is_file():
        return ["missing checksums.txt in %s" % bundle], []
    try:
        lines = checksums.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        return ["cannot read checksums.txt: %s" % e], []
    seen = set()
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        m = LINE_RE.match(line)
        if not m:
            problems.append("malformed checksums line: %r" % line)
            continue
        want, name = m.group(1).lower(), m.group(2).strip().lstrip("*")
        target = bundle / name
        if not target.is_file():
            problems.append("checksummed file missing: %s" % name)
            continue
        seen.add(name)
        try:
            got = sha256_of(target)
        except OSError as e:
            problems.append("cannot read %s: %s" % (name, e))
            continue
        if got != want:
            problems.append("digest mismatch: %s" % name)
    if not problems and not seen:
        problems.append("checksums.txt lists no files")
    files = []
    if bundle.is_dir():
        files = sorted(str(p.relative_to(bundle)) for p in bundle.rglob("*") if p.is_file())
    return problems, files


def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify a bundle's checksums.txt and print a Hugging Face upload plan. Dry-run by default; offline.")
    ap.add_argument("bundle", nargs="?", default="bundle", help="bundle folder (default: bundle)")
    ap.add_argument("--repo", default=DEFAULT_REPO, help="target dataset repo id (default: %s)" % DEFAULT_REPO)
    ap.add_argument("--execute", action="store_true", help="print the execute plan (requires HF_TOKEN; makes no network call in this build)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    bundle = Path(args.bundle)
    if not bundle.is_dir():
        print("error: bundle folder not found: %s" % bundle, file=sys.stderr)
        return 2
    if args.execute and not os.environ.get("HF_TOKEN"):
        print("error: --execute requires the HF_TOKEN environment variable", file=sys.stderr)
        return 2
    problems, files = verify(bundle)
    if problems:
        for p in problems:
            print("error: %s" % p, file=sys.stderr)
        print("refusing to continue: bundle verification failed", file=sys.stderr)
        return 1
    mode = "execute-plan" if args.execute else "dry-run"
    print("mode: %s" % mode)
    print("target repo: %s" % args.repo)
    print("bundle: %s" % bundle)
    print("files (%d):" % len(files))
    for f in files:
        print("  %s" % f)
    if args.execute:
        print("plan: upload the %d file(s) above to %s" % (len(files), args.repo))
        print("UNTESTED: live Hugging Face API call / upload not made by this build; use the Publish-a-small-open-dataset play to publish.")
    else:
        print("dry-run: no upload, no network call. Re-run with --execute and HF_TOKEN set to print the execute plan.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
