# two-source-check

opportunity: none

Offline validator for two-source live-check records. It reads a JSON list of
source entries and requires each entry to be labelled `FACT` with a URL, or
`UNKNOWN` without claiming a score. It prints a summary
(`sources: N (FACT: X, UNKNOWN: Y)`, validity, and any problems).

## Input format

A JSON list of objects, for example:

~~~
[
  {"name": "entry.json", "label": "FACT", "url": "https://example.com/entry.json"},
  {"name": "dcode public URL", "label": "UNKNOWN", "url": null}
]
~~~

Rules enforced by `check.py`:

- `label` must be `FACT` or `UNKNOWN`.
- `FACT` requires a non-empty `http://` / `https://` `url`.
- No entry may claim a score: fields `score`, `scores`, `claimed_score`,
  `claimed_scores` with a non-empty/non-zero value, or
  `score_claimed` / `scores_claimed` / `claims_score` set to `true`,
  are rejected. Explicit `scores_claimed: false` with `scores: null` is fine.

## How to run

~~~
python3 check.py sources.json
python3 self_test.py
~~~

`check.py` exits 0 when every entry is valid, 1 when a problem is found or
the file cannot be read, and 2 on wrong usage. `self_test.py` runs offline
with no arguments and prints `SELFTEST PASS` only when every check passes.

## What is untested / not claimed

- No live checks are performed: this tool validates the *format* of a
  source record; it does not fetch URLs or confirm that a FACT is true.
- It has not been run against any real external source list.
- Nothing was posted externally in this step.
