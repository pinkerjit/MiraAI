import base64
import tempfile
import unittest
import sys
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch, AsyncMock

from fastapi.testclient import TestClient

import app as mira
import auth as account_auth


class MiraApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test-mira.sqlite3"
        self.db_patch = patch.object(mira, "DB_PATH", self.db_path)
        self.user_patch = patch.object(mira, "ADMIN_USERNAME", "test-admin")
        self.password_patch = patch.object(mira, "ADMIN_PASSWORD", "test-password")
        self.db_patch.start()
        self.auth_db_patch = patch.object(account_auth, "DB_PATH", self.db_path)
        self.auth_db_patch.start()
        self.user_patch.start()
        self.password_patch.start()
        # The in-memory limiter is process-global; isolate each test client.
        mira._rate_buckets.clear()
        self.client = TestClient(mira.app)

    def tearDown(self):
        self.client.close()
        self.auth_db_patch.stop()
        self.password_patch.stop()
        self.user_patch.stop()
        self.db_patch.stop()
        self.temp_dir.cleanup()

    def admin_headers(self):
        response = self.client.post("/api/admin/login", json={
            "username": "test-admin", "password": "test-password"
        })
        self.assertEqual(response.status_code, 200)
        csrf = self.client.cookies.get("mira_admin_csrf")
        self.assertTrue(csrf)
        return {"X-CSRF-Token": csrf}

    def import_language_entries(self, headers, items, reviewed_indices=()):
        response = self.client.post("/api/admin/language-dataset/import", headers=headers, json=items)
        self.assertEqual(response.status_code, 200)
        if reviewed_indices:
            existing = self.client.get("/api/admin/language-dataset").json()
            for index in reviewed_indices:
                item = dict(items[index])
                match = next(row for row in existing
                             if row["entry_type"] == item["entry_type"]
                             and row["meitei_text"] == item["meitei_text"]
                             and row["english_text"] == item["english_text"])
                item["review_status"] = "reviewed"
                approved = self.client.put(
                    f"/api/admin/language-dataset/{match['id']}",
                    headers=headers, json=item
                )
                self.assertEqual(approved.status_code, 200)
        return response


    def test_language_dataset_bulk_import_forces_unreviewed_status(self):
        headers = self.admin_headers()
        response = self.client.post("/api/admin/language-dataset/import", headers=headers, json=[
            {"entry_type":"word","meitei_text":"ꯃꯤꯇꯩ","english_text":"Meitei","transliteration":"Meitei",
             "script":"Meitei Mayek","category":"word","source":"curated-source","license":"MIT","review_status":"reviewed"},
            {"entry_type":"word","meitei_text":"মৈতৈ","english_text":"Meitei","transliteration":"",
             "script":"Bengali script","category":"word","source":"curated-source","license":"MIT","review_status":"unreviewed"}
        ])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["review_status"], "unreviewed")
        reviewed = self.client.get("/api/admin/language-dataset?entry_type=word&script=Meitei+Mayek&review_status=reviewed")
        self.assertEqual(reviewed.status_code, 200)
        self.assertEqual(reviewed.json(), [])
        unreviewed = self.client.get("/api/admin/language-dataset?entry_type=word&script=Meitei+Mayek&review_status=unreviewed")
        self.assertEqual(len(unreviewed.json()), 1)

    def test_language_dataset_import_is_idempotent_for_duplicate_batches(self):
        headers = self.admin_headers()
        item = {"entry_type":"word","meitei_text":"ꯃꯤꯇꯩ","english_text":"Meitei","transliteration":"Meitei",
                "script":"Meitei Mayek","category":"word","source":"curated-source","license":"MIT",
                "review_status":"reviewed"}
        first = self.client.post("/api/admin/language-dataset/import", headers=headers, json=[item, item])
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["inserted"], 1)
        self.assertEqual(first.json()["skipped"], 1)
        second = self.client.post("/api/admin/language-dataset/import", headers=headers, json=[item])
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["inserted"], 0)
        self.assertEqual(second.json()["skipped"], 1)

    def test_language_dataset_rejects_invalid_review_filter_and_pagination(self):
        self.admin_headers()
        invalid_status = self.client.get("/api/admin/language-dataset?review_status=approved")
        self.assertEqual(invalid_status.status_code, 400)
        invalid_page = self.client.get("/api/admin/language-dataset?offset=-1")
        self.assertEqual(invalid_page.status_code, 400)

    def test_admin_language_review_editor_is_present_and_requires_confirmation(self):
        response = self.client.get("/static/admin.html")
        self.assertEqual(response.status_code, 200)
        self.assertIn("datasetReviewEditor", response.text)
        script = self.client.get("/static/admin.js")
        self.assertEqual(script.status_code, 200)
        self.assertIn("fluent Meitei reviewer checked", script.text)
        self.assertIn("datasetPrevious", script.text)

    def test_spellcheck_uses_only_approved_words_and_returns_suggestions(self):
        with mira.db() as conn:
            conn.execute("""INSERT INTO language_entries
                (entry_type,meitei_text,english_text,transliteration,script,category,source,license,review_status)
                VALUES('word','ꯃꯤꯇꯩ','Meitei','Meitei','Meitei Mayek','word','test-source','MIT','reviewed')""")
            conn.execute("""INSERT INTO language_entries
                (entry_type,meitei_text,english_text,transliteration,script,category,source,license,review_status)
                VALUES('word','ꯃꯤꯇꯩꯌ','Unreviewed','Meiteiy','Meitei Mayek','word','test-source','MIT','unreviewed')""")
            conn.commit()
        response = self.client.post("/api/language/spellcheck", json={
            "text": "ꯃꯤꯇꯩ ꯃꯤꯇꯩꯌ", "script": "Meitei Mayek"
        })
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["lexicon_status"], "available")
        self.assertTrue(body["results"][0]["known"])
        self.assertFalse(body["results"][1]["known"])
        self.assertNotIn("ꯃꯤꯇꯩꯌ", [x["word"] for x in body["results"][1]["suggestions"]])

    def test_spellcheck_does_not_guess_when_approved_lexicon_is_empty(self):
        response = self.client.post("/api/language/spellcheck", json={
            "text": "ꯃꯤꯇꯩ", "script": "Meitei Mayek"
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["lexicon_status"], "no_approved_words")
        self.assertEqual(response.json()["results"][0]["suggestions"], [])
        self.assertIsNone(response.json()["results"][0]["known"])

    def test_spellcheck_validates_script_and_word_count(self):
        bad_script = self.client.post("/api/language/spellcheck", json={
            "text": "hello", "script": "English"
        })
        self.assertEqual(bad_script.status_code, 422)
        too_many = self.client.post("/api/language/spellcheck", json={
            "text": " ".join(["word"] * 31), "script": "Romanized Manipuri"
        })
        self.assertEqual(too_many.status_code, 400)

    def test_device_voice_pitch_control_is_available(self):
        response = self.client.get("/static/voice.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("miraVoicePitch", response.text)
        self.assertIn("utterance.pitch = Number(pitch.value)", response.text)

    def test_meitei_voice_select_uses_shruti_language_code(self):
        response = self.client.get("/static/voice.js")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.text.count('selected === "Manipuri" ? "mni"'), 2)

    def test_shruti_meitei_transcription_provider(self):
        test_case = self
        class FakeShruti:
            @classmethod
            def load(cls, language):
                test_case.assertEqual(language, "mni")
                return cls()
            def transcribe(self, path, **kwargs):
                test_case.assertTrue(Path(path).is_file())
                return {"text": "ꯃꯤꯇꯩ", "language": "mni"}
        fake_module = SimpleNamespace(Shruti=FakeShruti)
        with patch.object(mira, "ASR_PROVIDER", "faster-whisper"), patch.object(mira, "_shruti_asr", None), patch.dict(sys.modules, {"shruti_onnx": fake_module}):
            response = self.client.post("/api/voice/transcribe",
                files={"file": ("sample.wav", b"fake-audio", "audio/wav")},
                data={"language": "mni"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["text"], "ꯃꯤꯇꯩ")
        self.assertEqual(response.json()["provider"], "shruti")
        self.assertEqual(response.json()["script"], "Meitei Mayek")

    def test_meitei_language_auto_routes_to_shruti(self):
        class FakeShruti:
            @classmethod
            def load(cls, language):
                return cls()
            def transcribe(self, path, **kwargs):
                return {"text": "ꯃꯤꯇꯩ", "language": "mni"}
        with patch.object(mira, "ASR_PROVIDER", "faster-whisper"), patch.object(mira, "_shruti_asr", None), patch.dict(sys.modules, {"shruti_onnx": SimpleNamespace(Shruti=FakeShruti)}):
            response = self.client.post("/api/voice/transcribe",
                files={"file": ("sample.wav", b"fake-audio", "audio/wav")},
                data={"language": "mni"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["provider"], "shruti")

    def test_voice_evaluation_requires_admin_session(self):
        response = self.client.get("/api/admin/voice-evaluations")
        self.assertEqual(response.status_code, 401)

    def test_voice_evaluation_requires_explicit_consent(self):
        headers = self.admin_headers()
        response = self.client.post("/api/admin/voice-evaluations", headers=headers, json={
            "sample_text": "ꯃꯤꯇꯩ", "speaker_profile": "Laishram",
            "intelligibility": 5, "pronunciation": 4, "naturalness": 4,
            "consent": False
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("consent", response.json()["detail"])

    def test_voice_evaluation_saves_ratings_with_consent(self):
        headers = self.admin_headers()
        response = self.client.post("/api/admin/voice-evaluations", headers=headers, json={
            "sample_text": "ꯃꯤꯇꯩ", "speaker_profile": "Ranjit",
            "intelligibility": 5, "pronunciation": 4, "naturalness": 3,
            "reviewer_code": "speaker-reviewer-01", "notes": "Clear sample",
            "consent": True
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["pronunciation"], 4)
        self.assertEqual(response.json()["consent"], 1)
        listed = self.client.get("/api/admin/voice-evaluations")
        self.assertEqual(len(listed.json()), 1)

    def test_meitei_parler_tts_requires_meitei_language(self):
        response = self.client.post("/api/voice/speak", json={
            "text": "ꯃꯤꯇꯩ", "provider": "parler", "language": "auto"
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("language=mni", response.json()["detail"])

    def test_meitei_parler_tts_returns_audio_from_local_generator(self):
        def fake_generate(text, speaker, speed, pitch, output_path):
            Path(output_path).write_bytes(b"RIFF-test-wave")
        with patch.object(mira, "_generate_parler_audio", side_effect=fake_generate):
            response = self.client.post("/api/voice/speak", json={
                "text": "ꯃꯤꯇꯩ", "provider": "parler", "language": "mni",
                "speaker": "Laishram", "speed": "1", "pitch": "1"
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("content-type"), "audio/wav")
        self.assertTrue(response.content.startswith(b"RIFF"))

    def test_voice_script_has_hands_free_conversation_controls(self):
        response = self.client.get("/static/voice.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Voice conversation: Off", response.text)
        self.assertIn("mira:assistant-response", response.text)
        self.assertIn("window.MiraVoice.send", response.text)

    def test_meitei_translation_uses_romanized_exact_matches(self):
        headers = self.admin_headers()
        imported = self.client.post("/api/admin/language-dataset/import", headers=headers, json=[{
            "entry_type":"phrase","meitei_text":"ꯃꯤꯇꯩ","english_text":"Meitei",
            "transliteration":"Meitei","script":"Meitei Mayek","source":"MIT-test",
            "license":"MIT","review_status":"reviewed"
        }])
        self.assertEqual(imported.status_code, 200)
        response = self.client.post("/api/language/translate", json={
            "text":"meitei","source_script":"Romanized Manipuri","target_script":"English"
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"], "Meitei")
        self.assertEqual(response.json()["method"], "parallel_corpus_exact_match")

    def test_meitei_translation_does_not_mix_bengali_and_mayek_scripts(self):
        headers = self.admin_headers()
        self.client.post("/api/admin/language-dataset/import", headers=headers, json=[{
            "entry_type":"phrase","meitei_text":"ꯃꯤꯇꯩ","english_text":"Meitei",
            "transliteration":"","script":"Meitei Mayek","source":"MIT-test",
            "license":"MIT","review_status":"reviewed"
        }])
        with patch.object(mira, "MIRA_MEITEI_MODEL", ""):
            response = self.client.post("/api/language/translate", json={
                "text":"Meitei","source_script":"English","target_script":"Bengali script"
            })
        self.assertEqual(response.status_code, 503)
        self.assertIn("script-matched", response.json()["detail"])

    def test_meitei_translation_prefers_reviewed_exact_match(self):
        headers = self.admin_headers()
        self.import_language_entries(headers, [
            {"entry_type":"phrase","meitei_text":"ꯃꯤꯇꯩ","english_text":"Meitei",
             "transliteration":"Meitei","script":"Meitei Mayek","source":"unreviewed",
             "license":"MIT","review_status":"unreviewed"},
            {"entry_type":"phrase","meitei_text":"ꯃꯤꯇꯩꯒꯤ","english_text":"Meitei",
             "transliteration":"Meitei-2","script":"Meitei Mayek","source":"reviewed",
             "license":"MIT","review_status":"reviewed"}
        ], reviewed_indices=(1,))
        response = self.client.post("/api/language/translate", json={
            "text":"Meitei","source_script":"English","target_script":"Meitei Mayek"
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["review_status"], "reviewed")
        self.assertEqual(response.json()["source"], "reviewed")
        self.assertEqual(response.json()["result"], "ꯃꯤꯇꯩꯒꯤ")

    def test_meitei_script_converter_maps_supported_letters(self):
        response = self.client.post("/api/language/convert-script", json={
            "text":"ꯀꯃ ꯄ", "source_script":"Meitei Mayek", "target_script":"Bengali script"
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"], "কম প")
        self.assertEqual(response.json()["method"], "experimental_character_mapping")

    def test_meitei_script_converter_preserves_and_reports_unmapped_signs(self):
        response = self.client.post("/api/language/convert-script", json={
            "text":"ꯀ꯭", "source_script":"Meitei Mayek", "target_script":"Bengali script"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("꯭", response.json()["unsupported_characters"])
        self.assertIn("꯭", response.json()["result"])

    def test_meitei_script_converter_rejects_unsupported_script_names(self):
        response = self.client.post("/api/language/convert-script", json={
            "text":"text", "source_script":"Romanized Manipuri", "target_script":"Bengali script"
        })
        self.assertEqual(response.status_code, 422)

    def test_meitei_ocr_ne_ocr_provider_returns_line_text(self):
        with (patch.object(mira, "MIRA_OCR_PROVIDER", "ne-ocr"), patch.object(mira, "_ne_ocr_predict", return_value="ꯃꯤꯇꯩ")):
            response = self.client.post("/api/language/ocr", files={"file":("line.png",b"mock-image","image/png")}, data={"script":"Meitei Mayek"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["text"], "ꯃꯤꯇꯩ")
        self.assertEqual(response.json()["provider"], "MWirelabs/ne-ocr")
        self.assertIn("Word/line recogniser", response.json()["warning"])

    def test_meitei_full_page_ocr_returns_detected_lines(self):
        fake = {
            "text": "ꯃꯤꯇꯩ\\nꯂꯩꯄꯥꯛ",
            "lines": ["ꯃꯤꯇꯩ", "ꯂꯩꯄꯥꯛ"],
            "detected_words": 2,
            "recognised_words": 2,
            "page_width": 1200,
            "page_height": 1600,
        }
        with (patch.object(mira, "MIRA_OCR_PROVIDER", "ne-ocr"),
              patch.object(mira, "_ne_ocr_full_page_predict", return_value=fake)):
            response = self.client.post("/api/language/ocr/full-page",
                files={"file":("page.png",b"mock-image","image/png")},
                data={"script":"Meitei Mayek"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["lines"], fake["lines"])
        self.assertEqual(response.json()["detected_words"], 2)
        self.assertIn("docTR DBNet", response.json()["provider"])
        self.assertIn("Experimental full-page pipeline", response.json()["warning"])

    def test_meitei_full_page_ocr_requires_local_provider(self):
        with patch.object(mira, "MIRA_OCR_PROVIDER", "external"):
            response = self.client.post("/api/language/ocr/full-page",
                files={"file":("page.png",b"mock-image","image/png")},
                data={"script":"auto"})
        self.assertEqual(response.status_code, 503)

    def test_meitei_full_page_ocr_rejects_pdf(self):
        response = self.client.post("/api/language/ocr/full-page",
            files={"file":("page.pdf",b"%PDF","application/pdf")},
            data={"script":"auto"})
        self.assertEqual(response.status_code, 415)

    def test_meitei_pdf_ocr_returns_page_results(self):
        fake = {
            "text": "--- Page 1 ---\\nꯃꯤꯇꯩ",
            "pages": [{"page": 1, "text": "ꯃꯤꯇꯩ", "lines": ["ꯃꯤꯇꯩ"],
                      "detected_words": 1, "recognised_words": 1, "width": 900, "height": 1200}],
            "page_count": 1,
            "detected_words": 1,
            "recognised_words": 1,
        }
        with (patch.object(mira, "MIRA_OCR_PROVIDER", "ne-ocr"),
              patch.object(mira, "_ne_ocr_pdf_predict", return_value=fake)):
            response = self.client.post("/api/language/ocr/pdf",
                files={"file":("scan.pdf",b"%PDF-1.7 mock","application/pdf")},
                data={"script":"Meitei Mayek"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["page_count"], 1)
        self.assertEqual(response.json()["pages"][0]["text"], "ꯃꯤꯇꯩ")
        self.assertIn("PDFium", response.json()["provider"])
        self.assertIn("Experimental PDF OCR", response.json()["warning"])

    def test_meitei_pdf_ocr_rejects_invalid_signature(self):
        with patch.object(mira, "MIRA_OCR_PROVIDER", "ne-ocr"):
            response = self.client.post("/api/language/ocr/pdf",
                files={"file":("scan.pdf",b"not a pdf","application/pdf")},
                data={"script":"auto"})
        self.assertEqual(response.status_code, 415)

    def test_meitei_pdf_ocr_uses_selectable_text_without_ocr_model(self):
        from unittest.mock import MagicMock
        page = MagicMock()
        page.get_size.return_value = (612, 792)
        page.get_textpage.return_value.get_text_range.return_value = (
            "Meitei language document with selectable embedded text. "
            "This page has enough content to bypass OCR safely."
        )
        document = MagicMock()
        document.__len__.return_value = 1
        document.__getitem__.return_value = page
        fake_pdfium = MagicMock()
        fake_pdfium.PdfDocument.return_value = document
        with patch.dict("sys.modules", {"pypdfium2": fake_pdfium}):
            result = mira._ne_ocr_pdf_predict(b"%PDF-1.7 mock")
        self.assertEqual(result["embedded_text_pages"], 1)
        self.assertEqual(result["ocr_pages"], 0)
        self.assertEqual(result["pages"][0]["source"], "embedded_text")
        self.assertIn("selectable embedded text", result["text"])

    def test_meitei_pdf_ocr_requires_local_provider_for_scanned_pages(self):
        from unittest.mock import MagicMock
        page = MagicMock()
        page.get_textpage.return_value.get_text_range.return_value = ""
        page.get_size.return_value = (600, 800)
        document = MagicMock()
        document.__len__.return_value = 1
        document.__getitem__.return_value = page
        fake_pdfium = MagicMock()
        fake_pdfium.PdfDocument.return_value = document
        with (patch.dict("sys.modules", {"pypdfium2": fake_pdfium}),
              patch.object(mira, "MIRA_OCR_PROVIDER", "external")):
            with self.assertRaises(RuntimeError):
                mira._ne_ocr_pdf_predict(b"%PDF-1.7 mock")

    def test_meitei_ocr_requires_configured_provider(self):
        with (patch.object(mira, "MIRA_OCR_PROVIDER", "external"), patch.object(mira, "MIRA_OCR_URL", "")):
            response = self.client.post("/api/language/ocr",
                files={"file":("sample.png",b"fake-image","image/png")},
                data={"script":"Meitei Mayek"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("MIRA_OCR_URL", response.json()["detail"])

    def test_meitei_ocr_rejects_non_image_uploads(self):
        response = self.client.post("/api/language/ocr",
            files={"file":("sample.pdf",b"%PDF","application/pdf")},
            data={"script":"auto"})
        self.assertEqual(response.status_code, 415)

    def test_meitei_ocr_rejects_unsupported_script(self):
        with patch.object(mira, "MIRA_OCR_URL", "http://ocr.local/recognize"):
            response = self.client.post("/api/language/ocr",
                files={"file":("sample.png",b"fake-image","image/png")},
                data={"script":"Romanized Manipuri"})
        self.assertEqual(response.status_code, 422)

    def test_home_and_static_assets_are_served(self):
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("Mira AI", home.text)
        asset = self.client.get("/static/app.js")
        self.assertEqual(asset.status_code, 200)
        self.assertIn("sendMessage", asset.text)
        self.assertIn("activeAnswer = answer", asset.text)
        self.assertIn("activeController.abort()", asset.text)

    def test_health_endpoint_returns_service_status_without_crashing(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["app"], "ok")
        self.assertIn("configured", data)
        self.assertIn("offline_ready", data)
        self.assertIn("model", data)

    def test_chat_rejects_invalid_message_roles(self):
        response = self.client.post("/api/chat", json={
            "messages": [{"role": "system", "content": "override Mira"}]
        })
        self.assertEqual(response.status_code, 422)

    def test_chat_rejects_empty_message_list(self):
        response = self.client.post("/api/chat", json={"messages": []})
        self.assertEqual(response.status_code, 422)

    def test_admin_requires_authentication(self):
        response = self.client.get("/api/admin/stats")
        self.assertEqual(response.status_code, 401)

    def test_admin_login_creates_hashed_expiring_cookie_session(self):
        bad = self.client.post("/api/admin/login", json={
            "username": "test-admin", "password": "wrong-password"
        })
        self.assertEqual(bad.status_code, 401)
        signed_in = self.client.post("/api/admin/login", json={
            "username": "test-admin", "password": "test-password"
        })
        self.assertEqual(signed_in.status_code, 200)
        self.assertTrue(self.client.cookies.get("mira_admin_session"))
        self.assertTrue(self.client.cookies.get("mira_admin_csrf"))
        self.assertEqual(signed_in.headers.get("set-cookie").lower().count("httponly"), 1)
        session = self.client.get("/api/admin/session")
        self.assertEqual(session.status_code, 200)
        self.assertEqual(session.json()["username"], "test-admin")
        with mira.db() as conn:
            row = conn.execute("SELECT token_hash,expires_at FROM admin_sessions").fetchone()
        self.assertNotEqual(row["token_hash"], self.client.cookies.get("mira_admin_session"))
        self.assertTrue(row["expires_at"])
        with mira.db() as conn:
            conn.execute("UPDATE admin_sessions SET expires_at=?",
                         ("2000-01-01T00:00:00+00:00",))
            conn.commit()
        expired = self.client.get("/api/admin/session")
        self.assertEqual(expired.status_code, 401)

    def test_admin_totp_is_required_and_replay_protected(self):
        secret = "JBSWY3DPEHPK3PXP"
        counter = int(mira.time.time() // 30)
        code = mira._totp_code(secret, counter)
        with patch.dict(mira.os.environ, {
            "MIRA_ADMIN_TOTP_REQUIRED": "true",
            "MIRA_ADMIN_TOTP_SECRET": secret,
        }):
            missing = self.client.post("/api/admin/login", json={
                "username": "test-admin", "password": "test-password"
            })
            self.assertEqual(missing.status_code, 401)
            signed_in = self.client.post("/api/admin/login", json={
                "username": "test-admin", "password": "test-password", "totp_code": code
            })
            self.assertEqual(signed_in.status_code, 200)
            self.assertTrue(self.client.cookies.get("mira_admin_session"))
            self.client.post("/api/admin/logout", headers={
                "X-CSRF-Token": self.client.cookies.get("mira_admin_csrf")
            })
            replay = self.client.post("/api/admin/login", json={
                "username": "test-admin", "password": "test-password", "totp_code": code
            })
            self.assertEqual(replay.status_code, 401)
            self.assertIn("already been used", replay.json()["detail"])

    def test_admin_totp_rejects_invalid_secret_configuration(self):
        with patch.dict(mira.os.environ, {
            "MIRA_ADMIN_TOTP_REQUIRED": "true",
            "MIRA_ADMIN_TOTP_SECRET": "not-valid-base32!",
        }):
            response = self.client.post("/api/admin/login", json={
                "username": "test-admin", "password": "test-password", "totp_code": "123456"
            })
        self.assertEqual(response.status_code, 503)

    def test_admin_login_rate_limit_returns_retry_after(self):
        mira._rate_buckets.clear()
        with patch.dict(mira.os.environ, {"MIRA_ADMIN_LOGIN_LIMIT": "1"}):
            first = self.client.post("/api/admin/login", json={
                "username": "wrong", "password": "wrong"
            })
            self.assertEqual(first.status_code, 401)
            second = self.client.post("/api/admin/login", json={
                "username": "wrong", "password": "wrong"
            })
        self.assertEqual(second.status_code, 429)
        self.assertGreaterEqual(int(second.headers["Retry-After"]), 1)

    def test_shared_redis_rate_limit_returns_retry_after(self):
        limiter = AsyncMock(side_effect=[None, 4])
        with patch.dict(mira.os.environ, {"MIRA_REDIS_URL": "redis://redis.test/0"}), \
             patch.dict(mira.MIRA_RATE_LIMITS, {"/api/auth/login": (1, 60)}), \
             patch.object(mira, "_shared_rate_limit", limiter):
            first = self.client.post("/api/auth/login", json={"email": "x@example.com", "password": "wrong"})
            second = self.client.post("/api/auth/login", json={"email": "x@example.com", "password": "wrong"})
        self.assertEqual(first.status_code, 401)
        self.assertEqual(second.status_code, 429)
        self.assertEqual(second.headers["Retry-After"], "4")
        self.assertEqual(limiter.await_count, 2)

    def test_configured_redis_failure_fails_closed(self):
        limiter = AsyncMock(side_effect=ConnectionError("redis unavailable"))
        with patch.dict(mira.os.environ, {"MIRA_REDIS_URL": "redis://redis.test/0"}), \
             patch.object(mira, "_shared_rate_limit", limiter):
            response = self.client.post("/api/auth/login", json={"email": "x@example.com", "password": "wrong"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("Shared rate limiting", response.json()["detail"])

    def test_public_mode_requires_redis_configuration(self):
        with patch.dict(mira.os.environ, {
            "MIRA_REDIS_URL": "",
            "MIRA_RATE_LIMIT_REQUIRE_SHARED": "true",
        }):
            response = self.client.post("/api/auth/login", json={"email": "x@example.com", "password": "wrong"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("Redis is not configured", response.json()["detail"])

    def test_admin_mutations_require_csrf_and_logout_revokes_session(self):
        self.client.post("/api/admin/login", json={
            "username": "test-admin", "password": "test-password"
        })
        blocked = self.client.post("/api/admin/dictionary", json={
            "term": "ꯃꯤ", "meaning": "person"
        })
        self.assertEqual(blocked.status_code, 403)
        csrf = self.client.cookies.get("mira_admin_csrf")
        allowed = self.client.post("/api/admin/dictionary", headers={
            "X-CSRF-Token": csrf
        }, json={"term": "ꯃꯤ", "meaning": "person"})
        self.assertEqual(allowed.status_code, 200)
        logged_out = self.client.post("/api/admin/logout", headers={
            "X-CSRF-Token": csrf
        })
        self.assertEqual(logged_out.status_code, 200)
        self.assertEqual(self.client.get("/api/admin/session").status_code, 401)
        with mira.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM admin_sessions").fetchone()[0], 0)

    def test_admin_basic_auth_is_no_longer_accepted(self):
        token = base64.b64encode(b"test-admin:test-password").decode("ascii")
        response = self.client.get("/api/admin/stats", headers={
            "Authorization": "Basic " + token
        })
        self.assertEqual(response.status_code, 401)

    def test_admin_dictionary_create_list_update_delete(self):
        headers = self.admin_headers()
        created = self.client.post("/api/admin/dictionary", headers=headers, json={
            "term": "ꯃꯤ", "meaning": "person", "example": "ꯃꯤ"
        })
        self.assertEqual(created.status_code, 200)
        entry_id = created.json()["id"]

        listed = self.client.get("/api/admin/dictionary", headers=headers)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 1)

        updated = self.client.put(f"/api/admin/dictionary/{entry_id}", headers=headers, json={
            "term": "ꯃꯤ", "meaning": "human being", "example": ""
        })
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["meaning"], "human being")

        deleted = self.client.delete(f"/api/admin/dictionary/{entry_id}", headers=headers)
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(deleted.json()["deleted"], True)

    def test_dataset_import_skips_duplicates_and_starts_unreviewed(self):
        headers = self.admin_headers()
        item = {
            "entry_type": "phrase",
            "meitei_text": "ꯅꯨꯡꯉꯥꯏꯔꯦ",
            "english_text": "I am happy",
            "script": "Meitei Mayek",
            "source": "unit-test",
            "license": "MIT"
        }
        first = self.client.post("/api/admin/language-dataset/import", headers=headers, json=[item])
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["inserted"], 1)
        second = self.client.post("/api/admin/language-dataset/import", headers=headers, json=[item])
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["inserted"], 0)
        rows = self.client.get("/api/admin/language-dataset", headers=headers)
        self.assertEqual(rows.status_code, 200)
        self.assertEqual(rows.json()[0]["review_status"], "unreviewed")

    def test_security_headers_are_present(self):
        response = self.client.get("/")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(response.headers["x-frame-options"], "DENY")
        self.assertEqual(response.headers["referrer-policy"], "strict-origin-when-cross-origin")


    def test_stream_rejects_invalid_attachment_base64_before_streaming(self):
        response = self.client.post("/api/chat/stream", json={
            "messages": [{"role": "user", "content": "Summarize this file"}],
            "attachments": [{
                "mime_type": "text/plain",
                "name": "notes.txt",
                "data": "not-valid-base64!"
            }]
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid base64 attachment", response.json()["detail"])

    def test_stream_requires_attachments_on_latest_user_message(self):
        response = self.client.post("/api/chat/stream", json={
            "messages": [{"role": "user", "content": "Hello"}, {"role": "assistant", "content": "Hi"}],
            "attachments": [{
                "mime_type": "text/plain",
                "name": "notes.txt",
                "data": "SGVsbG8="
            }]
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("latest user message", response.json()["detail"])

    def test_stream_rejects_non_ollama_provider(self):
        with patch.object(mira, "PROVIDER", "other"):
            response = self.client.post("/api/chat/stream", json={
                "messages": [{"role": "user", "content": "Hello"}]
            })
        self.assertEqual(response.status_code, 503)
        self.assertIn("local Ollama provider", response.json()["detail"])

    def test_account_registration_login_profile_and_logout(self):
        created = self.client.post("/api/auth/register", json={
            "email":"person@example.com","password":"a-long-secure-password-123","display_name":"Mira User"
        })
        self.assertEqual(created.status_code, 200)
        self.assertTrue(created.json()["authenticated"])
        self.assertTrue(self.client.cookies.get("mira_session"))
        self.assertTrue(self.client.cookies.get("mira_csrf"))
        csrf = self.client.cookies.get("mira_csrf")
        profile = self.client.get("/api/auth/me")
        self.assertEqual(profile.json()["user"]["email"], "person@example.com")
        blocked = self.client.patch("/api/auth/profile", json={"display_name":"Changed"})
        self.assertEqual(blocked.status_code, 403)
        updated = self.client.patch("/api/auth/profile", json={"display_name":"Changed"}, headers={"X-CSRF-Token":csrf})
        self.assertEqual(updated.status_code, 200)
        logged_out = self.client.post("/api/auth/logout", headers={"X-CSRF-Token":csrf})
        self.assertEqual(logged_out.status_code, 200)
        denied = self.client.get("/api/auth/me")
        self.assertEqual(denied.status_code, 401)
        signed_in = self.client.post("/api/auth/login", json={"email":"person@example.com","password":"a-long-secure-password-123"})
        self.assertEqual(signed_in.status_code, 200)

    def test_account_conversations_are_user_scoped(self):
        self.client.post("/api/auth/register", json={"email":"one@example.com","password":"secure-password-12345","display_name":"One"})
        csrf = self.client.cookies.get("mira_csrf")
        saved = self.client.put("/api/auth/conversations/chat-1", json={"title":"Private","messages":[{"role":"user","content":"secret"}]}, headers={"X-CSRF-Token":csrf})
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(len(self.client.get("/api/auth/conversations").json()), 1)
        self.client.post("/api/auth/logout", headers={"X-CSRF-Token":csrf})
        self.client.post("/api/auth/register", json={"email":"two@example.com","password":"another-password-1234","display_name":"Two"})
        self.assertEqual(self.client.get("/api/auth/conversations").json(), [])

    def test_auth_registration_rate_limit_returns_retry_after(self):
        body = {"email": "limit@example.com", "password": "long-password-12345", "display_name": "Limit"}
        with patch.dict(mira.MIRA_RATE_LIMITS, {"/api/auth/register": (1, 60)}):
            first = self.client.post("/api/auth/register", json=body)
            self.assertEqual(first.status_code, 200)
            csrf = self.client.cookies.get("mira_csrf")
            second = self.client.post(
                "/api/auth/register",
                json={"email": "limit2@example.com", "password": "long-password-12345", "display_name": "Limit Two"},
                headers={"X-CSRF-Token": csrf},
            )
        self.assertEqual(second.status_code, 429)
        self.assertIn("Retry-After", second.headers)

    def test_auth_login_rate_limit_returns_retry_after(self):
        registered = self.client.post("/api/auth/register", json={
            "email": "login-limit@example.com",
            "password": "long-password-12345",
            "display_name": "Login Limit",
        })
        self.assertEqual(registered.status_code, 200)
        csrf = self.client.cookies.get("mira_csrf")
        self.client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
        body = {"email": "login-limit@example.com", "password": "long-password-12345"}
        with patch.dict(mira.MIRA_RATE_LIMITS, {"/api/auth/login": (1, 60)}):
            first = self.client.post("/api/auth/login", json=body)
            self.assertEqual(first.status_code, 200)
            # A successful login sets a session cookie; subsequent auth mutations
            # must carry the matching CSRF token so the rate limiter is reached.
            csrf = self.client.cookies.get("mira_csrf")
            second = self.client.post("/api/auth/login", json=body, headers={"X-CSRF-Token": csrf})
        self.assertEqual(second.status_code, 429)
        self.assertGreaterEqual(int(second.headers["Retry-After"]), 1)

    def test_auth_password_recovery_rate_limit_returns_retry_after(self):
        settings = {
            "MIRA_SMTP_HOST": "smtp.example.test",
            "MIRA_SMTP_FROM": "Mira <no-reply@example.test>",
            "MIRA_PUBLIC_BASE_URL": "https://mira.example.test",
        }
        with patch.dict(mira.MIRA_RATE_LIMITS, {"/api/auth/password/forgot": (1, 60)}), patch.dict(account_auth.os.environ, settings), patch.object(account_auth, "_send_password_reset_email"):
            first = self.client.post("/api/auth/password/forgot", json={"email": "unknown@example.test"})
            self.assertEqual(first.status_code, 200)
            second = self.client.post("/api/auth/password/forgot", json={"email": "unknown@example.test"})
        self.assertEqual(second.status_code, 429)
        self.assertGreaterEqual(int(second.headers["Retry-After"]), 1)

    def test_password_reset_token_is_hashed_single_use_and_revokes_sessions(self):
        registered = self.client.post("/api/auth/register", json={
            "email": "reset@example.com", "password": "old-password-12345", "display_name": "Reset"
        })
        self.assertEqual(registered.status_code, 200)
        self.client.post("/api/auth/logout", headers={"X-CSRF-Token": self.client.cookies.get("mira_csrf")})
        sent = {}
        def capture(email, token):
            sent["email"] = email
            sent["token"] = token
        settings = {
            "MIRA_SMTP_HOST": "smtp.example.test",
            "MIRA_SMTP_FROM": "Mira <no-reply@example.test>",
            "MIRA_PUBLIC_BASE_URL": "https://mira.example.test",
        }
        with patch.dict(account_auth.os.environ, settings), patch.object(account_auth, "_send_password_reset_email", side_effect=capture):
            response = self.client.post("/api/auth/password/forgot", json={"email": "RESET@example.com"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(sent["email"], "reset@example.com")
        with account_auth.connect() as conn:
            token_row = conn.execute("SELECT token_hash,expires_at FROM password_reset_tokens").fetchone()
            user_row = conn.execute("SELECT id FROM users WHERE email='reset@example.com'").fetchone()
            self.assertNotEqual(token_row["token_hash"], sent["token"])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM user_sessions WHERE user_id=?", (user_row["id"],)).fetchone()[0], 0)
        changed = self.client.post("/api/auth/password/reset", json={
            "token": sent["token"], "new_password": "new-password-98765"
        })
        self.assertEqual(changed.status_code, 200)
        self.assertTrue(changed.json()["sessions_revoked"])
        reused = self.client.post("/api/auth/password/reset", json={
            "token": sent["token"], "new_password": "another-password-12345"
        })
        self.assertEqual(reused.status_code, 400)
        login = self.client.post("/api/auth/login", json={
            "email": "reset@example.com", "password": "new-password-98765"
        })
        self.assertEqual(login.status_code, 200)

    def test_password_reset_rejects_weak_password_and_expired_token(self):
        registered = self.client.post("/api/auth/register", json={
            "email": "expired-reset@example.com", "password": "old-password-12345", "display_name": "Expired"
        })
        self.client.post("/api/auth/logout", headers={"X-CSRF-Token": self.client.cookies.get("mira_csrf")})
        sent = {}
        with patch.dict(account_auth.os.environ, {
            "MIRA_SMTP_HOST": "smtp.example.test",
            "MIRA_SMTP_FROM": "Mira <no-reply@example.test>",
            "MIRA_PUBLIC_BASE_URL": "https://mira.example.test",
        }), patch.object(account_auth, "_send_password_reset_email", side_effect=lambda email, token: sent.update(token=token)):
            self.client.post("/api/auth/password/forgot", json={"email": "expired-reset@example.com"})
        weak = self.client.post("/api/auth/password/reset", json={"token": sent["token"], "new_password": "weak"})
        self.assertEqual(weak.status_code, 422)
        with account_auth.connect() as conn:
            conn.execute("UPDATE password_reset_tokens SET expires_at='2000-01-01T00:00:00+00:00'")
            conn.commit()
        expired = self.client.post("/api/auth/password/reset", json={
            "token": sent["token"], "new_password": "new-password-98765"
        })
        self.assertEqual(expired.status_code, 400)

    def test_account_password_policy_and_duplicate_registration(self):
        weak = self.client.post("/api/auth/register", json={"email":"weak@example.com","password":"short","display_name":"Weak"})
        self.assertEqual(weak.status_code, 422)
        body={"email":"unique@example.com","password":"long-password-12345","display_name":"Unique"}
        self.assertEqual(self.client.post("/api/auth/register",json=body).status_code,200)
        csrf=self.client.cookies.get("mira_csrf")
        duplicate=self.client.post("/api/auth/register",json=body,headers={"X-CSRF-Token":csrf})
        self.assertEqual(duplicate.status_code,409)

    def test_model_discovery_endpoint_is_available_when_ollama_is_offline(self):
        response = self.client.get("/api/models")
        self.assertEqual(response.status_code, 200)
        self.assertIn("models", response.json())
        self.assertIn("default", response.json())

    def test_image_generation_requires_configured_local_provider(self):
        with patch.object(mira, "MIRA_IMAGE_URL", ""):
            response = self.client.post("/api/images/generate", json={"prompt":"A glowing glass orchid"})
        self.assertEqual(response.status_code, 503)

    def test_web_search_requires_configured_search_provider(self):
        with patch.object(mira, "MIRA_SEARCH_URL", ""):
            response = self.client.post("/api/chat/stream", json={
                "messages":[{"role":"user","content":"Find recent research on Manipuri OCR"}],
                "web_search":True
            })
        self.assertEqual(response.status_code, 503)
        self.assertIn("SearXNG", response.json()["detail"])

    def test_meitei_language_lab_page_is_served(self):
        response = self.client.get("/language")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Meitei Language Lab", response.text)
        self.assertIn("/static/meitei.js", response.text)

    def test_meitei_language_status_reports_real_database_counts(self):
        response = self.client.get("/api/language/status")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["dataset"]["total"], 0)
        self.assertEqual(response.json()["native_speaker_evaluation"], "not_completed")

    def test_meitei_translation_uses_exact_parallel_corpus_match(self):
        headers = self.admin_headers()
        item = {
            "entry_type":"phrase", "meitei_text":"ꯃꯤ", "english_text":"person",
            "script":"Meitei Mayek", "source":"approved-test-fixture", "license":"MIT",
            "review_status":"reviewed"
        }
        imported = self.import_language_entries(headers, [item], reviewed_indices=(0,))
        self.assertEqual(imported.status_code, 200)
        translated = self.client.post("/api/language/translate", json={
            "text":"person", "source_script":"English", "target_script":"Meitei Mayek"
        })
        self.assertEqual(translated.status_code, 200)
        self.assertEqual(translated.json()["result"], "ꯃꯤ")
        self.assertEqual(translated.json()["method"], "parallel_corpus_exact_match")
        self.assertEqual(translated.json()["review_status"], "reviewed")

    def test_meitei_translation_does_not_claim_model_when_unconfigured(self):
        with patch.object(mira, "MIRA_MEITEI_MODEL", ""):
            response = self.client.post("/api/language/translate", json={
                "text":"Good morning", "source_script":"English", "target_script":"Meitei Mayek"
            })
        self.assertEqual(response.status_code, 503)
        self.assertIn("dedicated Meitei model", response.json()["detail"])

    def test_meitei_translation_validates_script_labels(self):
        response = self.client.post("/api/language/translate", json={
            "text":"hello", "source_script":"Unknown script", "target_script":"Meitei Mayek"
        })
        self.assertEqual(response.status_code, 422)


    def test_meitei_ocr_review_workflow_is_available(self):
        page = self.client.get("/language")
        self.assertEqual(page.status_code, 200)
        for control in ("ocrReset", "ocrCompare", "ocrDownload", "ocrReviewStatus"):
            self.assertIn(control, page.text)
        from pathlib import Path
        script = (Path(mira.BASE_DIR) / "static" / "meitei.js").read_text(encoding="utf-8")
        self.assertIn("ocrOriginalText", script)
        self.assertIn("Restore original OCR", page.text)
        self.assertIn("Send reviewed text to translator", page.text)

    def test_meitei_translation_composes_reviewed_phrase_matches_and_marks_gaps(self):
        headers = self.admin_headers()
        imported = self.import_language_entries(headers, [
            {"entry_type":"phrase","meitei_text":"ꯃꯤ","english_text":"good morning",
             "transliteration":"good morning","script":"Meitei Mayek","source":"reviewed-fixture",
             "license":"MIT","review_status":"reviewed"},
            {"entry_type":"phrase","meitei_text":"ꯃꯤꯇꯩ","english_text":"friend",
             "transliteration":"friend","script":"Meitei Mayek","source":"reviewed-fixture",
             "license":"MIT","review_status":"reviewed"}
        ], reviewed_indices=(0, 1))
        self.assertEqual(imported.status_code, 200)
        with patch.object(mira, "MIRA_MEITEI_MODEL", ""):
            response = self.client.post("/api/language/translate", json={
                "text":"good morning, dear friend!",
                "source_script":"English","target_script":"Meitei Mayek"
            })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["method"], "reviewed_parallel_corpus_phrase_segments")
        self.assertFalse(data["complete"])
        self.assertEqual(data["matched_words"], 3)
        self.assertEqual(data["total_words"], 4)
        self.assertTrue(any(not part["translated"] for part in data["segments"]))
        self.assertIn("dear", data["result"])

    def test_meitei_translation_segment_fallback_ignores_unreviewed_rows(self):
        headers = self.admin_headers()
        self.client.post("/api/admin/language-dataset/import", headers=headers, json=[{
            "entry_type":"phrase","meitei_text":"ꯃꯤ","english_text":"hello",
            "transliteration":"hello","script":"Meitei Mayek","source":"unreviewed-fixture",
            "license":"MIT","review_status":"unreviewed"
        }])
        with patch.object(mira, "MIRA_MEITEI_MODEL", ""):
            response = self.client.post("/api/language/translate", json={
                "text":"hello there","source_script":"English","target_script":"Meitei Mayek"
            })
        self.assertEqual(response.status_code, 503)

if __name__ == "__main__":
    unittest.main()
