"""Offline publish gate for the qwen-backlog-check dataset bundle (opp-310-35).

Checks, offline and without any network access, that the five-file upload
bundle in this folder still hashes to the values committed in
selftest_log-2026-12-04.txt, that the committed log still records a
passing run (exit_code 0, SELFTEST PASS, offline=true, live_check=UNKNOWN),
that HF_UPLOAD_PACKET.json agrees with those same files and hashes, and
only then prints the paste-ready publish request fields for the separate
HivemindOS publish play.

This file uploads nothing, posts nothing, and contains no token,
credential or upload CLI text.

Usage:
    python3 publish_gate.py [folder]
Exit: 0 only when every gate check passes, 1 otherwise.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

ACCOUNT = "hivepunk-310-42f12b5d"
DATASET_TITLE = "qwen-backlog-check backlog inventory (opp-310-35)"
DATASET_URL_PREFIX = "https://huggingface.co/datasets/" + ACCOUNT + "/"
TOOL_PATH = "tools/qwen-backlog-check/"
LOG_NAME = "selftest_log-2026-12-04.txt"
PACKET_NAME = "HF_UPLOAD_PACKET.json"

BUNDLE_FILES = [
    "DATASET_CARD.md",
    "dataset_manifest.json",
    "make_dataset.py",
    "backlog_notes.json",
    "backlog_inventory.csv",
]

COMMITTED_HASHES = {
    "DATASET_CARD.md": "70e8d6e5b68e7347c4361c964beb4877ed8e5f634739774f3802184e9f93437e",
    "dataset_manifest.json": "8a7ea8af0cfc5f1ebf952a4febf1145f2a61b49d83ac1cfce4115e0337bd4d0e",
    "make_dataset.py": "bcafb441e36d571fbd74e72b544b988f0fbe600eaa4dca1bffbb946b6f42f3a2",
    "backlog_notes.json": "21e688f3039b5438d7599ccfd441bc317bbe1601bccd959a5d3f1db5a1c205c0",
    "backlog_inventory.csv": "3def7bd0d0cea895c3578158c9eb6c9800a1fbb0905a38ff4562704bba6b93a0",
}

REQUIRED_LOG_LINES = [
    "command: python3 self_test.py",
    "exit_code: 0",
    "SELFTEST PASS",
    "offline=true",
    "live_check=UNKNOWN",
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_log_hashes(text):
    """Return {filename: sha256} for 64-hex + name lines in a log."""
    found = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and len(parts[0]) == 64:
            try:
                int(parts[0], 16)
            except ValueError:
                continue
            found[parts[1]] = parts[0].lower()
    return found


def check_log(text):
    missing = [line for line in REQUIRED_LOG_LINES if line not in text]
    return {"ok": not missing, "missing": missing}


def verify_bundle(base_dir=None):
    base = Path(base_dir) if base_dir else HERE
    results = {}
    for name in BUNDLE_FILES:
        path = base / name
        expected = COMMITTED_HASHES[name]
        if not path.is_file():
            results[name] = {"status": "missing", "actual": None, "expected": expected}
            continue
        actual = sha256_file(path)
        results[name] = {
            "status": "match" if actual == expected else "mismatch",
            "actual": actual,
            "expected": expected,
        }
    ok = all(r["status"] == "match" for r in results.values())
    return {"ok": ok, "results": results}


def check_log_matches_bundle(base_dir=None):
    """The committed log's hash block must equal COMMITTED_HASHES."""
    base = Path(base_dir) if base_dir else HERE
    log_path = base / LOG_NAME
    if not log_path.is_file():
        return {"ok": False, "problems": [LOG_NAME + " missing"]}
    logged = parse_log_hashes(log_path.read_text(encoding="utf-8"))
    problems = [name for name in BUNDLE_FILES if logged.get(name) != COMMITTED_HASHES[name]]
    return {"ok": not problems, "problems": problems}


def check_packet(base_dir=None):
    """HF_UPLOAD_PACKET.json must agree with the committed bundle list."""
    base = Path(base_dir) if base_dir else HERE
    path = base / PACKET_NAME
    if not path.is_file():
        return {"ok": False, "problems": [PACKET_NAME + " missing"]}
    try:
        packet = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return {"ok": False, "problems": ["packet is not valid JSON: %s" % exc]}
    problems = []
    if packet.get("account") != ACCOUNT:
        problems.append("packet account differs from " + ACCOUNT)
    if packet.get("url_prefix") != DATASET_URL_PREFIX:
        problems.append("packet url_prefix differs from the account prefix")
    if packet.get("visibility") != "public":
        problems.append("packet visibility is not public")
    if packet.get("offline") is not True:
        problems.append("packet does not state offline=true")
    if packet.get("live_check") != "UNKNOWN":
        problems.append("packet does not state live_check=UNKNOWN")
    if packet.get("producing_tool_path") != TOOL_PATH:
        problems.append("packet producing_tool_path differs from " + TOOL_PATH)
    files = packet.get("files")
    if not isinstance(files, list):
        problems.append("packet files is not a list")
    else:
        names = sorted(f.get("name") for f in files if isinstance(f, dict))
        if names != sorted(BUNDLE_FILES):
            problems.append("packet file list differs from the five bundle files")
        for f in files:
            if not isinstance(f, dict):
                continue
            name = f.get("name")
            if name in COMMITTED_HASHES and f.get("sha256") != COMMITTED_HASHES[name]:
                problems.append("packet hash differs for " + str(name))
    return {"ok": not problems, "problems": problems}


def gate(base_dir=None):
    base = Path(base_dir) if base_dir else HERE
    bundle = verify_bundle(base)
    log_path = base / LOG_NAME
    log_text = log_path.read_text(encoding="utf-8") if log_path.is_file() else ""
    log_lines = check_log(log_text)
    log_hashes = check_log_matches_bundle(base)
    packet = check_packet(base)
    ok = bundle["ok"] and log_lines["ok"] and log_hashes["ok"] and packet["ok"]
    return {
        "ok": ok,
        "bundle": bundle,
        "log_lines": log_lines,
        "log_hashes": log_hashes,
        "packet": packet,
        "offline": True,
        "live_check": "UNKNOWN",
    }


def publish_request():
    lines = [
        "Publish request (for the separate HivemindOS publish play)",
        "offline=true",
        "live_check=UNKNOWN",
        "account: " + ACCOUNT,
        "dataset title: " + DATASET_TITLE,
        "dataset url prefix: " + DATASET_URL_PREFIX,
        "producing tool: " + TOOL_PATH + " (verified by python3 self_test.py printing SELFTEST PASS)",
        "files to include (%d):" % len(BUNDLE_FILES),
    ]
    for name in BUNDLE_FILES:
        lines.append("  - " + name)
    lines += [
        "card must link: the live dataset url and the producing tool " + TOOL_PATH,
        "card must state: offline=true and live_check=UNKNOWN; no live scores claimed",
        "card should link the committed run record: " + TOOL_PATH + LOG_NAME,
        "re-publishing with the same title updates the dataset in place",
        "this tool performs no upload and holds no token or credential",
    ]
    return "\n".join(lines) + "\n"


def render_gate(result):
    lines = ["publish gate (offline)", "offline=true", "live_check=UNKNOWN"]
    for name in BUNDLE_FILES:
        r = result["bundle"]["results"][name]
        lines.append("%-8s %s" % (r["status"], name))
    lines.append("log lines present: %s" % result["log_lines"]["ok"])
    lines.append("log hashes match committed list: %s" % result["log_hashes"]["ok"])
    lines.append("upload packet agrees with bundle: %s" % result["packet"]["ok"])
    for line in result["log_lines"].get("missing", []):
        lines.append("missing log line: %s" % line)
    for name in result["log_hashes"].get("problems", []):
        lines.append("log hash differs for: %s" % name)
    for problem in result["packet"].get("problems", []):
        lines.append("packet problem: %s" % problem)
    lines.append("gate_ok: %s" % result["ok"])
    lines.append("note: offline only; nothing uploaded, live discussion 28 not checked")
    return "\n".join(lines) + "\n"


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    args = argv[1:]
    if len(args) > 1:
        print("usage: python3 publish_gate.py [folder]")
        return 2
    base = args[0] if args else str(HERE)
    try:
        result = gate(base)
    except (OSError, ValueError) as exc:
        print("problem: cannot run publish gate in %s: %s" % (base, exc))
        return 1
    print(render_gate(result), end="")
    if not result["ok"]:
        return 1
    print(publish_request(), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
