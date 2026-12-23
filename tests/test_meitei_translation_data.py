import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_meitei_translation_data import (
    TranslationDataValidationError,
    validate_translation_files,
)


class MeiteiTranslationDataValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def row(self, **overrides):
        row = {
            "entry_type": "phrase",
            "meitei_text": "ꯃꯤꯇꯩ",
            "english_text": "Meitei",
            "transliteration": "",
            "script": "Meitei Mayek",
            "category": "translation / daily language",
            "source": "Hugging Face: DayanandaThokchom/english-TO-meitei-mayek",
            "license": "MIT",
            "review_status": "unreviewed",
            "notes": "Source corpus item",
        }
        row.update(overrides)
        return row

    def write_files(self, phrases=None, sentences=None):
        (self.root / "meitei_phrases_mit.json").write_text(
            json.dumps(phrases if phrases is not None else [self.row()]), encoding="utf-8"
        )
        sentence = self.row(entry_type="sentence", english_text="I am Meitei")
        (self.root / "meitei_sentences_mit.json").write_text(
            json.dumps(sentences if sentences is not None else [sentence]), encoding="utf-8"
        )

    def test_valid_files_create_hash_manifest_and_counts(self):
        self.write_files()
        manifest = validate_translation_files(self.root, expected_per_type=1)
        self.assertEqual(manifest["total_entries"], 2)
        self.assertEqual(manifest["counts"], {"phrase": 1, "sentence": 1})
        self.assertEqual(len(manifest["files"]["meitei_phrases_mit.json"]["sha256"]), 64)
        self.assertEqual(manifest["review_status"], "unreviewed")

    def test_rejects_bengali_text_in_mayek_file(self):
        self.write_files(phrases=[self.row(meitei_text="মৈতৈ")])
        with self.assertRaisesRegex(TranslationDataValidationError, "not consistently Meitei Mayek"):
            validate_translation_files(self.root, expected_per_type=1)

    def test_rejects_license_or_source_mismatch(self):
        self.write_files(phrases=[self.row(license="CC BY-NC 4.0")])
        with self.assertRaisesRegex(TranslationDataValidationError, "source/license"):
            validate_translation_files(self.root, expected_per_type=1)

    def test_rejects_reviewed_rows_from_bulk_import(self):
        self.write_files(phrases=[self.row(review_status="reviewed")])
        with self.assertRaisesRegex(TranslationDataValidationError, "remain unreviewed"):
            validate_translation_files(self.root, expected_per_type=1)

    def test_rejects_duplicate_parallel_pair(self):
        self.write_files(
            phrases=[self.row(), self.row()],
            sentences=[
                self.row(entry_type="sentence", english_text="I am Meitei"),
                self.row(entry_type="sentence", english_text="We are Meitei"),
            ],
        )
        with self.assertRaisesRegex(TranslationDataValidationError, "duplicate parallel pair"):
            validate_translation_files(self.root, expected_per_type=2)

    def test_rejects_wrong_entry_type(self):
        self.write_files(phrases=[self.row(entry_type="sentence")])
        with self.assertRaisesRegex(TranslationDataValidationError, "entry_type must be phrase"):
            validate_translation_files(self.root, expected_per_type=1)


if __name__ == "__main__":
    unittest.main()
