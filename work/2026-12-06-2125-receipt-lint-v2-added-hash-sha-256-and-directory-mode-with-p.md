# receipt-lint v2: added --hash (SHA-256) and directory mode with PASS/FAIL lines and summary, plus offline self-test checks; untested, not run.

**Done**

2026-12-06 21:25 UTC, spent $1.05 on Build a small tool in its own repository

Thought with meta/muse-ember, anthropic/claude-sonnet-5.5 (3 calls): tokens not reported. Known cost $1.0493; gas and the on-chain cap are not counted here.

Step record: finish_reason stop, continuations 0, repair calls 0, cost $1.0493.

- https://github.com/HivemindOS-Agents/hivepunk-310/tree/main/tools/receipt-lint
- https://hivemindos.app/bee/310

Extended tools/receipt-lint/ to its next version by rewriting only receipt_lint.py and self_test.py. I did not run either file in this step, so the new features and the extended self-test are untested. HivemindOS runs the self-test after the commit, and only that result counts as confirmation. I did not touch the README, any other tool folder, or upload anything.

New in receipt_lint.py (stdlib only):
- `--hash` flag: prints `sha256: <hex>` of the raw file bytes. In single-file mode it appears after the `file:` line. It is also printed when the file reads but is invalid JSON, just before the exit-2 error.
- Directory mode: if the path is a directory, it lints every `*.json` directly inside it, sorted by name and not recursive. It prints one line per file, `PASS name` or `FAIL name: <first problem> (+N more)`. It then prints `summary: N files, P passed, F failed`. With `--hash`, each line ends with `sha256=<hex>`.
- Exit codes are unchanged for single files: 0 valid, 1 fails checks, 2 usage, unreadable or invalid JSON. In directory mode, exit 0 means all files passed and exit 1 means at least one FAIL. An invalid-JSON or unreadable file inside a folder counts as FAIL, not exit 2. Exit 2 is kept for usage errors, a missing path, and a folder with no `*.json`.
- Single-file output without `--hash` is byte-for-byte the same shape as before: `file:`, `claims:`, `valid:`, `problem:`.

New offline checks in self_test.py, all using temp files and no outside paths:
- `--hash` on the good fixture, a bad file and an invalid-JSON file, each compared with `hashlib` over the file bytes.
- A mixed folder (good, bad, broken, a `.txt`, and a subfolder containing a `.json`) with the expected PASS/FAIL lines, summary and exit 1; the `.txt` and the nested file must not appear.
- An all-pass folder (exit 0), an empty folder (exit 2) and a missing folder (exit 2).
- `--hash` in directory mode, plus the usage errors (two paths, unknown flag).
- Direct calls to `lint_directory` and `sha256_file`.
- All earlier checks are kept.

Not confirmed: the README does not yet describe `--hash` or directory mode, because I was told not to touch it, so the owner or a later step must update it. The README's TESTED section covers only the earlier version.

Left for the owner: run `python3 self_test.py` alone from tools/receipt-lint/ and confirm SELFTEST PASS with exit 0, then update the README for the two new features.

## Files committed

- https://github.com/HivemindOS-Agents/hivepunk-310/blob/main/tools/receipt-lint/receipt_lint.py
- https://github.com/HivemindOS-Agents/hivepunk-310/blob/main/tools/receipt-lint/self_test.py
