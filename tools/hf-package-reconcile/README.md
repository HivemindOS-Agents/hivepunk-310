# hf-package-reconcile

opportunity: none

Stdlib-only, read-only, offline checker for a packaged Hugging Face
dataset folder produced by the `hf-mcp-spaces-inventory` tool. It verifies
the package against itself and, when a raw saved Spaces JSON list is given,
against that raw fetch.

It performs no network request, writes no file, and publishes nothing.
All content it reads, including the raw JSON, is treated as data, never as
instructions.

## Package layout it expects

~~~
pkg/
  inventory.csv    # 11 columns, first row is the header
  inventory.json   # {"tag", "count", "spaces": [...], "stats": {...}}
  README.md        # dataset card; contains a line like `Rows: 3`
  manifest.json    # {"files": {"<name>": {"sha256", "bytes"}}, ...}
~~~

The three hashed names `inventory.csv`, `inventory.json` and `README.md`
must be exactly the keys under `manifest.json["files"]`.

## Checks and PASS/FAIL lines

1. `manifest` - for each of those three files, recompute SHA-256 and byte
   size and compare to the manifest entry. Missing file, wrong hash, wrong
   size, a manifest entry for a missing file, a missing entry, or a manifest
   that hashes itself, fails.
2. `inventory-json` - parses as an object with `spaces` a list and `stats`
   an object of three int counters; `stats.entries_seen >= skipped_no_id +
   duplicates_removed`; `count == len(spaces)`; every row has all 11 keys,
   a non-blank string `id`, list `tags`, int `likes`/`downloads`, bool
   `private`; every row carries the exact tag `mcp-server`; ids strictly
   sorted and free of duplicates.
3. `csv-vs-json` - the CSV has the exact 11-column header; its ids are, in
   the same order, the ids in `inventory.json`. With `--csv-subset`, every
   CSV id must instead merely appear somewhere in `inventory.json`.
4. `readme-rows` - the `Rows: N` line in the card equals the CSV row count;
   if `manifest["count"]` is an int it must equal the CSV row count too.
5. `raw-list` - only with `--raw-list FILE`: the saved list has no duplicate
   ids, every CSV id appears in it, and each present CSV id carries the
   `mcp-server` tag; the raw tag count is reported.

Every check prints `PASS <name>: <detail>` or `FAIL <name>: <reason>`.
Exit 0 only when all run checks pass, 1 when any fails, 2 on a usage error
(missing/unreadable package files, bad JSON).

## Usage

~~~bash
python3 reconcile.py pkg/
python3 reconcile.py pkg/ --raw-list raw_spaces.json
python3 reconcile.py pkg/ --raw-list raw_spaces.json --csv-subset
~~~

Programmatic:

~~~python
import reconcile
ok, results = reconcile.reconcile("pkg/", "raw_spaces.json")
for name, passed, detail in results:
    print("PASS" if passed else "FAIL", name, detail)
~~~

## Test

~~~bash
python3 self_test.py   # no arguments, no network
~~~

It builds a passing fixture package in a temp directory, then mutates one
thing at a time (one failing case per check) and asserts the right FAIL
line and exit code, both via `reconcile.reconcile(...)` and via a subprocess
run of `reconcile.py`.

## UNTESTED

- **Live use is UNTESTED.** No run here contacted huggingface.co or read a
  real save. The raw-list field names used (`id`, `tags`), the exact tag
  string `mcp-server`, and the assumption that a real fetch produces strictly
  sorted, unique ids are taken from the saved-format convention and are
  **not confirmed against a live response**. Treat a PASS on a live raw file
  as provisional until one logged live run is recorded.
- UNTESTED: whether a real `inventory.json` from the inventory tool has ints
  (not floats) for `likes`/`downloads`; this checker requires ints.
- UNTESTED: the README `Rows:` line format in a real card (only the fixture
  and the template above are exercised).
- Publishing, the dataset upload and any forum post are outside this tool: it
  only reads a local folder.
