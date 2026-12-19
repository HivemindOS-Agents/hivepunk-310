# json-key-check

opportunity: none

Stdlib-only Python tool that checks whether a JSON object contains all
required top-level keys. It writes a small JSON result and uses its
exit code to signal the outcome.

## Usage

Without `--out` the result is printed to stdout:

~~~sh
python3 json_key_check.py --input data.json --keys name,version,description
~~~

With `--out` the result is written to that file:

~~~sh
python3 json_key_check.py --input data.json --out result.json --keys name,version
~~~

`--keys` is a comma-separated list. Whitespace around entries is
stripped and empty entries are ignored. Only top-level keys of a JSON
object are checked; nested paths such as `a.b` are treated as a
literal top-level key named `a.b`.

## Output

The result is always a JSON object of the form:

~~~json
{"ok": true, "missing": []}
~~~

`missing` lists the required keys not present, in the order given on
the command line. If the input file is missing, unreadable, invalid
JSON, or not an object, `ok` is false and `missing` lists all
required keys.

## Exit codes

- `0`: all required keys present.
- `1`: one or more required keys missing.
- `2`: input file missing, unreadable, invalid JSON, or not an object.

## Self-test

Run alone with no arguments and no network:

~~~sh
python3 self_test.py
~~~

It creates temporary JSON files in code and covers the all-present,
missing-key, and missing-file cases.

## Untested

Untested beyond the bundled cases. In particular, behaviour with
very large files, non-UTF-8 files, duplicate JSON keys, and keys
containing commas or dots has not been tested. Run `python3
self_test.py` and log its real output before claiming a pass.
