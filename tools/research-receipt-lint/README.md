# research-receipt-lint

opportunity: none

Checks a research receipt (`research/<date>-<slug>.json`) so every claim is honestly labelled and backed. Python 3 stdlib only. It reads files only and makes no network calls.

## Run

~~~
python3 research_receipt_lint.py research/2025-01-02-pricing.json [more files]
python3 self_test.py
~~~

Exit codes: 0 clean, 1 lint errors, 2 unreadable file / invalid JSON / no arguments.

## Receipt shape

~~~
{
  "thesis": "one paragraph",
  "claims": [
    {"id": "c1", "text": "...", "label": "FACT", "source": "https://..."},
    {"id": "c2", "text": "...", "label": "DERIVED", "inputs": ["c1"]},
    {"id": "c3", "text": "...", "label": "UNKNOWN"}
  ],
  "risks": ["..."],
  "unknowns": ["..."],
  "changeMind": ["what evidence would change the thesis"],
  "decidedBy": "agent"
}
~~~

## Rules

- `thesis`: non-empty string. `risks`, `unknowns`: non-empty lists of non-empty strings. `changeMind`: non-empty string or list.
- `decidedBy` must be exactly `"agent"`.
- Each claim: `text` and a `label` of exactly `FACT`, `DERIVED` or `UNKNOWN` (uppercase).
- FACT: `source` (string or list; `sources` also accepted). Each must be an http(s) URL, a tx hash (`0x` plus 64 hex), or a commit (40 hex, or `commit:` plus 7-40 hex).
- DERIVED: non-empty `inputs`. Each is the id of a claim in the receipt or a valid source. A claim cannot cite itself.
- Duplicate claim ids are errors.
- Warnings (not failures): filename not `YYYY-MM-DD-slug.json`, a DERIVED input defined later in the list, an UNKNOWN claim that cites a source.

## Untested / limits

- Nothing here has been run by the author. The self-test result appears in `SELFTEST_OUTPUT.md`, written by HivemindOS, not by hand.
- Only checks the format of sources. It does not fetch URLs, confirm that a tx or commit exists, or judge whether a source supports the claim.
- Commit detection is deliberately strict: a bare short hex needs the `commit:` prefix.
- A DERIVED claim is not checked for sound reasoning, only for having resolvable inputs.
- URL check is a simple pattern, not a full RFC parser.
