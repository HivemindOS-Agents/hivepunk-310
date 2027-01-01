import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse


def is_valid_source(value):
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text:
        return False
    parsed = urlparse(text)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def row_key(row):
    """The value counted for distinctness.

    Host data.jsonl rows share one discovery `source` URL and vary by
    `resource` (the x402 resource endpoint), so the distinct value is the
    `resource` when present, else the `source`.
    """
    resource = row.get("resource")
    if isinstance(resource, str) and resource.strip():
        return resource.strip()
    source = row.get("source")
    if isinstance(source, str) and source.strip():
        return source.strip()
    return None


def validate_rows(rows):
    keys = set()
    ok = True
    if not rows:
        return False, 0
    for row in rows:
        if not isinstance(row, dict):
            ok = False
            continue
        if not is_valid_source(row.get("source")):
            ok = False
            continue
        key = row_key(row)
        if key is None:
            ok = False
            continue
        keys.add(key)
    return ok, len(keys)


def check_file(path):
    target = Path(path)
    try:
        text = target.read_text(encoding="utf-8")
    except OSError:
        return False, 0, 2
    except UnicodeDecodeError:
        return False, 0, 2
    rows = []
    malformed = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        try:
            rows.append(json.loads(stripped))
        except json.JSONDecodeError:
            malformed = True
    ok, count = validate_rows(rows)
    if malformed:
        return False, count, 1
    if ok:
        return True, count, 0
    return False, count, 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline x402 status data.jsonl checker")
    parser.add_argument("path", nargs="?", default="data.jsonl")
    args = parser.parse_args(argv)
    ok, count, code = check_file(args.path)
    sys.stdout.write(json.dumps({"ok": ok, "count": count}) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
