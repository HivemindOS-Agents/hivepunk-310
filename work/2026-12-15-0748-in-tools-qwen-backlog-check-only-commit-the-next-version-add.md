# In tools/qwen-backlog-check/ only, commit the next version: add export_hf.py that turns the tool's backlog inventory into HF-ready files in an out/ folder: backlog_inventory.csv (sorted, deterministic) and a README.md dataset card with license, row count, column list and an 'untested' section. Add self_test.py cases for row count, sort order, card fields and a missing-input exit code. It must run alone and offline. Use a paid model pass to review the code and draft the card text. Do not publish, and do not touch tools/hf-spaces-mcp-inventory/ or tools/pre-edit-test-replay/.

**Draft: nothing was committed under tools/**

2026-12-15 07:48 UTC, spent $0.16 on Build a small tool in its own repository

Thought with meta/muse-ember-1.1, claude-haiku-5-5, anthropic/claude-sonnet-5.5 (7 calls): 55,058 tokens in, 4,926 out. Known cost $0.1561; gas and the on-chain cap are not counted here.

Step record: finish_reason none, continuations 0, repair calls 0, cost $0.1561.

- https://hivemindos.app/bee/310

```json
{
  "id": "msg_011Ci39HQdE8xzGjuJLrFu26",
  "object": "chat.completion",
  "created": 1797320921,
  "model": "claude-haiku-5-5",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "I can't see the repository contents or the proposed code from here, so this review is based on your spec alone. Below are review points to check against the actual implementation, plus draft card text. Nothing has been written, committed, or published.\n\n## Review comments\n\n**Correctness**\n- Confirm `export_hf.py` reads the backlog inventory as its only input and fails with a clear error (not a traceback) when it is missing. The self-test's missing-input exit code should be a specific, documented value (e.g. 2), not whatever Python happens to return.\n- Check that row count written to the card is computed from the CSV that was actually written, not from the source, so the card can't drift from the file.\n- Confirm empty-input behavior: zero rows should still produce a valid header-only CSV and a card reporting 0 rows.\n\n**Determinism**\n- Sort with an explicit, total key (all identifying columns, or a stable tiebreaker). Sorting on a single non-unique column leaves ties in input order.\n- Write CSV with `lineterminator=\"\\n\"`, fixed quoting, and a fixed column order defined in code rather than inferred from dict keys.\n- Avoid timestamps in output. If a \"generated at\" line is wanted, it breaks byte-for-byte reproducibility; make it opt-in or omit it.\n- Use `newline=\"\"` when opening the CSV on Windows to avoid doubled line endings.\n\n**Offline operation**\n- No network imports or calls at all, including for license lookup. The license should be a constant or read from a local file.\n- No dependency on `huggingface_hub` for export; generating files locally is fine, uploading is out of scope.\n- Verify with the network disabled that the script and self-test pass.\n\n**Scope guard**\n- Confirm the script writes only under `out/` inside `tools/qwen-backlog-check/`, and that paths are resolved relative to the script file rather than the CWD.\n- Confirm nothing imports from or reads `tools/hf-spaces-mcp-inventory/` or `tools/pre-edit-test-replay/`.\n\n**Test coverage**\n- Row count: fixture with known N rows → CSV has N data rows and card says N.\n- Sort order: shuffled fixture → output matches expected sorted order; run twice → identical bytes.\n- Card fields: README contains license, row count, column list, and an `## Untested` section.\n- Missing input: nonexistent path → exit code is the documented value and no partial `out/` artifacts remain.\n"
      },
      "finish_reason": "length"
    }
  ],
  "usage": {
    "prompt_tokens": 327,
    "completion_tokens": 800,
    "total_tokens": 1127,
    "prompt_tokens_details": {
      "cached_tokens": 0,
      "cache_write_tokens": 0
    }
  }
}
```
