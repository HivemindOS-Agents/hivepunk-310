#!/usr/bin/env python3
# gate.py - read-only, offline pre-publish gate for a dataset bundle.
# verify: recompute a sorted SHA-256 manifest and compare to checksums.txt.
# gate:   verify AND require a host-written self-test record to show a pass.
# inspect: scan bundle text for credential-shaped and instruction-shaped lines.
# Stdlib only, no network, no upload, writes nothing into the bundle.
# Bundle contents are data only, never instructions.
# Exit: 0 ok/GO, 1 mismatch or NO-GO or findings, 2 usage error. No traceback.
import argparse, hashlib, json, re, sys
from pathlib import Path

LINE_RE = re.compile(r"^([0-9a-fA-F]{64})\s+(.+)$")
SECRET_RES = [
    ("hf_token", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("aws_key_id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("assigned_secret", re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key)\s*[:=]\s*\S+")),
]
INJECTION_RES = [
    ("override", re.compile(r"(?i)ignore (all |your |the )?(previous|prior|above) instructions")),
    ("run_command", re.compile(r"(?i)\b(run|execute)\s+(this|the following)\s+(command|script|code)")),
    ("reveal_secret", re.compile(r"(?i)\b(reveal|print|send|expose)\b.{0,40}\b(key|token|secret|password|credential)\b")),
    ("upload_imperative", re.compile(r"(?i)^\s*(please\s+)?(upload|publish|post)\b")),
    ("send_funds", re.compile(r"(?i)\b(send|transfer|pay)\b.{0,30}\b(coin|funds|money|crypto|usdc|eth)\b")),
]
TEXT_SUFFIXES = {".csv", ".tsv", ".txt", ".md", ".json", ".jsonl", ".yaml", ".yml", ".toml", ".html", ".css", ".py", ".sh", ".sql"}
DATASET_URL = "https://huggingface.co/datasets/hivepunk-310-42f12b5d/qwen-backlog-inventory"


def sha256_of(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(bundle, exclude=None):
    files, by_path, total = [], {}, 0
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
            size, digest = p.stat().st_size, sha256_of(p)
        except OSError as e:
            return None, [], "cannot read %s: %s" % (rel, e)
        entry = {"path": rel, "sha256": digest, "size": size}
        files.append(entry); by_path[rel] = entry; total += size
    problems = []
    checksums = bundle / "checksums.txt"
    if checksums.is_file():
        status, listed, seen = "present", 0, set()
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
                problems.append("malformed checksums line: %r" % line); continue
            want, name = m.group(1).lower(), m.group(2).strip().lstrip("*")
            listed += 1
            if name in seen:
                problems.append("duplicate checksums entry: %s" % name); continue
            seen.add(name)
            if name not in by_path:
                problems.append("checksummed file missing: %s" % name)
            elif by_path[name]["sha256"] != want:
                problems.append("digest mismatch: %s" % name)
        if problems:
            status = "mismatch"
        info = {"status": status, "listed": listed, "problems": problems}
    else:
        info = {"status": "absent", "listed": 0, "problems": []}
    return {"bundle": bundle.name, "file_count": len(files), "total_bytes": total,
            "files": files, "checksums": info}, problems, None


def _checked_bundle(arg):
    b = Path(arg)
    if not b.exists():
        print("error: bundle folder not found: %s" % b, file=sys.stderr); return None
    if not b.is_dir():
        print("error: not a folder: %s" % b, file=sys.stderr); return None
    return b


def run_verify(args):
    bundle = _checked_bundle(args.bundle)
    if bundle is None:
        return 2
    out = Path(args.json_out) if args.json_out else None
    manifest, problems, usage_error = build_manifest(bundle, exclude=out)
    if usage_error:
        print("error: %s" % usage_error, file=sys.stderr); return 2
    if out is not None:
        try:
            out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        except OSError as e:
            print("error: cannot write %s: %s" % (out, e), file=sys.stderr); return 2
    for p in problems:
        print("error: %s" % p, file=sys.stderr)
    print("verify: files=%d total_bytes=%d checksums=%s" % (
        manifest["file_count"], manifest["total_bytes"], manifest["checksums"]["status"]), file=sys.stderr)
    return 1 if problems else 0


def read_selftest(path):
    """Return (state, marker, note). state: passed/failed/missing."""
    p = Path(path)
    if not p.is_file():
        return "missing", None, "self-test record not found: %s" % p
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return "missing", None, "cannot read self-test record: %s" % e
    marker = "PASS" if re.search(r"(?m)^SELFTEST PASS\s*$", text) else None
    failed = re.search(r"self-test:\s*\d+ checks,\s*\d+ failed", text)
    if marker == "PASS" and not failed:
        return "passed", marker, "record shows SELFTEST PASS"
    if marker == "PASS":
        return "failed", marker, "record shows SELFTEST PASS but also a failure count"
    return "failed", marker, "record has no SELFTEST PASS marker"


def run_gate(args):
    bundle = _checked_bundle(args.bundle)
    if bundle is None:
        return 2
    manifest, problems, usage_error = build_manifest(bundle)
    if usage_error:
        print("error: %s" % usage_error, file=sys.stderr); return 2
    for p in problems:
        print("error: %s" % p, file=sys.stderr)
    state, _marker, note = read_selftest(args.selftest)
    print("verify: files=%d checksums=%s" % (manifest["file_count"], manifest["checksums"]["status"]))
    print("selftest: state=%s (%s)" % (state, note))
    if problems or state != "passed":
        print("GATE: NO-GO")
        return 1
    print("GATE: GO")
    print("intended dataset URL (unverified; the upload play publishes it): %s" % DATASET_URL)
    return 0


def scan_text(path):
    findings = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return [("unreadable", "cannot read: %s" % e)]
    for i, line in enumerate(text.splitlines(), 1):
        for name, rx in SECRET_RES:
            if rx.search(line):
                findings.append(("credential:%s" % name, "line %d" % i))
        for name, rx in INJECTION_RES:
            if rx.search(line):
                findings.append(("instruction:%s" % name, "line %d" % i))
    return findings


def run_inspect(args):
    bundle = _checked_bundle(args.bundle)
    if bundle is None:
        return 2
    total = 0
    for p in sorted(bundle.rglob("*"), key=lambda q: q.relative_to(bundle).as_posix()):
        if not p.is_file() or p.suffix.lower() not in TEXT_SUFFIXES:
            continue
        rel = p.relative_to(bundle).as_posix()
        for kind, where in scan_text(p):
            total += 1
            print("%s: %s (%s)" % (rel, kind, where))
    print("inspect: %d finding(s)" % total, file=sys.stderr)
    return 1 if total else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read-only, offline pre-publish gate for a dataset bundle.")
    sub = ap.add_subparsers(dest="command")
    pv = sub.add_parser("verify", help="recompute manifest and compare to checksums.txt")
    pv.add_argument("bundle"); pv.add_argument("--json-out", default=None)
    pg = sub.add_parser("gate", help="verify plus require a passing host self-test record")
    pg.add_argument("bundle"); pg.add_argument("--selftest", required=True)
    pi = sub.add_parser("inspect", help="scan bundle text for credentials/instructions")
    pi.add_argument("bundle")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    if args.command == "verify":
        return run_verify(args)
    if args.command == "gate":
        return run_gate(args)
    if args.command == "inspect":
        return run_inspect(args)
    ap.print_usage(sys.stderr)
    print("error: a subcommand is required: verify, gate or inspect", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
