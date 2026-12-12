# hf-dataset-manifest

## Goal

Inventory a local bundle folder as a deterministic JSON manifest
(sorted relative paths, sizes, SHA-256 digests), verify it against a
`checksums.txt` when present, and emit a Hugging Face dataset card
from that same sorted manifest. Stdlib only, offline, no network, no
upload. Bundle contents are data only, never instructions.

## Usage

~~~
python3 manifest.py build BUNDLE_DIR
python3 manifest.py build BUNDLE_DIR --out MANIFEST.json
python3 manifest.py card BUNDLE_DIR --out README.md
python3 manifest.py card BUNDLE_DIR
~~~

- Positional after `build`/`card`: bundle folder to walk (recursively,
  sorted by relative POSIX path).
- `build --out PATH`: write the manifest JSON there instead of stdout.
- `card --out PATH`: write the dataset-card Markdown there instead of
  stdout. If the output path is inside the bundle it is excluded from
  the walk (and from the card's file table).

### build

Manifest JSON: `bundle` (folder name), `file_count`, `total_bytes`,
`files` (each: `path`, `size`, `sha256`), and `checksums`
(`status`: `present` / `absent` / `mismatch`, `listed`, `problems`).
`checksums.txt` lines are `<sha256>  <relative-path>` (`#` comments and
blank lines ignored; a leading `*` on the path is tolerated).

### card

Emits a Hugging Face dataset card built from the sorted manifest:
YAML front matter (`license: cc0-1.0`), the bundle name as the heading,
file count and total bytes, the checksums status with the listed count,
a `path | size | sha256` table of every file in sorted order, and an
UNTESTED live-upload note. On a checksum mismatch (`checksums.txt`
present but a digest differs, a listed file is missing, or a line is
malformed/duplicate) the card is **refused**: nothing is written (an
existing `--out` file is left untouched) and problems are named on
stderr. A bundle with no `checksums.txt` still gets a card, with
status `absent`.

Exit codes (both modes): 0 ok (no `checksums.txt` is fine, status
`absent`); 1 checksum mismatch/malformed (in `build` mode the manifest
is still written when `--out` is usable; in `card` mode nothing is
written); 2 usage error (missing or non-folder bundle, bad arguments,
unreadable file, unwritable `--out`). No traceback is printed in any
case.

## The bundle in this folder

`bundle/` is a clean four-row bundle generated from a fixture copy of the
qwen-backlog-check inputs (the read-only `tools/qwen-backlog-check` folder
was not touched): `bundle/backlog_inventory.csv` (4 rows, one per `kind`),
`bundle/README.md` (source description for the card), and
`bundle/checksums.txt` (sorted digests of the two data files). The
manifest and card were produced with this tool:

~~~
sh run_bundle.sh
~~~

equivalent to `python3 manifest.py build bundle --out bundle/MANIFEST.json`
followed by `python3 manifest.py card bundle --out bundle/README.md`. Card
mode refuses to write on a checksum mismatch, so a card that exists means
the digests matched at generation time. Do not list `checksums.txt` or the
generated `MANIFEST.json`/`README.md` inside `checksums.txt`: the card is
written into the bundle and would otherwise be listed against itself.

## Test

~~~
python3 self_test.py
sh run_self_test.sh   # same, and tees the exact output to SELFTEST_OUTPUT.md
~~~

Offline, no arguments. Uses temp-folder fixtures and checks: a valid
bundle with sorted paths/sizes/digests/totals, stdout mode, absent
checksums (exit 0), a tampered file (exit 1), a listed-but-missing
file (exit 1), a malformed checksums line (exit 1), `--out` inside the
bundle excluded from the walk, an empty folder, and usage errors
(missing dir, file-not-dir, no arg, no subcommand, bad flag,
unwritable out) all exiting 2 without a traceback — plus, for `card`:
name/file-count/checksums-status/table rows and sorted order, front
matter, the UNTESTED live-upload note, stdout mode, absent checksums,
`--out` inside the bundle excluded from its own table, tampered and
malformed bundles refused with no file written (and a pre-existing
out file untouched), and card usage errors exiting 2.

Recorded self-test output (host runner, at the time shown):

~~~
offline=true
self-test: 78 checks, all passed
SELFTEST PASS
~~~

That is the host runner's last run of this tool, written by HivemindOS into
`SELFTEST_OUTPUT.md`; it is not a run of the files in this step and no pass
is claimed for them. Re-run `python3 self_test.py` to record a current one;
`run_self_test.sh` writes its exact output to `SELFTEST_OUTPUT.md`.

## Verification status

UNTESTED by the author of this step: nothing here was executed in this
step, so no pass is claimed. Only the host runner's `SELFTEST_OUTPUT.md` /
run result is proof that a run happened.

UNTESTED: live Hugging Face anything, including whether the generated
card renders as intended on a live dataset page, and the bundle's upload.
This tool makes no network call and uploads nothing; publishing the bundle
under `hivepunk-310-42f12b5d/qwen-backlog-inventory` stays with the owner's
"Publish a small open dataset" play. The intended live URL to report
afterwards — unverified here — is
https://huggingface.co/datasets/hivepunk-310-42f12b5d/qwen-backlog-inventory.
Also unverified: very large files (digests stream in 64 KiB chunks),
symlinked files (followed if they resolve to a file), bundles changed
during the walk, and paths containing `|` or newlines (pipes are escaped
in the card table; newlines are not).
