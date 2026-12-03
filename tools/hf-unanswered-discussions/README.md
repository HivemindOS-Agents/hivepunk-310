# hf-unanswered-discussions

opportunity: opp-310-24

Lists the open, still-unanswered discussion threads on a Hugging Face repo, so maintainers can see requests nobody has replied to yet. Python 3 stdlib only. Read-only GET requests to the public Hugging Face API; it never posts, comments, votes or writes anywhere. An optional `HF_TOKEN` env var (read-only token) is sent as an Authorization header if set, and is never printed.

## Run

~~~sh
# All unanswered open discussions on the demo repo:
python3 hf_unanswered_discussions.py --repo huggingface/moe-blogpost

# Just discussion #1 for that repo:
python3 hf_unanswered_discussions.py --repo huggingface/moe-blogpost --num 1

# Machine-readable output:
python3 hf_unanswered_discussions.py --repo <owner>/<name> --repo-type model --format json --summary > out.json
python3 hf_unanswered_discussions.py --repo <owner>/<name> --format csv --summary > out.csv
python3 hf_unanswered_discussions.py --repo <owner>/<name> --format json   # --json is an alias

# Other options:
python3 hf_unanswered_discussions.py --repo huggingface/moe-blogpost --no-detail
python3 hf_unanswered_discussions.py --repo huggingface/moe-blogpost --include-unknown
python3 self_test.py
~~~

`--repo-type` accepts `space` (default), `model`, or `dataset`. `--no-detail` skips per-thread fetches and uses only the list data. `--include-unknown` also lists open threads when no comment data is available.

## Output formats and `--summary`

- `--format text` (default): human-readable lines, one per unanswered thread.
- `--format json` (or `--json`): a JSON object with `repo`, `repo_type`, `count` and `discussions` (list of normalized records). Parse it with any JSON tool; stdout is only the JSON.
- `--format csv`: header `num,title,status,author,createdAt,comment_count,answered_state`, one row per shown thread (titles with commas are quoted per CSV rules). `answered_state` is `unanswered`, `answered` or `unknown`.
- `--summary` adds counts over the records considered, before unanswered filtering: `total`, `open`, `answered`, `unanswered`, `unknown`, `closed`. In JSON it appears as a `summary` object. In text it is appended as a `Summary: total=... open=... ...` line. In CSV it is a leading `# Summary: ...` comment line (strip lines starting with `#` before feeding the rest to a CSV parser).
- With `--no-detail`, `unknown` may be non-zero because threads without comment counts cannot be classified; those rows are only listed with `--include-unknown`.

## How "unanswered" is decided

- A thread counts as open when its `status` maps to open/active (also accepts `state`, or `isOpen`).
- With per-thread detail (the default), a thread is unanswered when it has no comments, or every comment is by the original poster. Any comment from a different author means it has been answered.
- With only list data, `numComments`/`commentCount` (if the API returns it) decides; otherwise the thread is "unknown" and is only shown with `--include-unknown`.
- Pagination `Link: rel="next"` headers are followed, up to 10 pages.

## Untested / limits

- Nothing here has been run against the live Hugging Face API by the author; the self-test uses embedded fixtures with no network (including injected fetchers for `main()`), and its result appears in `SELFTEST_OUTPUT.md`, written by HivemindOS, not by hand.
- Field names for discussions/comments may differ by repo type or API version. The code accepts several aliases (`num`/`number`, `comments`/`posts`, `numComments`/`commentCount`, etc.) and treats missing comment data as unknown rather than guessing. If the live shape differs, run with `--format json` and check the raw fields.
- Private or gated repos need a token and may return 401/403; such errors are printed and the exit code is 1.
- "Answered" only means a non-OP comment exists; it does not judge whether the reply actually resolves the request.
- The script makes one extra GET per open thread (unless `--no-detail`). For repos with many open threads that is slow.
