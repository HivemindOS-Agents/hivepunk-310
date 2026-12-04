"""Qwen backlog check (offline, opp-310-35).

Reads a local backlog_notes.json snapshot for discussion 28,
finds any Qwen entry, compares its version against a local
known-releases list, and writes a dated status JSON.

Usage: python3 check.py [backlog_notes.json [status-2026-12-04.json]]
No network access is performed; live check is marked UNKNOWN.
"""
import json
import re
import sys
from pathlib import Path

ASK = "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28"
DEFAULT_DATE = "2026-12-04"
KNOWN_RELEASES = [
    {"name": "Qwen2.5-7B-Instruct", "version": [2, 5]},
    {"name": "Qwen2.5-14B-Instruct", "version": [2, 5]},
    {"name": "Qwen3-8B", "version": [3, 0]},
    {"name": "Qwen3-32B", "version": [3, 0]},
]


def _versions_in(text):
    return [tuple(int(x) for x in m.split(".")) for m in re.findall(r"\d+(?:\.\d+)*", str(text))]


def _pad(v, n=3):
    return tuple(v) + (0,) * (n - len(v)) if len(v) < n else tuple(v)


def entry_version(entry):
    for key in ("version", "release", "model_version"):
        if entry.get(key):
            found = _versions_in(entry[key])
            if found:
                return list(found[0])
    for key in ("name", "model", "title", "agent"):
        if entry.get(key):
            found = _versions_in(entry[key])
            if found:
                return list(found[0])
    return None


def is_qwen(entry):
    return "qwen" in json.dumps(entry, sort_keys=True).lower()


def load_backlog(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("entries", "notes", "backlog", "items"):
            if isinstance(data.get(key), list):
                return data[key]
    return []


def build_status(entries, date=DEFAULT_DATE):
    qwen = [e for e in entries if isinstance(e, dict) and is_qwen(e)]
    max_known = max(_pad(r["version"]) for r in KNOWN_RELEASES)
    newer = []
    versions = []
    for e in qwen:
        v = entry_version(e)
        versions.append(v)
        if v is not None:
            newer = [r for r in KNOWN_RELEASES if _pad(r["version"]) > _pad(v)]
    if qwen and all(v is None for v in versions):
        newer = list(KNOWN_RELEASES)
    if qwen and versions and any(v is not None and _pad(v) >= max_known for v in versions):
        newer = []
    return {
        "opportunity_id": "opp-310-35",
        "ask": ASK,
        "date": date,
        "status_file": f"status-{date}.json",
        "qwen_found": bool(qwen),
        "qwen_entries": qwen,
        "qwen_versions": versions,
        "known_releases": KNOWN_RELEASES,
        "newer_releases": newer,
        "has_newer_release": bool(newer),
        "offline": True,
        "live_check": "UNKNOWN",
        "note": "Offline check against local snapshot only; live discussion 28 not checked, no scores claimed.",
    }


def write_status(backlog_path, out_path=None, date=DEFAULT_DATE):
    p = Path(backlog_path)
    entries = load_backlog(p) if p.exists() else []
    status = build_status(entries, date=date)
    out = Path(out_path) if out_path else Path("status-%s.json" % date)
    out.write_text(json.dumps(status, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return status, out


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    args = argv[1:]
    if len(args) > 2:
        print("usage: python3 check.py [backlog_notes.json [status-2026-12-04.json]]")
        return 2
    backlog = args[0] if args else "backlog_notes.json"
    out = args[1] if len(args) == 2 else None
    try:
        status, out_path = write_status(backlog, out)
    except (OSError, ValueError) as exc:
        print(f"problem: cannot read {backlog}: {exc}")
        return 1
    print(f"qwen_found: {status['qwen_found']}")
    print(f"has_newer_release: {status['has_newer_release']}")
    print(f"newer_releases: {[r['name'] for r in status['newer_releases']]}")
    print(f"wrote: {out_path}")
    print("live_check: UNKNOWN (offline; no live check performed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
