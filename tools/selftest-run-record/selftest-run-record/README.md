# selftest-run-record

A small stdlib-only recorder: it runs a tool folder's own self-test script
(`python3 self_test.py`, no arguments), captures the exact stdout, stderr and
exit code, and writes them into `SELFTEST_OUTPUT.md` with a UTC start/finish
timestamp and the command line that was run.

Why it exists: `qwen-backlog-check` needed an in-folder record of a real
self-test run. The tool that does the recording lives here, in its own folder,
so it can be reused by any tool without changing that tool.

## Usage

~~~
python3 run_record.py --test self_test.py
python3 run_record.py --test self_test.py --out SELFTEST_OUTPUT.md --json-out record.json
python3 run_record.py --test self_test.py --cd ../some-tool
~~~

- `--test` the test script to run (default `self_test.py`).
- `--cd` folder to run it in (default the script's own folder).
- `--out` where to write the Markdown record (default `SELFTEST_OUTPUT.md`
  beside the test; parent folders are created).
- `--json-out` optional machine-readable copy:
  `{ok, passed, exit, started, finished, command, stdout, stderr, test, test_sha256, record}`.

Exit codes: `0` the tested script exited 0 (record says passed); `1` it
exited non-zero (record says failed and holds its exact output); `2` usage
error (missing/unreadable test script, missing working folder, unwritable
output, bad flag) with a one-line message and no traceback.

The record includes the SHA-256 of the test script so a record can be tied to
the code that produced it. Everything the tested script prints is stored as
data only; nothing in it is executed, and this tool never uploads, posts or
reaches the network.

## Test

~~~
python3 self_test.py
~~~

Offline, no arguments: it writes throwaway stub test scripts into a temp
folder (a passing one, a failing one, a two-line one), runs the recorder on
them, and compares the written `SELFTEST_OUTPUT.md` against what it should
hold — passed/failed line, exit code, captured stdout and stderr, timestamp
shape, command line, test hash — plus exit 1 on the failing stub, exit 2 on a
missing script, and exit 2 with no traceback on a bad flag.

## Verification status

UNTESTED by the author of these files: nothing here has been run yet. Any
pass line belongs only in the record the runner writes into this folder
(`SELFTEST_OUTPUT.md`); this README claims no pass of its own.

Not covered: very large test output, non-UTF-8 output from a tested script,
and a test script that itself tries to start subprocesses or access the
network (the recorder does not sandbox it).
