# hf-mcp-spaces-inventory

opportunity: none

Stdlib-only Python tool that fetches public Hugging Face Spaces tagged `mcp-server` and writes a deterministic inventory CSV/JSON.

## What it does

- Requests `https://huggingface.co/api/spaces?filter=mcp-server&limit=100` with a `User-Agent` header (`hf-mcp-spaces-inventory/1.0 ...`).
- Follows `Link: <...>; rel="next"` pagination up to `--max-pages` (default 10).
- Retries HTTP 429 and 5xx up to `--retries` (default 3) extra attempts. A numeric `Retry-After` is honoured capped at 60s; otherwise backoff is 0.5, 1, 2, ... capped at 60s. Other 4xx are not retried.
- Refuses, with `FetchError` / exit 2:
  - a page whose JSON is not a list, or is invalid JSON;
  - a start or next URL that is not `https://huggingface.co/...` (foreign host or non-https);
  - a next URL already visited (looping pagination).
- `opener` and `sleep` are injectable in `fetch_spaces(...)` / `main(...)` for offline testing.
- Normalises Spaces: rows sorted by `id`; entries without a usable `id` are skipped/counted; duplicate ids keep greatest `lastModified`, then `likes`, then first; only the exact tag `mcp-server` is kept. CSV uses fixed LF columns; JSON uses sorted keys. Identical input gives byte-identical output.

## Usage

~~~bash
python3 fetch_inventory.py --csv-out inventory.csv --json-out inventory.json
python3 fetch_inventory.py --max-pages 3 --retries 2 --timeout 30
python3 fetch_inventory.py --start-url 'https://huggingface.co/api/spaces?filter=mcp-server&limit=100' --csv-out out.csv --json-out out.json
~~~

Programmatic:

~~~python
import fetch_inventory
raw = fetch_inventory.fetch_spaces(max_pages=5)  # inject opener=/sleep= to fake it
inv = fetch_inventory.build_inventory(raw)
fetch_inventory.write_inventory(inv, "inventory.csv", "inventory.json")
~~~

## Test

~~~bash
python3 self_test.py   # no arguments, no network
~~~

`self_test.py` uses a fake opener and recorded fake sleeps. It covers 3-page pagination and request order, User-Agent, page cap, 429 (Retry-After) and 503 retries, exhausted retries, no-retry 404, refusal of foreign/looping/non-list/invalid-JSON/initial-foreign pages, and exact CSV/JSON output files via the API and CLI `main()`.

## UNTESTED

Live fetch is **UNTESTED**: no run in this step contacted `https://huggingface.co`. Live `Link` header format, pagination cursors, rate-limit behaviour, and API shape drift are unconfirmed. Only the offline fake-opener paths in `self_test.py` are exercised. CSV columns: `id,author,sdk,pipeline_tag,tags,likes,downloads,createdAt,lastModified,private,space_url` (tags joined with `;`).
