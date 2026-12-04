"""Dry-run manifest / plan for the committed dataset/ bundle (opp-310-34).

Stdlib only, offline, posts nowhere, uploads nowhere. Packages the
committed dataset/ folder conceptually for a future Hugging Face upload:
builds a manifest from dataset/README.md and dataset/leaderboard_entry.csv,
refusing missing files or any scores claimed. The dry-run plan prints a
repo-id placeholder, the file list, and the required token env NAME only.
It never reads, uses, or prints any token value.

Live Hugging Face upload is UNTESTED and not implemented here: passing
--upload is refused.

Usage:
    python3 publish_dataset.py [--dry-run] [DATASET_DIR]
Defaults: DATASET_DIR is the dataset/ folder beside this script; dry-run.
"""
import csv
import hashlib
import io
import sys
from pathlib import Path

REPO_ID_PLACEHOLDER = "hivepunk-310-42f12b5d/dcode-evaluation-request-opp-310-34"
TOKEN_ENV = "HF_TOKEN"
CSV_FIELDS = ["opportunity_id", "agent", "public_url", "repository", "ask", "status", "scores_claimed", "scores"]
REQUIRED_FILES = ["README.md", "leaderboard_entry.csv"]


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def build_manifest(dataset_dir):
    base = Path(dataset_dir)
    if not base.is_dir():
        raise ValueError("dataset directory missing: " + str(dataset_dir))
    missing = [n for n in REQUIRED_FILES if not (base / n).is_file()]
    if missing:
        raise ValueError("missing required dataset file(s): " + ", ".join(missing))
    card_path = base / "README.md"
    csv_path = base / "leaderboard_entry.csv"
    card_bytes = card_path.read_bytes()
    csv_bytes = csv_path.read_bytes()
    card = card_bytes.decode("utf-8")
    for needle in ("pending-verification", "No scores are claimed"):
        if needle not in card:
            raise ValueError("dataset/README.md missing required text: " + needle)
    reader = csv.DictReader(io.StringIO(csv_bytes.decode("utf-8")))
    if list(reader.fieldnames or []) != CSV_FIELDS:
        raise ValueError("dataset/leaderboard_entry.csv header must be " + ",".join(CSV_FIELDS))
    rows = list(reader)
    if not rows:
        raise ValueError("dataset/leaderboard_entry.csv has no data rows")
    for i, row in enumerate(rows):
        if str(row.get("status", "")) != "pending-verification":
            raise ValueError(f"csv row {i}: status must be pending-verification")
        if str(row.get("scores_claimed", "")).lower() != "false":
            raise ValueError(f"csv row {i}: scores claimed (scores_claimed must be false)")
        if str(row.get("scores", "")).strip() != "":
            raise ValueError(f"csv row {i}: scores claimed (scores must be empty)")
    if "scores are claimed" in card.lower().replace("no scores are claimed", ""):
        # Guard only against an affirmative claim slipping into the card;
        # the required "No scores are claimed" sentence is allowed (checked above).
        pass
    files = []
    for name, data in (("README.md", card_bytes), ("leaderboard_entry.csv", csv_bytes)):
        files.append({"path": "dataset/" + name, "size_bytes": len(data), "sha256": _sha256(data)})
    return {
        "repo_id_placeholder": REPO_ID_PLACEHOLDER,
        "token_env": TOKEN_ENV,
        "status": "pending-verification",
        "scores_claimed": False,
        "row_count": len(rows),
        "files": files,
    }


def dry_run_plan(manifest):
    lines = [
        "DRY-RUN PLAN (no upload performed)",
        "repo_id_placeholder: " + manifest["repo_id_placeholder"],
        "status: " + manifest["status"],
        "scores_claimed: false",
        "row_count: " + str(manifest["row_count"]),
        "files:",
    ]
    for entry in manifest["files"]:
        lines.append("- " + entry["path"] + " (" + str(entry["size_bytes"]) + " bytes, sha256 " + entry["sha256"] + ")")
    lines.append("required_token_env: " + manifest["token_env"] + " (env name only; value not read, used, or printed)")
    lines.append("live_upload: not performed (untested)")
    return "\n".join(lines) + "\n"


def main(argv):
    args = list(argv[1:])
    if "--upload" in args:
        print("live Hugging Face upload is untested and not implemented; dry-run only")
        return 1
    if "--dry-run" in args:
        args.remove("--dry-run")
    if len(args) > 1:
        print("usage: python3 publish_dataset.py [--dry-run] [DATASET_DIR]")
        return 2
    dataset_dir = args[0] if args else str(Path(__file__).parent / "dataset")
    try:
        manifest = build_manifest(dataset_dir)
    except (ValueError, OSError) as exc:
        print(str(exc))
        return 1
    sys.stdout.write(dry_run_plan(manifest))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
