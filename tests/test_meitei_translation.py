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


if __name__ == "__main__":
    unittest.main()
