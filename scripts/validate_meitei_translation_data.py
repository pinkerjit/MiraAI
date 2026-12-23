#!/usr/bin/env python3
"""Validate prepared MIT English–Meitei Mayek parallel-corpus JSON files."""
from __future__ import annotations

import argparse
import hashlib
import json
import unicodedata
from collections import Counter
from pathlib import Path

EXPECTED_SOURCE = "Hugging Face: DayanandaThokchom/english-TO-meitei-mayek"
EXPECTED_LICENSE = "MIT"
MAYEK = range(0xABC0, 0xAC00)
BENGALI = range(0x0980, 0x0A00)
FILES = {"phrase": "meitei_phrases_mit.json", "sentence": "meitei_sentences_mit.json"}


class TranslationDataValidationError(ValueError):
    """Raised when a prepared parallel-corpus file is unsafe to import."""


def _normalise(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).split())


def validate_translation_files(directory: str | Path, expected_per_type: int = 10000):
    root = Path(directory)
    manifest = {
        "source": EXPECTED_SOURCE,
        "license": EXPECTED_LICENSE,
        "review_status": "unreviewed",
        "expected_per_type": expected_per_type,
        "files": {},
        "counts": {},
        "total_entries": 0,
        "warning": "Prepared parallel-corpus data is not a validated dictionary. Phrase/sentence classification is heuristic and every entry requires fluent-speaker review.",
    }
    seen = set()
    for entry_type, filename in FILES.items():
        path = root / filename
        if not path.is_file():
            raise TranslationDataValidationError(f"missing required file: {filename}")
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise TranslationDataValidationError(f"{filename}: invalid UTF-8 JSON: {exc}") from exc
        if not isinstance(rows, list):
            raise TranslationDataValidationError(f"{filename}: top-level JSON must be an array")
        if len(rows) != expected_per_type:
            raise TranslationDataValidationError(
                f"{filename}: expected {expected_per_type} {entry_type} rows, found {len(rows)}"
            )
        for index, row in enumerate(rows, start=1):
            prefix = f"{filename} row {index}"
            if not isinstance(row, dict):
                raise TranslationDataValidationError(f"{prefix}: each entry must be an object")
            for field in ("entry_type", "meitei_text", "english_text", "script",
                          "source", "license", "review_status"):
                if not isinstance(row.get(field), str) or not row[field].strip():
                    raise TranslationDataValidationError(f"{prefix}: {field} is required")
            meitei = _normalise(row["meitei_text"])
            english = _normalise(row["english_text"])
            if row["entry_type"] != entry_type:
                raise TranslationDataValidationError(f"{prefix}: entry_type must be {entry_type}")
            if row["script"] != "Meitei Mayek":
                raise TranslationDataValidationError(f"{prefix}: script must be Meitei Mayek")
            if row["license"] != EXPECTED_LICENSE or row["source"] != EXPECTED_SOURCE:
                raise TranslationDataValidationError(f"{prefix}: source/license does not match approved MIT dataset")
            if row["review_status"] != "unreviewed":
                raise TranslationDataValidationError(f"{prefix}: imported rows must remain unreviewed")
            if not any(ord(ch) in MAYEK for ch in meitei) or any(ord(ch) in BENGALI for ch in meitei):
                raise TranslationDataValidationError(f"{prefix}: meitei_text is not consistently Meitei Mayek")
            if not english or not meitei or len(english) > 2000 or len(meitei) > 2000:
                raise TranslationDataValidationError(f"{prefix}: text is empty or exceeds 2000 characters")
            key = (entry_type, english.casefold(), meitei)
            if key in seen:
                raise TranslationDataValidationError(f"{prefix}: duplicate parallel pair")
            seen.add(key)
        raw = path.read_bytes()
        manifest["files"][filename] = {
            "sha256": hashlib.sha256(raw).hexdigest(),
            "entries": len(rows),
        }
        manifest["counts"][entry_type] = len(rows)
        manifest["total_entries"] += len(rows)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", default="data/imported")
    parser.add_argument("--expected-per-type", type=int, default=10000)
    parser.add_argument("--manifest", default="data/imported/meitei_translation_manifest.json")
    args = parser.parse_args()
    if args.expected_per_type < 1:
        parser.error("--expected-per-type must be at least 1")
    manifest = validate_translation_files(args.input_dir, args.expected_per_type)
    target = Path(args.manifest)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Validated {manifest['total_entries']:,} MIT parallel-corpus records; all remain unreviewed.")
    print(f"Manifest: {target}")


if __name__ == "__main__":
    main()
