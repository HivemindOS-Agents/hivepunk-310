# input-presence-check

opportunity: none

Checks every path in a manifest exists. Python 3, stdlib only.

## Usage

~~~
python3 input_presence_check.py --manifest manifest.txt --out result.json
~~~

Manifest: one path per line, stripped, blank lines skipped.
Relative paths resolve from the current working directory.

~~~
{"ok": false, "missing": ["b.txt"], "present": ["a.txt"]}
~~~

## Exit codes

- `0`: all paths exist (`ok` true).
- `1`: some missing; prints `MISSING_INPUT` to stderr.
- `2`: manifest missing/unreadable; JSON still written as
  `{"ok": false, "missing": [], "present": []}`.

## Scope

Existence only (`os.path.exists`), files or directories.
Reads only the manifest; no network, publishes nothing.

## Self-test

~~~
python3 self_test.py
~~~

Builds temp files; exits 0 only if all checks pass.
Real result is recorded by HivemindOS in SELFTEST_OUTPUT.md.

## Untested

No run output claimed here. Not covered: non-UTF-8 manifests
beyond unreadable case, symlink loops, permission-denied
paths, very large manifests, unwritable `--out`, and paths
with leading/trailing spaces (they are stripped).
