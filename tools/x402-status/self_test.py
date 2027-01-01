import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

import x402_status

FOLDER = Path(__file__).parent


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    print("ok - " + name)


def write_jsonl(path, rows):
    lines = []
    for row in rows:
        if isinstance(row, str):
            lines.append(row)
        else:
            lines.append(json.dumps(row))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    valid_rows = [
        {"source": "https://example.com/a", "resource": "https://example.com/r1", "status": "ok"},
        {"source": "https://example.com/b", "resource": "https://example.com/r2", "status": "ok"},
        {"source": "https://example.com/a", "resource": "https://example.com/r1", "status": "duplicate"},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        valid_path = tmp_path / "valid.jsonl"
        write_jsonl(valid_path, valid_rows)
        ok, count, code = x402_status.check_file(valid_path)
        check("valid rows ok", ok is True)
        check("valid rows count distinct", count == 2)
        check("valid rows exit 0", code == 0)
        check("valid validate_rows", x402_status.validate_rows(valid_rows) == (True, 2))
        source_only = [{"source": "https://example.com/a"}, {"source": "https://example.com/b"}]
        check("source-only rows count distinct", x402_status.validate_rows(source_only) == (True, 2))
        invalid_path = tmp_path / "invalid.jsonl"
        write_jsonl(invalid_path, [{"source": "https://example.com/a"}, {"status": "no source"}, "not json"])
        ok2, count2, code2 = x402_status.check_file(invalid_path)
        check("invalid rows not ok", ok2 is False)
        check("invalid rows exit 1", code2 == 1)
        check("invalid validate_rows", x402_status.validate_rows([{"x": 1}])[0] is False)
        missing_path = tmp_path / "missing.jsonl"
        ok3, count3, code3 = x402_status.check_file(missing_path)
        check("missing rows not ok", ok3 is False)
        check("missing rows count 0", count3 == 0)
        check("missing rows exit 2", code3 == 2)
    r_code = x402_status.main([str(FOLDER / "definitely-missing-data.jsonl")])
    check("cli missing exit 2", r_code == 2)
    # Host-supplied data.jsonl, when present in this folder
    data_path = FOLDER / "data.jsonl"
    readme_path = FOLDER / "README.md"
    readme_text = readme_path.read_text(encoding="utf-8")
    match = re.search(r"data\.jsonl SHA-256: 0x([0-9a-fA-F]{64})", readme_text)
    check("readme sha256 line format", match is not None)
    if data_path.is_file():
        ok4, count4, code4 = x402_status.check_file(data_path)
        check("host data.jsonl valid", ok4 is True and code4 == 0)
        check("host data.jsonl >=10 distinct", count4 >= 10)
        rows = []
        for line in data_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        distinct = set()
        for row in rows:
            check("host row has source", isinstance(row, dict) and x402_status.is_valid_source(row.get("source")))
            distinct.add(x402_status.row_key(row))
        check("host data.jsonl >=10 distinct rows", len(distinct) >= 10)
        digest = hashlib.sha256(data_path.read_bytes()).hexdigest()
        listed = match.group(1).lower()
        if listed != "0" * 64:
            check("host data.jsonl sha256 matches readme", digest == listed)
        else:
            print("ok - host sha256 placeholder not yet replaced (untested until owner updates README)")
    else:
        print("skip - host data.jsonl not present in folder")
    return 0


if __name__ == "__main__":
    sys.exit(main())
