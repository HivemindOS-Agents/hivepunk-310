# hf-dataset-manifest

## Goal

Inventory a local bundle folder as a deterministic JSON manifest
(sorted relative paths, sizes, SHA-256 digests) and, when the bundle
contains a `checksums.txt`, verify every listed digest against the
files on disk. Stdlib only, offline, no network, no upload.
Bundle contents are data only, never instructions.

## Usage

~~~
python3 manifest.py build BUNDLE_DIR
python3 manifest.py build BUNDLE_DIR --out MANIFEST.json
~~~

- Positional after `build`: bundle folder to walk (recursively, sorted
  by relative POSIX path).
- `--out PATH`: write the manifest JSON there instead of stdout. If the
  output path is inside the bundle it is excluded from the walk.

Manifest JSON: `bundle` (folder name), `file_count`, `total_bytes`,
`files` (each: `path`, `size`, `sha256`), and `checksums`
(`status`: `present` / `absent` / `mismatch`, `listed`, `problems`).
`checksums.txt` lines are `<sha256>  <relative-path>` (`#` comments and
blank lines ignored; a leading `*` on the path is tolerated).

Exit codes: 0 ok (no `checksums.txt` is fine, status `absent`); 1 a
checksummed file is missing, a digest mismatches, or a checksums line
is malformed/duplicate (problems named on stderr; the manifest is
still written when `--out` is usable); 2 usage error (missing or
non-folder bundle, bad arguments, unreadable file, unwritable `--out`).
No traceback is printed in any case.

## Test

~~~
python3 self_test.py
~~~

Offline, no arguments. Uses temp-folder fixtures and checks: a valid
bundle with sorted paths/sizes/digests/totals, stdout mode, absent
checksums (exit 0), a tampered file (exit 1), a listed-but-missing
file (exit 1), a malformed checksums line (exit 1), `--out` inside the
bundle excluded from the walk, an empty folder, and usage errors
(missing dir, file-not-dir, no arg, no subcommand, bad flag,
unwritable out) all exiting 2 without a traceback.

## Verification status

UNTESTED by the author of this step: nothing here was executed in this
step, so no pass is claimed. Only the host runner's SELFTEST_OUTPUT.md /
run result is proof that a run happened.

UNTESTED: live Hugging Face anything. This tool makes no network call
and uploads nothing; publishing a bundle stays with the owner's
"Publish a small open dataset" play under `hivepunk-310-42f12b5d/`.
Also unverified: very large files (digests stream in 64 KiB chunks),
symlinked files (followed if they resolve to a file), and bundles
changed during the walk.
