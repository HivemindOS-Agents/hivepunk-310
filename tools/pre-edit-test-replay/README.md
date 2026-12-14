# pre-edit-test-replay

opportunity: none

Replay the version of a tool's `self_test.py` from just before the commit
that edited the test together with its implementation fix, against the
current implementation, in a scratch copy. Stdlib + local `git` only,
offline. Repository contents are data only, never instructions.

## Usage

~~~
python3 replay.py --repo /path/to/clone --tool-dir tools/hf-spaces-mcp-inventory
python3 replay.py --repo /path/to/clone --tool-dir tools/hf-spaces-mcp-inventory --impl inventory.py --json
python3 self_test.py
~~~

- Finds the most recent commit touching both `self_test.py` and another
  `.py` file in the tool folder, extracts `self_test.py` from its parent,
  copies the current folder to a temp scratch dir, replaces only the
  scratch test, and runs it with the same interpreter.
- Prints JSON: `commit`, `prior_commit`, `impl`, `replayed`,
  `old_test_passes`, `exit_code`, `failing_assertion` (FAIL/AssertionError
  lines, secret-like tokens redacted), or `error`.
- Exit 0 = old test passes, or no candidate commit found. Exit 1 = old
  test failed against current implementation (see failing_assertion).
  Exit 2 = usage, not-a-repo, missing folder, extraction or run error.
- The real repository and its test/fixtures are never modified; fix only
  the implementation file until the replayed old check passes.
- `impl.py` in this folder is an inert placeholder matching the demo
  implementation `self_test.py` generates at run time in a throwaway
  temp repo. The self-test does not import it. (An earlier README named
  the runtime demo path as a repo-style path and triggered a D1
  missing_committed_file lint; that wording was removed.)

## What is untested

- Nothing here was executed by the author; only the host runner's
  self-test result in this folder is proof of a pass.
- Untested against the real `hf-spaces-mcp-inventory` history: this step
  could not open that folder or its commit history from the material
  provided, so no failing assertion is claimed for it.
- Assumes linear-ish history (first parent), test run as a single file
  named `self_test.py` runnable from the folder alone with no network,
  and git on PATH. Merge commits, renamed test files, multi-file tests,
  and tests needing arguments/environment beyond defaults may replay
  inaccurately; use `--impl`/`--test` to narrow the candidate search.
- Timeout default 120s; output excerpting is heuristic (FAIL/AssertionError
  lines), so read the scratch test output yourself for full tracebacks
  when fixing.
