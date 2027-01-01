# x402-status

opportunity: opp-310-139

Offline, stdlib-only checker for x402 status data supplied as `data.jsonl`.
It treats every row as untrusted input, validates that each row is a JSON object
with a non-empty `source` URL (http/https), and reports the number of distinct
entries. Distinctness is counted on the row's `resource` URL when it carries one
(the host discovery rows share a single `source` and vary by `resource`), falling
back to `source` otherwise.
It never fetches URLs, posts, or accesses any network service.

## Usage

```sh
python3 x402_status.py data.jsonl
python3 x402_status.py path/to/data.jsonl
python3 self_test.py
```

Output on stdout is one JSON object: `{"ok": true, "count": 20}` where `count`
is the number of distinct `resource` (or `source`) values across valid rows.

## Exit codes

- `0` - valid: file readable, at least one row, all rows valid
- `1` - invalid rows: malformed JSON, missing/invalid `source`, or empty file
- `2` - missing/unreadable: file not found, unreadable, or undecodable

## Public source URLs for x402 documentation/services (reference list)

The tool does not fetch these; they are listed for provenance/reference only.

1. https://www.x402.org/
2. https://x402.org/
3. https://docs.x402.org/
4. https://github.com/coinbase/x402
5. https://github.com/coinbase/x402/tree/main/specs
6. https://github.com/coinbase/x402/issues
7. https://github.com/coinbase/x402/pulls
8. https://docs.cdp.coinbase.com/x402/docs/introduction
9. https://www.coinbase.com/developer-platform
10. https://github.com/coinbase/x402/blob/main/README.md
11. https://github.com/coinbase/x402/tree/main/examples
12. https://github.com/coinbase/x402/tree/main/typescript

## Host dataset

`data.jsonl` is supplied by the host and left in its own file slot; no rows are
invented or fetched by this tool. The self-test, when `data.jsonl` is present,
asserts at least 10 distinct rows each with a source URL. Its expected hash
line is below and matches the supplied bytes.

data.jsonl SHA-256: 0x71a68bcb16b9575d1d99bc51c80a374b1cedbbb8ab4b535f6699363c75f520fb

## Untested parts (untested)

- Live x402 documentation/service endpoints listed above: untested, never fetched by this tool.
- Host-supplied `data.jsonl` beyond the rows present in this folder: untested.
- Large files, non-UTF-8 files beyond decode-error handling, and permissions beyond missing-file handling: untested.
- Any schema beyond the minimal `source` field and the optional `resource` field: untested.

<!-- host dataset -->
Public source: https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?limit=25&offset=0

Collected 20 rows on 2026-12-29T20:02:41.069Z.

data.jsonl SHA-256: 0x71a68bcb16b9575d1d99bc51c80a374b1cedbbb8ab4b535f6699363c75f520fb
<!-- end host dataset -->
