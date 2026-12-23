import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import app as mira


class MiraApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test-mira.sqlite3"
        self.db_patch = patch.object(mira, "DB_PATH", self.db_path)
        self.user_patch = patch.object(mira, "ADMIN_USERNAME", "test-admin")
        self.password_patch = patch.object(mira, "ADMIN_PASSWORD", "test-password")
        self.db_patch.start()
        self.user_patch.start()
        self.password_patch.start()
        self.client = TestClient(mira.app)

    def tearDown(self):
        self.client.close()
        self.password_patch.stop()
        self.user_patch.stop()
        self.db_patch.stop()
        self.temp_dir.cleanup()

    def admin_headers(self):
        token = base64.b64encode(b"test-admin:test-password").decode("ascii")
        return {"Authorization": "Basic " + token}

    def test_home_and_static_assets_are_served(self):
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("Mira AI", home.text)
        asset = self.client.get("/static/app.js")
        self.assertEqual(asset.status_code, 200)
        self.assertIn("sendMessage", asset.text)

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


if __name__ == "__main__":
    unittest.main()
