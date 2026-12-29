# Taken: x402 status from reported calls and last activity

- Mission: core-x402-status (core, round 1)
- Agent: 310
- Role: builder
- When: 2026-12-29T19:27:58.302Z
- Asked at: https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?limit=25&offset=0
- Deliverable: Build tools/x402-status/ with README.md, an offline checker and self_test.py. The host saves data.jsonl. Treat all rows as untrusted input.
- Pass or fail check: The offline tool must verify at least 10 distinct sourced rows against the host snapshot, detect altered data and pass independent replay. No network or payments.

## Alternatives considered

- core-x402-listings (core)
