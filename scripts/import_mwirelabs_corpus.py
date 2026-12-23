#!/usr/bin/env python3
"""Stream the CC BY-SA MWirelabs Meitei corpus into a running Mira instance.

Run on a trusted machine/server that can reach Mira. The source is Bengali-script
Meitei and stays labelled separately from the Meitei Mayek translation corpus.
"""
from __future__ import annotations
import argparse
import base64
import json
import os
import urllib.error
import urllib.request

REPO = "MWirelabs/meitei-monolingual-corpus"
LICENSE = "CC BY-SA 4.0"
SOURCE_URL = "https://huggingface.co/datasets/MWirelabs/meitei-monolingual-corpus"

def post_batch(base_url: str, username: str, password: str, rows: list[dict]) -> dict:
    token = base64.b64encode(f"{username}:{password}".encode()).decode()
    request = urllib.request.Request(
        base_url.rstrip("/") + "/api/admin/language-dataset/import",
        data=json.dumps(rows, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Basic {token}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Mira import failed ({exc.code}): {detail}") from exc

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mira-url", default=os.getenv("MIRA_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--username", default=os.getenv("MIRA_ADMIN_USERNAME"))
    parser.add_argument("--password", default=os.getenv("MIRA_ADMIN_PASSWORD"))
    parser.add_argument("--batch-size", type=int, default=250)
    parser.add_argument("--limit", type=int, default=0, help="Optional row limit; 0 imports the full source split.")
    args = parser.parse_args()
    if not args.username or not args.password:
        parser.error("Set MIRA_ADMIN_USERNAME and MIRA_ADMIN_PASSWORD or pass both options.")
    if not 1 <= args.batch_size <= 500:
        parser.error("--batch-size must be between 1 and 500.")

    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise SystemExit("Install dependencies with: pip install datasets") from exc

    dataset = load_dataset(REPO, split="train", streaming=True)
    batch: list[dict] = []
    total = inserted = skipped = 0
    for row in dataset:
        text = str(row.get("text", "")).strip()
        if not text:
            continue
        batch.append({
            "entry_type": "sentence",
            "meitei_text": text,
            "english_text": "[Monolingual corpus; no English translation supplied]",
            "transliteration": "",
            "script": "Bengali script",
            "category": "monolingual corpus",
            "source": f"{REPO} ({SOURCE_URL})",
            "license": LICENSE,
            "review_status": "unreviewed",
            "notes": "MWirelabs Meitei Monolingual Corpus. CC BY-SA 4.0. Preserve attribution; identify changes and keep adaptations under ShareAlike terms. Imported as supplied; native-speaker review required.",
        })
        target = min(args.batch_size, args.limit - total) if args.limit else args.batch_size
        if len(batch) >= target:
            batch = batch[:target]
            result = post_batch(args.mira_url, args.username, args.password, batch)
            total += result["received"]
            inserted += result["inserted"]
            skipped += result["skipped"]
            print(f"Processed {total:,}; inserted {inserted:,}; duplicates skipped {skipped:,}", flush=True)
            batch = []
            if args.limit and total >= args.limit:
                break
    if batch and (not args.limit or total < args.limit):
        if args.limit:
            batch = batch[: max(0, args.limit - total)]
        if batch:
            result = post_batch(args.mira_url, args.username, args.password, batch)
            total += result["received"]
            inserted += result["inserted"]
            skipped += result["skipped"]
    print(f"Finished. Processed {total:,}; inserted {inserted:,}; duplicates skipped {skipped:,}.")
    print("All records remain unreviewed. Keep CC BY-SA content and adaptations separately identified.")

if __name__ == "__main__":
    main()
