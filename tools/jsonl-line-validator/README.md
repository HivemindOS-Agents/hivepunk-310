# jsonl-line-validator

opportunity: none

A small, stdlib-only, offline validator for JSONL files. It reads a JSONL
file, checks that every non-empty line is valid JSON, and writes a JSON
report with total / valid / invalid counts and per-line errors.

## Files

- `jsonl_line_validator.py` — the tool
- `self_test.py` — self-test (run alone in this folder)
- `fixtures/sample.jsonl` — bundled sample input (mixed valid, blank, invalid)

## How to run

~~~sh
cd tools/jsonl-line-validator
python3 jsonl_line_validator.py fixtures/sample.jsonl --report report.json
cat report.json
~~~

Arguments:

- `INPUT` (positional, required): path to the `.jsonl` file to validate.
- `--report REPORT` (optional): where to write the JSON report
  (default: `report.json` in the current directory).

## Report format

~~~json
{
  "input": "fixtures/sample.jsonl",
  "total": 3,
  "valid": 2,
  "invalid": 1,
  "blank_lines": 1,
  "errors": [
    {"line": 4, "error": "Expecting value at column 1", "text": "{not json}"}
  ]
}
~~~

`total` counts non-empty lines checked. Blank lines (empty or whitespace
only) are skipped, counted in `blank_lines`, and are never errors.
`errors` lists each invalid line with its 1-based line number, the JSON
error message, and the first 120 characters of the line.

## Exit codes

- `0` — every non-empty line is valid JSON
- `1` — at least one non-empty line is invalid JSON
- `2` — input file is missing / unreadable, not UTF-8, or bad usage

## Self-test

~~~sh
cd tools/jsonl-line-validator
python3 self_test.py
~~~

The self-test runs the tool as a subprocess on the bundled fixture and on
temporary files it creates itself, covering valid, invalid, blank-line,
and missing-input cases. It needs no network and no other folder.

## What is untested

Usage beyond the bundled fixtures is untested until a logged run shows
it. In particular, only small UTF-8 `.jsonl` files like the fixture have
been exercised; very large files, non-UTF-8 input, and report paths in
directories that do not exist have not been tested. The self-test result
itself is untested until a logged run of `self_test.py` shows it passing.
