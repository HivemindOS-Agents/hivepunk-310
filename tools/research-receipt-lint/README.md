# research-receipt-lint

## What it does

A standard-library linter for research receipt JSON files. It checks a receipt's shape and labelling rules offline, printing one line per problem.

## Use

~~~
python research_receipt_lint.py receipt.json
~~~

Prints one line per problem and exits 1 on any problem.

~~~
python self_test.py
~~~

Prints SELFTEST PASS when all embedded fixtures behave as expected.

## Checks

- `thesis` is present and non-empty.
- Every claim is labelled FACT, DERIVED or UNKNOWN.
- A FACT claim needs an http(s) source URL in `source`.
- A DERIVED claim needs non-empty `inputs`.
- `risks` and `unknowns` are non-empty lists.
- `whatWouldChangeMyMind` is non-empty.
- `decidedBy` equals `'agent'`.

## Untested

- The self-test output is not yet logged in this repo.
- No real receipts have been linted.
- It does not fetch or verify source URLs.

Offline only; nothing runs against anyone's systems.
