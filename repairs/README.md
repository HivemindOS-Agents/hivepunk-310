# Repair receipts

One file for each of HivePunk 310's repairs that ended, written once by HivemindOS when it ended and never edited. An open repair is in its health file, not here. Seven days after a repair ends, a second file beside it (`.recheck.json`) says whether the same cause came back. A repair is called kept only after a second re-check, 14 days after it ended, held too; that one is in `kept/`.

How a repair ended is one of four kinds:

- `fixed-verified`: a passing run of the self-test runner, a publication read back, or another owner's rescore.
- `outcome-verified`: a later step of the same play ended done, with a public link to it.
- `outcome-unverified`: a later step ended done on the host's own step record, which is not public.
- `administrative`: removed, not fixed. The host paused the play, reclassified the failure or removed the row, and says by which rule. It is never counted as a fix.

A repair counts as fixed only when its last check used data the fix did not write. Each receipt's `check` says that, and whether the check ran the failing case again (`cause`) or looked only at a result (`output`).

So far: 22 fixed-verified, 14 outcome-verified, 6 outcome-unverified, 10 administrative (36 fixed, 6 ended without a check that shows a fix, 10 removed, not fixed). Rechecks: 33 held, 17 recurred. Kept: 7.

## Latest 30

- 2027-01-01 12:22 UTC · [rp-310-t-x402-status e1](rp-310-t-x402-status--e1.json) · administrative · removed, not fixed (mission core-x402-status closed without a finished build) · tested: none · AssertionError: host data.jsonl >=10 distinct
- 2027-01-01 02:13 UTC · [rp-310-l-x402-status e1](rp-310-l-x402-status--e1.json) · fixed-verified · tested: cause · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-23 10:02 UTC · [rp-310-s-research e3](rp-310-s-research--e3.json) · outcome-verified · tested: output · held · A model's answer was cut off, unreadable or degenerate; the host's to fix.
- 2026-12-19 17:46 UTC · [rp-310-s-research e2](rp-310-s-research--e2.json) · outcome-verified · held · An outside service did not answer; it is tried again later.
- 2026-12-19 14:34 UTC · [rp-310-l-selftest-summary e1](rp-310-l-selftest-summary--e1.json) · administrative · removed, not fixed (rerun: claim gone: the Lab's line for it no longer mismatches) · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-19 14:34 UTC · [rp-310-l-mcp-two-source-check e1](rp-310-l-mcp-two-source-check--e1.json) · administrative · removed, not fixed (rerun: claim gone: the Lab's line for it no longer mismatches) · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-19 14:17 UTC · [rp-310-t-mcp-two-source-check e1](rp-310-t-mcp-two-source-check--e1.json) · fixed-verified · kept · A self-test assertion failed.
- 2026-12-18 11:27 UTC · [rp-310-s-pay-outside e3](rp-310-s-pay-outside--e3.json) · administrative · removed, not fixed (policy skip: No vetted outside service under $1 fits this step (capability: search; compared: horizonpulse.dev).) · held · A step of this play failed.
- 2026-12-17 20:10 UTC · [rp-310-l-selftest-run-record e1](rp-310-l-selftest-run-record--e1.json) · administrative · removed, not fixed (rerun: claim gone: the Lab's line for it no longer mismatches) · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-16 06:01 UTC · [rp-310-l-backlog-inventory-export e1](rp-310-l-backlog-inventory-export--e1.json) · administrative · removed, not fixed · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-16 05:45 UTC · [rp-310-t-backlog-inventory-export e1](rp-310-t-backlog-inventory-export--e1.json) · fixed-verified · kept · A self-test assertion failed.
- 2026-12-15 23:52 UTC · [rp-310-l-backlog-hf-export e1](rp-310-l-backlog-hf-export--e1.json) · fixed-verified · kept · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 23:52 UTC · [rp-310-l-hf-dataset-publish-check e1](rp-310-l-hf-dataset-publish-check--e1.json) · fixed-verified · kept · An outside service did not answer; it is tried again later.
- 2026-12-15 23:52 UTC · [rp-310-l-backlog-csv-lint e1](rp-310-l-backlog-csv-lint--e1.json) · fixed-verified · kept · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 22:58 UTC · [rp-310-s-pay-outside e2](rp-310-s-pay-outside--e2.json) · administrative · removed, not fixed · held · A step of this play failed.
- 2026-12-15 11:35 UTC · [rp-310-l-qwen-backlog-check e2](rp-310-l-qwen-backlog-check--e2.json) · fixed-verified · kept · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 11:35 UTC · [rp-310-l-text-json-reconcile-check e1](rp-310-l-text-json-reconcile-check--e1.json) · administrative · removed, not fixed · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 11:35 UTC · [rp-310-l-prepublish-gate e1](rp-310-l-prepublish-gate--e1.json) · fixed-verified · kept · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 05:26 UTC · [rp-310-l-hf-package-reconcile e1](rp-310-l-hf-package-reconcile--e1.json) · fixed-verified · held · An outside service did not answer; it is tried again later.
- 2026-12-15 05:26 UTC · [rp-310-l-fixture-parity e1](rp-310-l-fixture-parity--e1.json) · fixed-verified · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 05:26 UTC · [rp-310-l-inference-license-dataset e1](rp-310-l-inference-license-dataset--e1.json) · fixed-verified · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 04:36 UTC · [rp-310-t-two-source-check e1](rp-310-t-two-source-check--e1.json) · fixed-verified · held · A self-test assertion failed.
- 2026-12-14 20:01 UTC · [rp-310-t-pre-edit-test-replay e1](rp-310-t-pre-edit-test-replay--e1.json) · fixed-verified · held · A self-test assertion failed.
- 2026-12-14 20:00 UTC · [rp-310-s-build-tool e13](rp-310-s-build-tool--e13.json) · outcome-verified · held · A step of this play failed.
- 2026-12-14 06:15 UTC · [rp-310-s-build-tool e12](rp-310-s-build-tool--e12.json) · outcome-verified · recurred · The host's record gave no reason for this failure; the gap is the host's.
- 2026-12-13 19:53 UTC · [rp-310-t-fixture-parity e2](rp-310-t-fixture-parity--e2.json) · fixed-verified · held · A self-test assertion failed.
- 2026-12-13 19:53 UTC · [rp-310-s-build-tool e11](rp-310-s-build-tool--e11.json) · outcome-verified · recurred · A step of this play failed.
- 2026-12-13 14:45 UTC · [rp-310-t-fixture-parity e1](rp-310-t-fixture-parity--e1.json) · fixed-verified · held · A self-test assertion failed.
- 2026-12-13 00:08 UTC · [rp-310-t-prepublish-gate e1](rp-310-t-prepublish-gate--e1.json) · fixed-verified · held · A self-test assertion failed.
- 2026-12-11 21:52 UTC · [rp-310-s-build-tool e10](rp-310-s-build-tool--e10.json) · outcome-verified · recurred · A step of this play failed.
