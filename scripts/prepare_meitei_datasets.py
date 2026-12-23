#!/usr/bin/env python3
"""Prepare only the MIT-licensed English–Meitei Mayek dataset for Mira.

The non-commercial UKC lexicon is intentionally not downloaded or imported.
"""
from __future__ import annotations
import argparse, json, re
from pathlib import Path

HF_REPO = "DayanandaThokchom/english-TO-meitei-mayek"
HF_LICENSE = "MIT"

def load_hf_pairs(limit: int):
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise SystemExit("Install optional dependency: pip install datasets") from exc
    try:
        ds = load_dataset(HF_REPO, split="train", token=True)
    except Exception as exc:
        raise SystemExit("Hugging Face access failed. Sign in, accept the dataset access conditions, and provide HF_TOKEN. Original error: " + str(exc)) from exc
    buckets = {"phrase": [], "sentence": []}
    seen = {"phrase": set(), "sentence": set()}
    for row in ds:
        en = str(row.get("english", "")).strip()
        mm = str(row.get("meitei_mayek", "")).strip()
        if not en or not mm:
            continue
        kind = "phrase" if len(re.findall(r"\\w+", en, flags=re.UNICODE)) <= 4 else "sentence"
        key = (en.casefold(), mm)
        if key in seen[kind]:
            continue
        seen[kind].add(key)
        buckets[kind].append({
            "entry_type": kind, "meitei_text": mm, "english_text": en,
            "transliteration": "", "script": "Meitei Mayek",
            "category": "translation / daily language",
            "source": "Hugging Face: " + HF_REPO, "license": HF_LICENSE,
            "review_status": "unreviewed",
            "notes": "MIT-licensed parallel-corpus item. Phrase/sentence class is a length-based heuristic; verify with fluent speakers."
        })
        if all(len(buckets[k]) >= limit for k in buckets):
            break
    for kind in buckets:
        if len(buckets[kind]) < limit:
            raise SystemExit(f"Only {len(buckets[kind])} unique {kind} items found; need {limit}. No entries were fabricated.")
    return buckets["phrase"][:limit], buckets["sentence"][:limit]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="data/imported")
    parser.add_argument("--limit", type=int, default=10000)
    args = parser.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    phrases, sentences = load_hf_pairs(args.limit)
    for name, rows in (("meitei_phrases_mit.json", phrases), ("meitei_sentences_mit.json", sentences)):
        path = out / name
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
        print(f"{path}: {len(rows):,} entries")

if __name__ == "__main__":
    main()
