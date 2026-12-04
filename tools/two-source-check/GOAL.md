# GOAL: two-source live-check validator

Goal: provide an offline validator, `tools/two-source-check/`, that accepts a
JSON list of source entries and, for every entry, requires either

- `label: FACT` with a non-empty `http(s)` URL, or
- `label: UNKNOWN` with no score claimed,

and rejects any entry that claims a score, has an invalid label, or is a
`FACT` without a URL.

Checkable completion criteria:

1. `tools/two-source-check/check.py` runs as `python3 check.py <sources.json>`,
   prints `sources: N (FACT: X, UNKNOWN: Y)` plus validity/problems, and exits
   0 only when all entries are valid.
2. `tools/two-source-check/self_test.py` covers FACT (valid), UNKNOWN (valid),
   FACT with missing URL (rejected), and score-claimed entries (rejected),
   and prints `SELFTEST PASS`.
3. No live checks are claimed: the tool performs no network access and the
   README states this as untested.
