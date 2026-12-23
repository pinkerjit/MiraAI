import unittest

from meitei_translation import translate_english_segments


class MeiteiTranslationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.entries = [{
            "entry_type": "phrase",
            "english_text": "good morning",
            "meitei_text": "ꯈꯨꯔꯨꯝꯖꯔꯤ",
            "transliteration": "khurumjari",
            "script": "Meitei Mayek",
            "source": "MIT test corpus",
            "license": "MIT",
            "review_status": "reviewed",
        }]

    def test_phrase_match_preserves_surrounding_punctuation(self):
        result = translate_english_segments(
            '"good morning!"', self.entries, "Meitei Mayek"
        )
        self.assertEqual(result["result"], '"ꯈꯨꯔꯨꯝꯖꯔꯤ!"')

    def test_phrase_does_not_match_across_comma(self):
        result = translate_english_segments(
            "good, morning", self.entries, "Meitei Mayek"
        )
        self.assertIsNone(result)

    def test_phrase_does_not_match_across_newline(self):
        result = translate_english_segments(
            "good\nmorning", self.entries, "Meitei Mayek"
        )
        self.assertIsNone(result)

    def test_whitespace_phrase_match_still_works(self):
        result = translate_english_segments(
            "GOOD   MORNING.", self.entries, "Meitei Mayek"
        )
        self.assertEqual(result["result"], "ꯈꯨꯔꯨꯝꯖꯔꯤ.")
        self.assertTrue(result["complete"])

    def test_romanized_output_uses_transliteration(self):
        result = translate_english_segments(
            "good morning", self.entries, "Romanized Manipuri"
        )
        self.assertEqual(result["result"], "khurumjari")

    def test_partial_translation_reports_word_coverage_and_untranslated_gaps(self):
        result = translate_english_segments(
            "good morning dear friend", self.entries, "Meitei Mayek"
        )
        self.assertEqual(result["matched_words"], 2)
        self.assertEqual(result["total_words"], 4)
        self.assertEqual(result["unmatched_words"], 2)
        self.assertEqual(result["matched_phrases"], 1)
        self.assertEqual(result["unmatched_segments"], 2)
        self.assertEqual(result["coverage_percent"], 50.0)
        self.assertFalse(result["complete"])

    def test_complete_translation_reports_one_hundred_percent_coverage(self):
        result = translate_english_segments(
            "good morning", self.entries, "Meitei Mayek"
        )
        self.assertEqual(result["coverage_percent"], 100.0)
        self.assertEqual(result["unmatched_words"], 0)
        self.assertEqual(result["unmatched_segments"], 0)
        self.assertEqual(result["matched_phrases"], 1)

    def test_conflicting_reviewed_targets_are_flagged_and_left_untranslated(self):
        conflicting = self.entries + [{
            **self.entries[0],
            "meitei_text": "ꯑꯌꯨꯛ",
            "transliteration": "ayuk",
            "source": "second reviewed source",
        }]
        result = translate_english_segments(
            "good morning", conflicting, "Meitei Mayek"
        )
        self.assertEqual(result["result"], "good morning")
        self.assertEqual(result["coverage_percent"], 0.0)
        self.assertEqual(result["matched_words"], 0)
        self.assertEqual(result["ambiguous_phrases"], 1)
        self.assertFalse(result["complete"])
        self.assertIn("conflicting target translations", result["warning"])

    def test_same_target_from_multiple_sources_is_not_ambiguous(self):
        duplicate = self.entries + [{
            **self.entries[0],
            "source": "second reviewed source",
        }]
        result = translate_english_segments(
            "good morning", duplicate, "Meitei Mayek"
        )
        self.assertEqual(result["result"], "ꯈꯨꯔꯨꯝꯖꯔꯤ")
        self.assertEqual(result["ambiguous_phrases"], 0)
        self.assertEqual(result["coverage_percent"], 100.0)

    def test_longer_ambiguous_phrase_blocks_shorter_valid_match(self):
        entries = self.entries + [
            {
                **self.entries[0],
                "english_text": "good",
                "meitei_text": "ꯑꯌꯨꯛ",
            },
            {
                **self.entries[0],
                "english_text": "good morning",
                "meitei_text": "ꯃꯤ",
                "source": "conflicting long phrase source",
            },
        ]
        result = translate_english_segments(
            "good morning", entries, "Meitei Mayek"
        )
        self.assertEqual(result["result"], "good morning")
        self.assertEqual(result["ambiguous_phrases"], 1)
        self.assertEqual(result["matched_words"], 0)
        self.assertEqual(result["coverage_percent"], 0.0)
        self.assertTrue(result["segments"][0]["ambiguous"])

    def test_longest_unambiguous_phrase_wins_over_shorter_phrase(self):
        entries = self.entries + [{
            **self.entries[0],
            "english_text": "good",
            "meitei_text": "ꯑꯌꯨꯛ",
        }]
        result = translate_english_segments(
            "good morning", entries, "Meitei Mayek"
        )
        self.assertEqual(result["result"], "ꯈꯨꯔꯨꯝꯖꯔꯤ")
        self.assertEqual(result["matched_phrases"], 1)
        self.assertEqual(result["matched_words"], 2)
    def test_unicode_apostrophe_and_case_variants_match_without_reformatting_target(self):
        entries = [{**self.entries[0], "english_text": "don't stop", "meitei_text": "ꯑꯃ"}]
        result = translate_english_segments("DON’T   STOP!", entries, "Meitei Mayek")
        self.assertEqual(result["result"], "ꯑꯃ!")
        self.assertEqual(result["matched_words"], 2)
        self.assertEqual(result["coverage_percent"], 100.0)

    def test_hyphen_variants_match_and_original_surrounding_text_is_preserved(self):
        entries = [{**self.entries[0], "english_text": "well-known", "meitei_text": "ꯑꯃ"}]
        result = translate_english_segments("(WELL‑KNOWN), indeed.", entries, "Meitei Mayek")
        self.assertEqual(result["result"], "(ꯑꯃ), indeed.")
        self.assertEqual(result["matched_words"], 1)

    def test_unicode_letters_are_tokenized_instead_of_dropped(self):
        entries = [{**self.entries[0], "english_text": "café mañana", "meitei_text": "ꯑꯃ"}]
        result = translate_english_segments("CAFÉ   MAÑANA.", entries, "Meitei Mayek")
        self.assertEqual(result["result"], "ꯑꯃ.")
        self.assertEqual(result["total_words"], 2)
        self.assertEqual(result["coverage_percent"], 100.0)


if __name__ == "__main__":
    unittest.main()
