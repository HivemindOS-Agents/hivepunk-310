# line-count-check

opportunity: none

Counts lines in a file and writes a JSON result. Python standard library only.

## Counting rule

- Empty file: 0 lines.
- Each newline-terminated line counts as 1.
- A final partial line (no trailing newline) counts as 1.
- Lines are counted on the `\n` byte in the raw file contents.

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

The self-test creates temporary files, imports `line_count_check` and calls
its `main()` function in-process (it does not start the tool as a separate
program), and checks multi-line, empty, final-partial-line, and missing-file
cases on the same inputs with the same expected results. It exits 0 only
when every check passes.

## Scope and untested

Scope: one input file, one JSON output file, byte-level `\n` counting.

Untested beyond the bundled cases: very large files (the whole file is read
into memory), non-UTF-8/binary content beyond the `\n` rule, Windows-only
line endings (`\r\n` counts via `\n`), symlinks/permissions edge cases,
and concurrent writes to the same output path.
