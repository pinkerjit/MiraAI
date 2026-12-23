#!/usr/bin/env python3
"""Validate human-curated Meitei lexical words and prepare safe Mira import files.

This tool deliberately does not mine words from sentence corpora or invent
translations. Each CSV row must carry its own source URL, license and script.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

LICENSE_GROUPS = {
    "permissive": {
        "MIT": "MIT",
        "Apache-2.0": "Apache-2.0",
        "BSD-2-Clause": "BSD-2-Clause",
        "BSD-3-Clause": "BSD-3-Clause",
        "CC0-1.0": "CC0-1.0",
        "CC BY 4.0": "CC BY 4.0",
        "CC-BY-4.0": "CC BY 4.0",
    },
    "sharealike": {
        "CC BY-SA 4.0": "CC BY-SA 4.0",
        "CC-BY-SA-4.0": "CC BY-SA 4.0",
    },
}
SCRIPT_NAMES = {"Meitei Mayek", "Bengali script", "Romanized Manipuri"}
REQUIRED_COLUMNS = {
    "meitei_text", "english_text", "transliteration", "script",
    "category", "source", "license", "notes",
}
MAYEK = range(0xABC0, 0xAC00)
BENGALI = range(0x0980, 0x0A00)
LATIN_RE = re.compile(r"[A-Za-z]")


class LexiconValidationError(ValueError):
    pass


def _normalise(value: str) -> str:
    return unicodedata.normalize("NFC", value).strip()


def _has_codepoint(text: str, codepoints: range) -> bool:
    return any(ord(char) in codepoints for char in text)


def _validate_script(text: str, script: str, row_number: int) -> None:
    if script not in SCRIPT_NAMES:
        raise LexiconValidationError(
            f"row {row_number}: script must be one of {', '.join(sorted(SCRIPT_NAMES))}"
        )
    has_mayek = _has_codepoint(text, MAYEK)
    has_bengali = _has_codepoint(text, BENGALI)
    if script == "Meitei Mayek" and (not has_mayek or has_bengali):
        raise LexiconValidationError(f"row {row_number}: text does not match Meitei Mayek script")
    if script == "Bengali script" and (not has_bengali or has_mayek):
        raise LexiconValidationError(f"row {row_number}: text does not match Bengali script")
    if script == "Romanized Manipuri" and (not LATIN_RE.search(text) or has_mayek or has_bengali):
        raise LexiconValidationError(f"row {row_number}: text does not match Romanized Manipuri")


def _validate_source(source: str, row_number: int) -> str:
    parsed = urlparse(source)
    if parsed.scheme != "https" or not parsed.netloc:
        raise LexiconValidationError(f"row {row_number}: source must be a full HTTPS URL")
    return source


def validate_csv(path: str | Path) -> tuple[dict[str, list[dict]], dict]:
    groups: dict[str, list[dict]] = {"permissive": [], "sharealike": []}
    seen: set[tuple[str, str]] = set()
    license_counts: Counter[str] = Counter()
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or [])
        missing = sorted(REQUIRED_COLUMNS - columns)
        if missing:
            raise LexiconValidationError("CSV missing required columns: " + ", ".join(missing))
        for row_number, raw in enumerate(reader, start=2):
            row = {key: _normalise(raw.get(key) or "") for key in REQUIRED_COLUMNS}
            if not row["meitei_text"] or not row["english_text"]:
                raise LexiconValidationError(f"row {row_number}: Meitei and English text are required")
            if len(row["meitei_text"]) > 2000 or len(row["english_text"]) > 2000:
                raise LexiconValidationError(f"row {row_number}: text exceeds Mira's 2000-character limit")
            if not row["category"]:
                raise LexiconValidationError(f"row {row_number}: category is required")
            _validate_script(row["meitei_text"], row["script"], row_number)
            _validate_source(row["source"], row_number)
            canonical_license = None
            group = None
            for group_name, mapping in LICENSE_GROUPS.items():
                if row["license"] in mapping:
                    canonical_license = mapping[row["license"]]
                    group = group_name
                    break
            if canonical_license is None:
                raise LexiconValidationError(
                    f"row {row_number}: license '{row['license']}' is not on Mira's approved allowlist"
                )
            duplicate_key = (row["script"], row["meitei_text"].casefold())
            if duplicate_key in seen:
                raise LexiconValidationError(f"row {row_number}: duplicate word for script {row['script']}")
            seen.add(duplicate_key)
            notes = row["notes"]
            if group == "sharealike":
                notes = (notes + " " if notes else "") + (
                    "CC BY-SA 4.0: preserve attribution, indicate changes, and keep adaptations under ShareAlike terms."
                )
            groups[group].append({
                "entry_type": "word",
                "meitei_text": row["meitei_text"],
                "english_text": row["english_text"],
                "transliteration": row["transliteration"],
                "script": row["script"],
                "category": row["category"],
                "source": row["source"],
                "license": canonical_license,
                "review_status": "unreviewed",
                "notes": notes,
            })
            license_counts[canonical_license] += 1
    total = sum(len(items) for items in groups.values())
    if total == 0:
        raise LexiconValidationError("CSV contains no lexical entries")
    manifest = {
        "total_entries": total,
        "entry_type": "word",
        "review_status": "unreviewed",
        "groups": {name: len(items) for name, items in groups.items()},
        "licenses": dict(sorted(license_counts.items())),
        "scripts": dict(sorted(Counter(
            item["script"] for items in groups.values() for item in items
        ).items())),
        "source_csv": Path(path).name,
        "warning": "Human-curated source rows only. All entries require fluent-speaker review before trusted use.",
    }
    return groups, manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", help="Human-curated lexicon CSV")
    parser.add_argument("--output-dir", default="data/imported/lexicon")
    args = parser.parse_args()
    groups, manifest = validate_csv(args.csv_file)
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    for group, rows in groups.items():
        if rows:
            target = output / f"meitei_words_{group}.json"
            target.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"{target}: {len(rows):,} words")
    manifest_path = output / "meitei_words_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Validated {manifest['total_entries']:,} words. All are marked unreviewed.")


if __name__ == "__main__":
    main()
