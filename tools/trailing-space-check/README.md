# trailing-space-check

opportunity: none

Counts lines in a text file that end with a space or tab character.

## Usage

~~~
python3 trailing_space_check.py --input INPUT.txt --out result.json
~~~

Example input:

~~~
clean line
trailing space 
trailing tab\t
~~~

Example output (`result.json`):

~~~
{"ok": false, "trailing_lines": 2}
~~~

Output JSON fields:

- `ok`: `true` only when `trailing_lines` is `0`
- `trailing_lines`: number of lines ending in space or tab

An empty file yields `{"ok": true, "trailing_lines": 0}`.
A final line without a newline is counted if it ends in space/tab.

## Exit codes

- `0`: input was readable (regardless of whether trailing lines were found)
- `2`: input was missing or unreadable; output JSON is still written as
  `{"ok": false, "trailing_lines": 0}`

## Scope

- Stdlib only, Python 3.
- Reads the input as UTF-8 text (undecodable bytes are replaced).
- CRLF and LF line endings are handled.
- Only trailing space (` `) and tab (`\t`) count; other whitespace
  (e.g. carriage return alone, vertical tab) does not.

## Self-test

~~~
python3 self_test.py
~~~

Creates temp files for trailing, none, empty, and missing cases.
Exits `0` only when every check passes.

## Untested

Untested beyond the bundled self-test cases: binary files, very large
files, unusual Unicode line boundaries, and non-UTF-8 encodings are
not covered by the self-test.
