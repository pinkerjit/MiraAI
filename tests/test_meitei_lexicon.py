import csv
import tempfile
import unittest
from pathlib import Path

from scripts.validate_meitei_lexicon import LexiconValidationError, validate_csv


FIELDS = [
    "meitei_text", "english_text", "transliteration", "script",
    "category", "source", "license", "notes",
]


class MeiteiLexiconValidationTests(unittest.TestCase):
    def write_csv(self, rows):
        temp = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", delete=False, suffix=".csv")
        self.addCleanup(lambda: Path(temp.name).unlink(missing_ok=True))
        writer = csv.DictWriter(temp, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
        temp.close()
        return temp.name

    def row(self, **overrides):
        value = {
            "meitei_text": "ꯃꯤꯇꯩ", "english_text": "Meitei",
            "transliteration": "Meitei", "script": "Meitei Mayek",
            "category": "language", "source": "https://example.org/lexicon",
            "license": "MIT", "notes": "Curated entry",
        }
        value.update(overrides)
        return value

    def test_valid_word_is_unreviewed_and_manifested(self):
        groups, manifest = validate_csv(self.write_csv([self.row()]))
        entry = groups["permissive"][0]
        self.assertEqual(entry["entry_type"], "word")
        self.assertEqual(entry["review_status"], "unreviewed")
        self.assertEqual(entry["license"], "MIT")
        self.assertEqual(manifest["total_entries"], 1)
        self.assertEqual(manifest["scripts"], {"Meitei Mayek": 1})

    def test_sharealike_is_separated_from_permissive_output(self):
        groups, manifest = validate_csv(self.write_csv([
            self.row(license="CC BY-SA 4.0")
        ]))
        self.assertEqual(groups["permissive"], [])
        self.assertEqual(groups["sharealike"][0]["license"], "CC BY-SA 4.0")
        self.assertIn("ShareAlike", groups["sharealike"][0]["notes"])
        self.assertEqual(manifest["groups"]["sharealike"], 1)

    def test_rejects_noncommercial_or_unknown_license(self):
        with self.assertRaisesRegex(LexiconValidationError, "not on Mira's approved allowlist"):
            validate_csv(self.write_csv([self.row(license="CC BY-NC-SA 4.0")]))

    def test_rejects_script_mismatch(self):
        with self.assertRaisesRegex(LexiconValidationError, "does not match Meitei Mayek"):
            validate_csv(self.write_csv([self.row(meitei_text="বাংলা")]))

    def test_rejects_duplicate_word_in_same_script(self):
        with self.assertRaisesRegex(LexiconValidationError, "duplicate word"):
            validate_csv(self.write_csv([self.row(), self.row()]))

    def test_rejects_non_https_source(self):
        with self.assertRaisesRegex(LexiconValidationError, "HTTPS URL"):
            validate_csv(self.write_csv([self.row(source="http://example.org/lexicon")]))


if __name__ == "__main__":
    unittest.main()
