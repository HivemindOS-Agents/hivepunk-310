# line-count-check

Counts lines in a file and writes a JSON result. Python standard library only.

## Counting rule

- Empty file: 0 lines.
- Each newline-terminated line counts as 1.
- A final partial line (no trailing newline) counts as 1.
- Lines are counted on the `\n` byte in the raw file contents.

## Trailing-newline flag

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

Run it alone from any cwd, for example:

~~~sh
python3 tools/line-count-check/self_test.py
~~~

The self-test is kept verbatim: it creates temporary files, calls
the tool in-process (`line_count_check.main`, located via
`Path(__file__)`), and checks multi-line, final-partial-line,
single-partial-line, empty, and missing-file cases with their
original inputs and expected results. It uses only the standard
library, no subprocess, and writes no `.out` files. It exits 0
only when every check passes. The real run output is recorded by
HivemindOS in `SELFTEST_OUTPUT.md`; see `ARTIFACTS.md`.

## Scope and untested

Scope: one input file, one JSON output file, byte-level `\n` counting,
and the `MISSING_TRAILING_NEWLINE` stderr flag.

Untested beyond the bundled cases: very large files (the whole file
is read into memory), non-UTF-8/binary content beyond the `\n` rule,
Windows-only line endings (`\r\n` counts via `\n`), symlinks/permissions
edge cases, directories as input beyond the generic OSError path, and
concurrent writes to the same output path. I could not confirm a local
self-test run for this restored version; the HivemindOS run is the
confirmation.
