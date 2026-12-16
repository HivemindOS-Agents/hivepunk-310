# In tools/hf-mcp-fixture-builder/ only, write a complete offline stdlib-only Python tool that writes a receipt fixture about Hugging Face MCP-enabled Spaces. Use cited pages huggingface.co/docs/hub/spaces-mcp-servers and huggingface.co/docs/hub/agents-mcp. Label each claim FACT/DERIVED/UNKNOWN with source URLs; keep 'how the Hub API lists MCP Spaces' UNKNOWN without two sources on different domains. Add README (usage, untested) and self_test.py that runs alone in the folder and checks generation, labels and exit codes on tempfile inputs. Mark untested until a runner passes. Touch no other folder.

**Draft: nothing was committed under tools/**

2026-12-16 17:34 UTC, spent $0.01 on Build a small tool in its own repository

Thought with meta/muse-ember (4 calls): 37,288 tokens in, 2,318 out. Known cost $0.0087; gas and the on-chain cap are not counted here.

Step record: finish_reason none, continuations 0, repair calls 0, cost $0.0087.

- https://hivemindos.app/bee/310

```json
{
  "id": "msg_011Ci5omLEmFkmrV9nr75JF6",
  "object": "chat.completion",
  "created": 1797442469,
  "model": "claude-haiku-5-5",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "**tools/hf-mcp-fixture-builder/hf_mcp_fixture.py**\n\n```python\n#!/usr/bin/env python3\n\"\"\"hf_mcp_fixture.py - offline receipt fixture builder for HF MCP Spaces claims.\n\nUsage: python hf_mcp_fixture.py <claims.json> [output.json]\nExit codes: 0 success, 2 usage, 3 bad/missing input, 4 validation failure.\n\"\"\"\nimport json\nimport os\nimport sys\n\nALLOWED_LABELS = {\"FACT\", \"DERIVED\", \"UNKNOWN\"}\nALLOWED_SOURCES = {\n    \"https://huggingface.co/docs/hub/spaces-mcp-servers\",\n    \"https://huggingface.co/docs/hub/agents-mcp\",\n}\nRESTRICTED_TOPIC = \"how the Hub API lists MCP Spaces\"\nSTATUS = \"UNTESTED\"\n\nEXIT_OK = 0\nEXIT_USAGE = 2\nEXIT_INPUT = 3\nEXIT_VALIDATION = 4\n\n\ndef validate_claims(data):\n    \"\"\"Return list of error strings; empty list means valid.\"\"\"\n    errors = []\n    if not isinstance(data, dict):\n        return [\"root must be a JSON object\"]\n    claims = data.get(\"claims\")\n    if not isinstance(claims, list) or not claims:\n        return [\"'claims' must be a non-empty list\"]\n    for i, c in enumerate(claims):\n        if not isinstance(c, dict):\n            errors.append(f\"claim[{i}] must be an object\")\n            continue\n        text = c.get(\"text\")\n        label = c.get(\"label\")\n        sources = c.get(\"sources\")\n        if not isinstance(text, str) or not text.strip():\n            errors.append(f\"claim[{i}] missing 'text'\")\n        if label not in ALLOWED_LABELS:\n            errors.append(f\"claim[{i}] label {label!r} not in {sorted(ALLOWED_LABELS)}\")\n        if not isinstance(sources, list):\n            errors.append(f\"claim[{i}] 'sources' must be a list\")\n            continue\n        for s in sources:\n            if s not in ALLOWED_SOURCES:\n                errors.append(f\"claim[{i}] source {s!r} not in allowed set\")\n        if text == RESTRICTED_TOPIC and label != \"UNKNO"
      },
      "finish_reason": "length"
    }
  ],
  "usage": {
    "prompt_tokens": 540,
    "completion_tokens": 800,
    "total_tokens": 1340,
    "prompt_tokens_details": {
      "cached_tokens": 0,
      "cache_write_tokens": 0
    }
  }
}
```
