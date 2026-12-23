#!/usr/bin/env python3
"""Stream the CC BY-SA MWirelabs Meitei corpus into a running Mira instance.

Uses Mira's cookie-based admin session and double-submit CSRF protection.
Run on a trusted machine/server that can reach Mira.
"""
from __future__ import annotations
import argparse
import http.cookiejar
import json
import os
import urllib.error
import urllib.request

REPO = "MWirelabs/meitei-monolingual-corpus"
LICENSE = "CC BY-SA 4.0"
SOURCE_URL = "https://huggingface.co/datasets/MWirelabs/meitei-monolingual-corpus"


class MiraAdminClient:
    def __init__(self, base_url: str, username: str, password: str, totp_code: str = ""):
        self.base_url = base_url.rstrip("/")
        self.cookies = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cookies))
        self.username = username
        self.password = password
        self.totp_code = totp_code

    def _request(self, path: str, payload=None, headers=None):
        body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request_headers = {"Accept": "application/json"}
        if body is not None:
            request_headers["Content-Type"] = "application/json"
        request_headers.update(headers or {})
        # Attach the cookie-jar values explicitly so custom opener wrappers and
        # urllib implementations preserve the same session semantics.
        cookie_header = "; ".join(f"{cookie.name}={cookie.value}" for cookie in self.cookies)
        if cookie_header:
            request_headers["Cookie"] = cookie_header
        request = urllib.request.Request(
            self.base_url + path, data=body, headers=request_headers,
            method="GET" if body is None else "POST",
        )
        try:
            with self.opener.open(request, timeout=120) as response:
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Mira request failed ({exc.code}) at {path}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Could not reach Mira at {self.base_url}: {exc.reason}") from exc

    def login(self):
        payload = {"username": self.username, "password": self.password}
        if self.totp_code:
            payload["totp_code"] = self.totp_code
        self._request("/api/admin/login", payload)
        if not any(cookie.name == "mira_admin_session" for cookie in self.cookies):
            raise RuntimeError("Mira login did not issue an admin session cookie.")
        if not any(cookie.name == "mira_admin_csrf" for cookie in self.cookies):
            raise RuntimeError("Mira login did not issue the admin CSRF cookie.")
        return self

    def import_batch(self, rows: list[dict]) -> dict:
        csrf = next((cookie.value for cookie in self.cookies if cookie.name == "mira_admin_csrf"), "")
        if not csrf:
            raise RuntimeError("Admin CSRF cookie is missing; sign in again.")
        return self._request(
            "/api/admin/language-dataset/import", rows,
            headers={"X-CSRF-Token": csrf},
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mira-url", default=os.getenv("MIRA_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--username", default=os.getenv("MIRA_ADMIN_USERNAME"))
    parser.add_argument("--password", default=os.getenv("MIRA_ADMIN_PASSWORD"))
    parser.add_argument("--totp-code", default=os.getenv("MIRA_ADMIN_TOTP_CODE", ""))
    parser.add_argument("--batch-size", type=int, default=250)
    parser.add_argument("--limit", type=int, default=0, help="Optional row limit; 0 imports the full source split.")
    args = parser.parse_args()
    if not args.username or not args.password:
        parser.error("Set MIRA_ADMIN_USERNAME and MIRA_ADMIN_PASSWORD or pass both options.")
    if not 1 <= args.batch_size <= 500:
        parser.error("--batch-size must be between 1 and 500.")
    if args.limit < 0:
        parser.error("--limit cannot be negative.")

    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise SystemExit("Install dependencies with: pip install datasets") from exc

    client = MiraAdminClient(args.mira_url, args.username, args.password, args.totp_code).login()
    dataset = load_dataset(REPO, split="train", streaming=True)
    batch: list[dict] = []
    total = inserted = skipped = 0
    for row in dataset:
        text = str(row.get("text", "")).strip()
        if not text:
            continue
        batch.append({
            "entry_type": "sentence",
            "meitei_text": text,
            "english_text": "[Monolingual corpus; no English translation supplied]",
            "transliteration": "",
            "script": "Bengali script",
            "category": "monolingual corpus",
            "source": f"{REPO} ({SOURCE_URL})",
            "license": LICENSE,
            "review_status": "unreviewed",
            "notes": "MWirelabs Meitei Monolingual Corpus. CC BY-SA 4.0. Preserve attribution; identify changes and keep adaptations under ShareAlike terms. Imported as supplied; native-speaker review required.",
        })
        target = min(args.batch_size, args.limit - total) if args.limit else args.batch_size
        if len(batch) >= target:
            batch = batch[:target]
            result = client.import_batch(batch)
            total += result["received"]
            inserted += result["inserted"]
            skipped += result["skipped"]
            print(f"Processed {total:,}; inserted {inserted:,}; duplicates skipped {skipped:,}", flush=True)
            batch = []
            if args.limit and total >= args.limit:
                break
    if batch and (not args.limit or total < args.limit):
        if args.limit:
            batch = batch[: max(0, args.limit - total)]
        if batch:
            result = client.import_batch(batch)
            total += result["received"]
            inserted += result["inserted"]
            skipped += result["skipped"]
    print(f"Finished. Processed {total:,}; inserted {inserted:,}; duplicates skipped {skipped:,}.")
    print("All records remain unreviewed. Keep CC BY-SA content and adaptations separately identified.")


if __name__ == "__main__":
    main()
