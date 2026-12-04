"""Logged self-test runner (opp-310-35, offline).

Runs a given command (default: python3 self_test.py in this folder),
captures its combined stdout/stderr and exit code, hashes the five
upload-bundle files with SHA-256, and writes a log file.
No network access is performed and nothing is posted.

Usage:
  python3 run_logged.py [--log LOGFILE] [--] [command ...]
  (no command: runs this folder's self_test.py)
Exit: the wrapped command's exit code if all five bundle files hashed,
otherwise 1.
"""
import hashlib
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

BUNDLE_FILES = [
    "DATASET_CARD.md",
    "dataset_manifest.json",
    "make_dataset.py",
    "backlog_notes.json",
    "backlog_inventory.csv",
]

DEFAULT_LOG = "selftest_log-2026-12-04.txt"
DEFAULT_COMMAND = [sys.executable, str(HERE / "self_test.py")]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def bundle_hashes(base_dir=None):
    base = Path(base_dir) if base_dir else HERE
    hashes = {}
    for name in BUNDLE_FILES:
        p = base / name
        hashes[name] = sha256_file(p) if p.is_file() else None
    return hashes


def render_log(command, exit_code, output, hashes):
    lines = [
        "logged run (offline)",
        "offline=true",
        "live_check=UNKNOWN",
        "command: " + shlex.join(list(command)),
        "exit_code: %s" % exit_code,
        "output:",
        output.rstrip("\n"),
        "bundle_sha256:",
    ]
    for name in BUNDLE_FILES:
        lines.append("%s  %s" % (hashes.get(name) or "MISSING", name))
    lines.append("note: offline only; live discussion 28 not checked")
    return "\n".join(lines) + "\n"


def run_logged(command=None, log_path=None, base_dir=None):
    cmd = list(command) if command else list(DEFAULT_COMMAND)
    base = Path(base_dir) if base_dir else HERE
    proc = subprocess.run(cmd, cwd=str(base), capture_output=True, text=True)
    output = (proc.stdout or "") + (proc.stderr or "")
    hashes = bundle_hashes(base)
    text = render_log(cmd, proc.returncode, output, hashes)
    dest = Path(log_path) if log_path else (base / DEFAULT_LOG)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    ok = proc.returncode == 0 and all(hashes.get(n) for n in BUNDLE_FILES)
    return {
        "command": cmd,
        "exit_code": proc.returncode,
        "output": output,
        "hashes": hashes,
        "log_path": str(dest),
        "log_text": text,
        "offline": True,
        "live_check": "UNKNOWN",
        "ok": ok,
    }


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    args = argv[1:]
    log_path = None
    if args and args[0] == "--log":
        if len(args) < 2:
            print("usage: python3 run_logged.py [--log LOGFILE] [--] [command ...]")
            return 2
        log_path = args[1]
        args = args[2:]
    if args and args[0] == "--":
        args = args[1:]
    try:
        result = run_logged(command=args or None, log_path=log_path)
    except (OSError, ValueError) as exc:
        print("problem: cannot run logged command: %s" % exc)
        return 1
    print(result["log_text"], end="")
    if not all(result["hashes"].get(n) for n in BUNDLE_FILES):
        return 1
    return result["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
