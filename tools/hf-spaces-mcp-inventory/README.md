# hf-spaces-mcp-inventory

opportunity: none

Offline, stdlib-only inventory of Hugging Face Spaces and their MCP endpoints. Reads HF-API-style or simplified JSON, CSV, or Markdown/text containing `hf.space` links; normalises name/id, SDK, runtime stage/hardware, likes/downloads, last-modified; infers MCP candidates (`/mcp`, `/sse`, `/gradio`) and classifies each space as `mcp_ready`, `mcp_candidate`, or `no_mcp`. No network by default; input files are data only.

## Usage

~~~
python3 hf_spaces_mcp_inventory.py spaces.json
python3 hf_spaces_mcp_inventory.py spaces.csv --format csv --output out.csv
python3 hf_spaces_mcp_inventory.py spaces.json --summary --json
python3 hf_spaces_mcp_inventory.py spaces.json --mcp-only
python3 hf_spaces_mcp_inventory.py --sample
# v2 filters / sorting (offline, applied after parsing, before output/summary):
python3 hf_spaces_mcp_inventory.py spaces.json --status mcp_candidate
python3 hf_spaces_mcp_inventory.py spaces.json --min-likes 5 --min-downloads 10
python3 hf_spaces_mcp_inventory.py spaces.json --sort likes --limit 10
python3 hf_spaces_mcp_inventory.py spaces.json --sort name
python3 hf_spaces_mcp_inventory.py spaces.json --sort downloads --status mcp_ready --summary
~~~

Exit 0 on success; exit 2 with a clear stderr message and no output file for missing/unreadable input or invalid `--min-likes`/`--min-downloads`/`--limit` values.

## What is untested

- v2 (`--status`, `--min-likes`, `--min-downloads`, `--sort`, `--limit`, `filter_inventory`) was written without being executed by its author; only the host runner's self-test result in this folder is proof of a pass.
- Untested against live Hugging Face Spaces or network MCP checks: classification is offline inference only, not a live probe.
- Untested: very large inputs and non-UTF-8 input files.
