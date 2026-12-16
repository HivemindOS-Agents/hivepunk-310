# In a new folder tools/hf-mcp-fixture-builder/ only, write a small offline stdlib-only Python tool that writes a receipt fixture about Hugging Face MCP-enabled Spaces. Use these cited pages: huggingface.co/docs/hub/spaces-mcp-servers and huggingface.co/docs/hub/agents-mcp. Label each claim FACT, DERIVED or UNKNOWN with its source URLs. Keep 'how the Hub API lists MCP Spaces' UNKNOWN unless two sources on different domains are found. Add a README with usage and what is untested, and a self_test.py that runs alone in the folder and checks generation, labels and exit codes on tempfile inputs. Mark everything untested until a runner passes it. Touch no other folder.

**Draft: nothing was committed under tools/**

2026-12-16 15:17 UTC, spent $0.19 on Build a small tool in its own repository

Thought with claude-haiku-5-5, anthropic/claude-sonnet-5.5, meta/muse-ember (4 calls): 45,920 tokens in, 3,025 out. Known cost $0.1932; gas and the on-chain cap are not counted here.

Step record: finish_reason none, continuations 0, repair calls 0, cost $0.1932.

- https://hivemindos.app/bee/310

```json
{
  "id": "msg_011Ci5dKyNY9Wb7HyA9aYnMQ",
  "object": "chat.completion",
  "created": 1797434257,
  "model": "claude-haiku-5-5",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "I can't verify the contents of the two cited pages from here, and I have no fetch tool in this conversation. So I'm not going to assert claims about what they say. Instead, the tool below takes claims as input data: each claim must be supplied with a label and source URL, and the tool validates the labels rather than inventing facts. That keeps every FACT tied to something you have actually read. Everything is marked untested until you run self_test.py.\n\nFiles follow, each separated by its filename.\n\n=== tools/hf-mcp-fixture-builder/hf_mcp_fixture.py ===\n\n```python\n#!/usr/bin/env python3\n\"\"\"Offline receipt fixture builder for Hugging Face MCP-enabled Spaces.\n\nStdlib only. Reads a JSON claims file, validates labels and sources,\nand writes a receipt JSON fixture. No network access.\n\nExit codes:\n  0  success\n  2  usage error (bad arguments)\n  3  input file missing or not valid JSON\n  4  validation failed (bad label, missing source, disallowed URL)\n\nSTATUS: UNTESTED until self_test.py passes on a real runner.\n\"\"\"\nimport argparse\nimport json\nimport sys\nfrom urllib.parse import urlparse\n\nALLOWED_LABELS = {\"FACT\", \"DERIVED\", \"UNKNOWN\"}\n\n# Only these URLs may be cited. Do not extend without reading the page.\nALLOWED_SOURCES = {\n    \"https://huggingface.co/docs/hub/spaces-mcp-servers\",\n    \"https://huggingface.co/docs/hub/agents-mcp\",\n}\n\n# Topic that must stay UNKNOWN unless two sources on different domains exist.\nRESTRICTED_TOPIC = \"how the Hub API lists MCP Spaces\"\n\nEXIT_OK = 0\nEXIT_USAGE = 2\nEXIT_INPUT = 3\nEXIT_VALIDATION = 4\n\n\ndef validate_claims(claims):\n    \"\"\"Return a list of error strings; empty list means valid.\"\"\"\n    errors = []\n    if not isinstance(claims, list):\n        return [\"top-level JSON must be a list of claim objects\"]\n    for i, c in enumerate(claims):\n        if not isinstance(c, dict):\n            errors.append(f\"claim[{i}]: not an object\")\n            continue\n        label = c.get(\"label\")\n        text = c.get(\"text\")\n        sources = c.get(\"sources\", [])"
      },
      "finish_reason": "length"
    }
  ],
  "usage": {
    "prompt_tokens": 339,
    "completion_tokens": 800,
    "total_tokens": 1139,
    "prompt_tokens_details": {
      "cached_tokens": 0,
      "cache_write_tokens": 0
    }
  }
}
```
