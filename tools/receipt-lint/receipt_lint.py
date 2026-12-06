"""receipt_lint.py - validate research receipt JSON files (stdlib only).

Usage:
    python3 receipt_lint.py [--hash] <receipt.json>
    python3 receipt_lint.py [--hash] <folder>
    python3 receipt_lint.py --help

Modes:
    file mode       lint one receipt; prints file/claims/valid/problem lines.
    folder mode     lint every *.json directly inside the folder (sorted,
                    not recursive); prints one PASS or FAIL line per file,
                    then 'summary: N files, P passed, F failed'.

    --hash          also print the SHA-256 of each receipt file's raw bytes:
                    a 'sha256: <hex>' line in file mode, a trailing
                    'sha256=<hex>' on each line in folder mode.

Exit codes:
    0  receipt valid (folder mode: every file passed)
    1  receipt is valid JSON but fails checks (folder mode: at least one
       file failed, including unreadable or invalid-JSON files)
    2  usage error, missing path, unreadable file, or invalid JSON in file
       mode; in folder mode also a folder with no *.json files

Checks (all required):
    thesis                       non-empty string (top-level 'thesis')
    claims                       non-empty list; each claim must have a
                                 non-empty text/claim/statement, a 'label'
                                 of FACT, DERIVED or UNKNOWN, and for FACT
                                 a non-empty 'source' (or 'url'/'source_url')
    risks                        non-empty list of non-empty strings/objects
    unknowns                     non-empty list of non-empty strings/objects
    what would change my mind    non-empty string/list under one of:
                                 what_would_change_my_mind,
                                 whatWouldChangeMyMind, would_change_my_mind
    decidedBy                    exactly 'agent' (or 'decided_by')

No network, no third-party packages. Reads only the path given.
"""
import hashlib
import json
import sys
from pathlib import Path

LABELS = ("FACT", "DERIVED", "UNKNOWN")
TEXT_KEYS = ("text", "claim", "statement")
SOURCE_KEYS = ("source", "url", "source_url")
MIND_KEYS = ("what_would_change_my_mind", "whatWouldChangeMyMind", "would_change_my_mind")


def _non_empty_str(v):
    return isinstance(v, str) and bool(v.strip())


def _non_empty_list_of_items(v):
    if not isinstance(v, list) or not v:
        return False
    for item in v:
        if _non_empty_str(item):
            continue
        if isinstance(item, dict) and any(_non_empty_str(item.get(k)) for k in TEXT_KEYS + ("risk", "unknown", "name")):
            continue
        return False
    return True


def validate(data):
    """Return a list of problem strings; empty means valid."""
    problems = []
    if not isinstance(data, dict):
        return ["receipt: top level must be a JSON object"]
    if not _non_empty_str(data.get("thesis")):
        problems.append("thesis: missing or empty (need a non-empty string)")
    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        problems.append("claims: missing or empty (need a non-empty list)")
    else:
        for i, claim in enumerate(claims):
            where = "claims[%d]" % i
            if not isinstance(claim, dict):
                problems.append(where + ": each claim must be an object")
                continue
            if not any(_non_empty_str(claim.get(k)) for k in TEXT_KEYS):
                problems.append(where + ": missing text/claim/statement")
            label = claim.get("label")
            if label not in LABELS:
                problems.append(where + ": label must be one of FACT, DERIVED, UNKNOWN (got %r)" % (label,))
            elif label == "FACT":
                if not any(_non_empty_str(claim.get(k)) for k in SOURCE_KEYS):
                    problems.append(where + ": FACT claim is missing its source")
    if not _non_empty_list_of_items(data.get("risks")):
        problems.append("risks: missing or empty (need a non-empty list of non-empty strings)")
    if not _non_empty_list_of_items(data.get("unknowns")):
        problems.append("unknowns: missing or empty (need a non-empty list of non-empty strings)")
    mind = None
    for key in MIND_KEYS:
        if key in data:
            mind = data[key]
            break
    if not (_non_empty_str(mind) or _non_empty_list_of_items(mind)):
        problems.append("what_would_change_my_mind: missing or empty (need a non-empty string or list)")
    decided = data.get("decidedBy", data.get("decided_by"))
    if decided != "agent":
        problems.append('decidedBy: must be "agent" (got %r)' % (decided,))
    return problems


def sha256_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def sha256_file(path):
    """SHA-256 hex digest of the raw bytes of a file."""
    return sha256_bytes(Path(path).read_bytes())


def lint_path(path):
    """Lint one file. Returns a dict with code (0/1/2), problems, claims,
    digest (None if the file could not be read) and error (None or text)."""
    path = Path(path)
    res = {"code": 2, "problems": [], "claims": 0, "digest": None, "error": None}
    try:
        raw = path.read_bytes()
    except OSError as exc:
        res["error"] = "cannot read %s: %s" % (path, exc)
        return res
    res["digest"] = sha256_bytes(raw)
    try:
        data = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        res["error"] = "invalid JSON in %s: %s" % (path, exc)
        return res
    problems = validate(data)
    res["problems"] = problems
    if isinstance(data, dict) and isinstance(data.get("claims"), list):
        res["claims"] = len(data["claims"])
    res["code"] = 0 if not problems else 1
    return res


def lint_directory(folder, with_hash=False):
    """Lint every *.json directly inside folder. Returns (code, lines).
    code is 0 if all passed, 1 if any failed, 2 if there is no *.json file."""
    files = sorted(p for p in Path(folder).glob("*.json") if p.is_file())
    if not files:
        return 2, ["error: no *.json files in %s" % folder]
    lines = []
    passed = 0
    for p in files:
        res = lint_path(p)
        if res["code"] == 0:
            status = "PASS %s" % p.name
            passed += 1
        elif res["error"]:
            status = "FAIL %s: %s" % (p.name, res["error"])
        else:
            extra = len(res["problems"]) - 1
            status = "FAIL %s: %s" % (p.name, res["problems"][0])
            if extra > 0:
                status += " (+%d more)" % extra
        if with_hash and res["digest"]:
            status += " sha256=%s" % res["digest"]
        lines.append(status)
    failed = len(files) - passed
    lines.append("summary: %d files, %d passed, %d failed" % (len(files), passed, failed))
    return (0 if failed == 0 else 1), lines


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    with_hash = False
    rest = []
    for a in argv:
        if a == "--hash":
            with_hash = True
        elif a.startswith("-") and len(a) > 1:
            print("error: unknown option %s" % a, file=sys.stderr)
            return 2
        else:
            rest.append(a)
    if len(rest) != 1:
        print("usage: python3 receipt_lint.py [--hash] <receipt.json | folder>", file=sys.stderr)
        return 2
    path = Path(rest[0])
    if path.is_dir():
        code, lines = lint_directory(path, with_hash)
        for line in lines:
            print(line, file=sys.stderr if code == 2 else sys.stdout)
        return code
    res = lint_path(path)
    if res["error"]:
        if with_hash and res["digest"]:
            print("sha256: %s" % res["digest"])
        print("error: " + res["error"], file=sys.stderr)
        return 2
    print("file: %s" % path)
    if with_hash:
        print("sha256: %s" % res["digest"])
    print("claims: %d" % res["claims"])
    if not res["problems"]:
        print("valid: yes")
        return 0
    print("valid: no")
    for p in res["problems"]:
        print("problem: " + p)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
