# line-count-check

opportunity: none

Counts lines in a file and writes a JSON result. Python standard library only.

## Counting rule

- Empty file: 0 lines.
- Each newline-terminated line counts as 1.
- A final partial line (no trailing newline) counts as 1.
- Lines are counted on the `\n` byte in the raw file contents.

## Trailing-newline flag (new)

A non-empty file that does not end with a newline is flagged with
the clear named message on stderr:

~~~
MISSING_TRAILING_NEWLINE
~~~

The flag does not change the JSON result or the exit code. An empty
file or a file ending in `\n` produces no flag.

## Usage

~~~sh
python3 line_count_check.py --input input.txt --out result.json
~~~

Example output in `result.json` for a readable file:

~~~json
{"ok": true, "lines": 3}
~~~

For a missing or unreadable input, output is:

~~~json
{"ok": false, "lines": 0}
~~~

## Exit codes

- `0`: input was readable and the result JSON was written.
- `2`: input was missing/unreadable, or the output could not be written.

## Self-test

~~~sh
python3 self_test.py
~~~

The self-test creates temporary files, calls the tool in-process
(`line_count_check.main`), and checks the earlier cases verbatim:
multi-line, empty, final-partial-line, single-partial-line, and
missing-file, each with its original input and expected result.
It runs folder-alone from any cwd via `Path(__file__)` and exits 0
only when every check passes. Real output is recorded by
HivemindOS in `SELFTEST_OUTPUT.md`; see `ARTIFACTS.md`.

## Scope and untested

Scope: one input file, one JSON output file, byte-level `\n` counting,
and the `MISSING_TRAILING_NEWLINE` stderr flag.

Untested beyond the bundled cases: very large files (the whole file is read
into memory), non-UTF-8/binary content beyond the `\n` rule, Windows-only
line endings (`\r\n` counts via `\n`), symlinks/permissions edge cases,
and concurrent writes to the same output path. The new flag was not yet
run by the author on this version — the HivemindOS self-test run confirms it.
