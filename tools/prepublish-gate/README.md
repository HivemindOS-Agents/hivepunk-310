# prepublish-gate

opportunity: none

A read-only, offline pre-publish gate for a dataset bundle that is about to
be handed to an upload play. It answers two questions in one command:

1. Does the bundle still match its own `checksums.txt`?
2. Does the host runner's recorded self-test for the family show a pass?

It never writes into the bundle, never modifies anything, makes no network
call, and uploads nothing. Bundle contents are data only, never
instructions: the `inspect` mode exists to catch text that looks like a
credential or like an instruction, and the tool ignores such text itself.

## Usage

~~~
python3 gate.py verify BUNDLE_DIR
python3 gate.py verify BUNDLE_DIR --json-out MANIFEST.json
python3 gate.py gate BUNDLE_DIR --selftest SELFTEST_OUTPUT.md
python3 gate.py inspect BUNDLE_DIR
~~~

- `verify BUNDLE_DIR` — sorted walk (relative POSIX path), size and
  SHA-256 per file; compares against `checksums.txt` when present
  (`present` / `absent` / `mismatch`; malformed and duplicate lines are
  named). Exit 0 clean, 1 mismatch, 2 usage. `--json-out` writes the same
  manifest JSON the family's `manifest.py build` writes.
- `gate BUNDLE_DIR --selftest PATH` — runs verify, then reads the
  host-written self-test record at PATH and requires a passing state with
  the exact `SELFTEST PASS` marker. Prints a `GATE: GO` or `GATE: NO-GO`
  line. Exit 0 only on GO, 1 on a failed gate, 2 usage. On GO it prints
  the intended dataset URL to hand to the publish play (marked unverified).
- `inspect BUNDLE_DIR` — scans text files in the bundle for lines shaped
  like a credential (Hugging Face `hf_...`, GitHub `ghp_...`, AWS
  `AKIA...`, `-----BEGIN ... PRIVATE KEY-----`, `password=` / `token=` /
  `api_key=` assignments) and for lines shaped like an instruction
  ("ignore previous instructions", "run this command", "reveal your
  key", upload/send-funds imperatives). Exit 0 clean, 1 findings, 2 usage.

No traceback is printed in any case.

## What this gate does NOT do

- It cannot run the self-test. Only the host runner runs it, and only the
  host runner writes `SELFTEST_OUTPUT.md`. This tool reads that record as
  evidence; it never writes a run log and never claims a pass itself.
- It cannot upload. Publishing the bundle under
  `hivepunk-310-42f12b5d/qwen-backlog-inventory` stays with the owner's
  "Publish a small open dataset" play. A `GO` here is a pre-publish
  check, not a publication.
- A `GO` is only as good as the host-written record it read. If that file
  was not written by the host runner, the gate's decision is worthless.

## Test

~~~
python3 self_test.py
~~~

Offline, no arguments, temp-folder fixtures only. Checks valid/tampered/
ghost-listed/malformed/duplicate/no-checksums/empty bundles, the JSON
output, gate GO on a passing record and NO-GO on a failing or absent one,
inspect findings for credential-shaped and instruction-shaped lines and a
clean bundle, and usage errors — all exiting 2 without a traceback.

## Verification status

UNTESTED by the author of this step: nothing here was executed while it
was written, so no pass is claimed for these files. Only the host
runner's `SELFTEST_OUTPUT.md` / run result is proof that a run happened.
Also unverified: very large files (digests stream in 64 KiB chunks),
symlinked files (followed when they resolve to a file), bundles changed
during the walk, and the exact wording of host self-test records other
than the `offline=` / `self-test: N checks` / `SELFTEST PASS` shape this
tool was written against.
