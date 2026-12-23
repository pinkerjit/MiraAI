import http.cookiejar
import json
import unittest
from unittest.mock import patch

from scripts.import_mwirelabs_corpus import MiraAdminClient


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self):
        return self.payload


class DatasetImportAuthTests(unittest.TestCase):
    def test_login_sends_totp_and_import_uses_csrf_header(self):
        client = MiraAdminClient("https://mira.example", "admin", "secret", "123456")
        calls = []
        def fake_open(request, timeout=120):
            calls.append(request)
            if request.full_url.endswith("/api/admin/login"):
                client.cookies.set_cookie(http.cookiejar.Cookie(
                    version=0, name="mira_admin_session", value="opaque-session",
                    port=None, port_specified=False, domain="mira.example",
                    domain_specified=True, domain_initial_dot=False, path="/",
                    path_specified=True, secure=True, expires=None,
                    discard=True, comment=None, comment_url=None, rest={"HttpOnly": None},
                    rfc2109=False))
                client.cookies.set_cookie(http.cookiejar.Cookie(
                    version=0, name="mira_admin_csrf", value="csrf-value",
                    port=None, port_specified=False, domain="mira.example",
                    domain_specified=True, domain_initial_dot=False, path="/",
                    path_specified=True, secure=True, expires=None,
                    discard=True, comment=None, comment_url=None, rest={},
                    rfc2109=False))
                return FakeResponse({"authenticated": True})
            return FakeResponse({"received": 1, "inserted": 1, "skipped": 0})
        with patch.object(client.opener, "open", side_effect=fake_open):
            client.login()
            result = client.import_batch([{"meitei_text": "ꯃꯤꯇꯩ"}])
        self.assertEqual(result["inserted"], 1)
        login_payload = json.loads(calls[0].data.decode())
        self.assertEqual(login_payload["totp_code"], "123456")
        self.assertNotIn("Authorization", calls[1].header_items())
        self.assertEqual(calls[1].get_header("X-csrf-token"), "csrf-value")
        self.assertIn("mira_admin_session=opaque-session", calls[1].get_header("Cookie"))

    def test_import_refuses_to_run_without_csrf_cookie(self):
        client = MiraAdminClient("https://mira.example", "admin", "secret")
        with self.assertRaisesRegex(RuntimeError, "CSRF cookie"):
            client.import_batch([{"meitei_text": "ꯃꯤꯇꯩ"}])


if __name__ == "__main__":
    unittest.main()
