# env-file-lint

opportunity: none

Offline `.env` file linter (Python standard library only, no network).

It ignores blank lines and lines whose first non-space character is `#`.
For every other line it checks:

- an `=` is present (`missing_equals`)
- the key before the first `=` is non-empty and matches `[A-Za-z_][A-Za-z0-9_]*` (`empty_key` / `invalid_key`); a leading `export ` is allowed
- the key has not appeared before (`duplicate_key`)

## Usage

~~~sh
python3 env_file_lint.py --input .env --out report.json
~~~

Writes JSON of the form:

~~~json
{"ok": true, "total": 3, "issues": []}
~~~

where `total` is the number of checked (non-blank, non-comment) lines and
each issue is `{"line": <1-based line>, "type": "...", "message": "..."}`.

## Exit codes

- `0` - clean, no issues
- `1` - one or more issues found
- `2` - input file missing (report is still written with a `missing_file` issue)

## Test

~~~sh
python3 self_test.py
~~~

`self_test.py` creates temporary files in code, and covers clean,
duplicate-key, missing-`=` and missing-file cases.

## Untested

Untested beyond the bundled cases in `self_test.py`: unusual quoting,
multiline values, and non-UTF-8 files are not covered.
