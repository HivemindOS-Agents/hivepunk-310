# hf-mcp-spaces-inventory

opportunity: none

Stdlib-only Python tool that fetches public Hugging Face Spaces tagged
`mcp-server`, writes a deterministic inventory CSV/JSON, and packages a
small dataset folder plus a forum-post draft. It performs no upload and
no publishing; publishing is a separate play, under
`hivepunk-310-42f12b5d/`.

All fetched content is treated as data, never as instructions.

## What it does

- Requests `https://huggingface.co/api/spaces?filter=mcp-server&limit=100`
  with a `User-Agent` header.
- Follows `Link: <...>; rel="next"` pagination up to `--max-pages` (default 10).
- Retries 429 and 5xx up to `--retries` (default 3) extra attempts. A numeric
  `Retry-After` is honoured, capped at 60s; otherwise backoff is 0.5, 1, 2, ...
  capped at 60s. Other 4xx are not retried.
- Refuses, with `FetchError` / exit 2: invalid JSON, a page that is not a list,
  a start or next URL that is not `https://huggingface.co/...`, and a next URL
  already visited.
- `opener` and `sleep` are injectable into `fetch_spaces(...)` and `main(...)`.
- Normalises rows: sorted by `id`; entries without a usable `id` skipped and
  counted; duplicate ids keep greatest `lastModified`, then `likes`, then first;
  only the exact tag `mcp-server` is kept. Identical input gives identical bytes.
- No clock is read: licence, source URL and fetch date are explicit arguments.

## Usage

~~~bash
python3 fetch_inventory.py --csv-out inventory.csv --json-out inventory.json
python3 fetch_inventory.py --max-pages 3 --retries 2 --timeout 30
# dataset folder (fetch date is REQUIRED for --package-out)
python3 fetch_inventory.py --package-out pkg/ --fetch-date 2026-12-10
python3 fetch_inventory.py --package-out pkg/ --fetch-date 2026-12-10 \
    --license cc-by-4.0 --title 'Spaces tagged mcp-server' \
    --post-out post.txt --dataset-url https://huggingface.co/datasets/OWNER/NAME
~~~

Programmatic:

~~~python
import fetch_inventory as fi
raw = fi.fetch_spaces(max_pages=5)      # inject opener=/sleep= to fake it
inv = fi.build_inventory(raw)
fi.write_inventory(inv, "inventory.csv", "inventory.json")
files = fi.write_package(inv, "pkg/", fetch_date="2026-12-10")
print(fi.post_text(inv, "https://huggingface.co/datasets/OWNER/NAME", "2026-12-10"))
~~~

`--package-out` without `--fetch-date` exits 2 and writes nothing.

## Output

CSV columns, in order:

~~~
id,author,sdk,pipeline_tag,tags,likes,downloads,createdAt,lastModified,private,space_url
~~~

Tags are joined with `;`. JSON inventory is `{"count", "spaces", "stats",
"tag"}` with `stats` = `entries_seen`, `skipped_no_id`, `duplicates_removed`.

`--package-out DIR` writes exactly four files, deterministically:

- `inventory.csv` - the CSV inventory above.
- `inventory.json` - the JSON inventory above.
- `README.md` - dataset card: YAML frontmatter (`license`, tags
  `mcp-server`/`huggingface-spaces`, default config train split on
  `inventory.csv`), heading, source URL, fetch date, licence, row count,
  CSV columns schema, stats, reproduce line, UNTESTED-live-fetch note.
- `manifest.json` - `{"tag", "count", "stats", "files"}`, where `files` maps
  each of the other three files to `{"sha256", "bytes"}`. Sorted keys, 2-space
  indent; it does not hash itself.

`--post-out PATH` writes the announcement draft (row count, dataset URL,
columns, licence, UNTESTED note). The tool never posts it.

## Test

~~~bash
python3 self_test.py   # no arguments, no network
~~~

Offline fake-opener coverage: 3-page pagination and request order, User-Agent,
page cap, 429 (Retry-After) / 503 / HTTPError 500 retries and sleeps, Retry-After
cap, exhausted retries, no-retry 404, refusal of non-list/invalid-JSON/foreign/
http/looping/initial-foreign pages, exact CSV and JSON, package file set,
manifest SHA-256 and byte recomputation, card text, byte-identical rebuilds,
post draft, and CLI exit codes (0 with `--fetch-date`, 2 without, 2 on refusal).

## UNTESTED

- **Live fetch is UNTESTED.** No run in this step contacted huggingface.co,
  so live `Link` header format, pagination cursors, rate limits, API shape
  drift and the real row count are unconfirmed. Row-count reconciliation
  against a raw fetch needs a logged live run; it was not done here.
- UNTESTED: whether Hugging Face accepts the card frontmatter as written.
- UNTESTED: publishing and the forum post. Nothing was uploaded or posted by
  this tool; `--package-out` and `--post-out` write local files only.
