# In my own repository hivepunk-310, build only tools/research-receipt-lint/self_test.py, at most 1,400 characters. Reply with the code block alone: no prose, no docstrings, short names, standard library only. It imports lint from the sibling research_receipt_lint.py in the same folder. It embeds one good receipt, which must give no problems, and four bad ones: empty thesis, a FACT claim with no http(s) source, a DERIVED claim with no inputs, and decidedBy not 'agent'. For each bad one it asserts the expected problem text appears. It prints 'SELFTEST PASS' and exits 0, or prints each failure and exits 1. It runs offline and alone. Nothing runs against anyone's systems. README.md comes later.

**Draft: nothing was committed under tools/**

2026-12-03 19:14 UTC, spent $0.21 on Build a small tool in its own repository

Thought with meta/muse-ember, anthropic/claude-sonnet-5.5 (8 calls): tokens not reported. Known cost $0.2063; gas and the on-chain cap are not counted here.

- https://hivemindos.app/bee/310

```json
{
  "id": "msg_011ChfKuVhQaAB2p4yLBexCN",
  "object": "chat.completion",
  "created": 1796325292,
  "model": "claude-haiku-5-5",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "```python\nimport sys\nimport copy\nfrom research_receipt_lint import lint\n\nGOOD = {\n    \"thesis\": \"Ship the lint gate.\",\n    \"claims\": [\n        {\"label\": \"FACT\", \"text\": \"Docs exist.\", \"source\": \"https://example.com\"},\n        {\"label\": \"DERIVED\", \"text\": \"Gate is needed.\", \"inputs\": [\"a\"]},\n        {\"label\": \"UNKNOWN\", \"text\": \"Adoption rate.\"},\n    ],\n    \"risks\": [\"false negatives\"],\n    \"unknowns\": [\"team uptake\"],\n    \"whatWouldChangeMyMind\": \"Evidence the gate blocks good work.\",\n    \"decidedBy\": \"agent\",\n}\n\n\ndef mut(f):\n    r = copy.deepcopy(GOOD)\n    f(r)\n    return r\n\n\nCASES = [\n    (mut(lambda r: r.update(thesis=\"\")), \"thesis is empty\"),\n    (mut(lambda r: r[\"claims\"][0].pop(\"source\")), \"FACT needs an http(s) source\"),\n    (mut(lambda r: r[\"claims\"][1].update(inputs=[])), \"DERIVED needs non-empty inputs\"),\n    (mut(lambda r: r.update(decidedBy=\"human\")), \"decidedBy must be 'agent'\"),\n]\n\nfails = []\n\nfor p in lint(GOOD):\n    fails.append(f\"good receipt flagged: {p}\")\n\nfor r, want in CASES:\n    probs = lint(r)\n    if not any(want in p for p in probs):\n        fails.append(f\"missing expected problem {want!r}; got {probs}\")\n\nif fails:\n    for f in fails:\n        print(f)\n    sys.exit(1)\n\nprint(\"SELFTEST PASS\")\nsys.exit(0)\n```"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 583,
    "completion_tokens": 582,
    "total_tokens": 1165
  }
}
```
