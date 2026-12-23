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


if __name__ == "__main__":
    unittest.main()
