# Mira AI — private local-first AI assistant

Mira runs its AI models on your own computer. No Gemini API key, ElevenLabs account or cloud inference service is required.

## Interface and architecture

Mira's premium responsive glass UI and application architecture are documented in [UI_ARCHITECTURE.md](UI_ARCHITECTURE.md).

## What runs locally

- **Chat:** Ollama with an open model (starter: Qwen 2.5 3B).
- **Speech-to-text:** faster-whisper, loaded locally on first use.
- **Text-to-speech:** Piper with a downloaded local ONNX voice.
- **Backend and data:** FastAPI + SQLite.
- **Clients:** responsive web app/PWA, native iOS SwiftUI starter, native Android Kotlin/Jetpack Compose starter, and private admin workspace.

The public chat and admin voice lab both include microphone transcription and local voice playback. Audio is processed by your computer's local model services; recordings are not retained by Mira after transcription. The app does not upload audio to an AI cloud provider.

## Web, iOS and Android architecture

The computer or configured server is the inference host. The web PWA, native iOS starter and native Android starter are clients that connect to Mira's FastAPI API over HTTPS. Neither mobile client currently runs Ollama or a language model on the phone. For a private LAN setup, connect devices only over trusted Wi-Fi and configure HTTPS certificates appropriately. This repository does not yet represent a public cloud deployment.

## Native mobile clients

- **Android:** Kotlin + Jetpack Compose starter in [android/](android/). It supports HTTPS chat with `POST /api/chat` and keeps a limited local chat history. See [android/README.md](android/README.md).
- **iOS:** SwiftUI starter in [ios/MiraAI/](ios/MiraAI/). It supports HTTPS chat with `POST /api/chat`. See [ios/MiraAI/README.md](ios/MiraAI/README.md).
- Both are client shells. Account login, cross-device sync, native voice, push notifications, offline inference and store distribution are not complete.
- Android debug APK compilation is covered by GitHub Actions. CI compilation is not the same as physical-device testing or Play Store release.

## Quick start

1. Install Docker Desktop (Mac/Windows) or Docker Engine (Linux).
2. Copy `.env.local.example` to `.env.local`.
3. Set a strong unique `MIRA_ADMIN_PASSWORD`; set `MIRA_COOKIE_SECURE=true` when serving Mira over HTTPS (leave false only for local HTTP development).
4. Run `bash scripts/setup-local.sh` (macOS/Linux) or `scripts/setup-local.ps1` (Windows PowerShell).
5. Open `http://localhost:8000`; admin: `http://localhost:8000/admin`.

The setup script pulls the Ollama container and the configured chat model. Speech dependencies are included in the Mira container. Whisper downloads its model on first transcription unless prewarmed. Piper requires a voice's `.onnx` and matching `.onnx.json` files under `models/piper/`.

Detailed setup, iPhone LAN access, offline preparation and language limitations: [LOCAL_MODELS.md](LOCAL_MODELS.md).

## Manipuri / Meitei language lab

See [MANIPURI_OPEN_SOURCE_RESOURCES.md](MANIPURI_OPEN_SOURCE_RESOURCES.md) for an evaluated catalogue of open-source Manipuri datasets, models, tokenizers, speech resources, OCR projects and WordNet work, including license cautions.

The admin workspace includes:
- Meitei / Manipuri dictionary CRUD.
- Speech transcript collection, translations, source/contributor codes, explicit consent and review statuses.
- Local voice lab for recording a sample, running local STT, and testing local TTS.
- Export of approved transcripts with explicit consent only.

**Important:** the default Piper voice is English, not Manipuri. Whisper may not accurately recognize Meitei. The app does not claim otherwise. Dictionary entries and transcripts are curated data, not a trained Meitei speech model. A good Meitei STT/TTS system requires licensed audio, native-speaker reviewed transcripts, speaker consent, training/evaluation and compute. Never approve a transcript without checking it with a fluent speaker.

## Data and privacy

- Chat history and preferences are stored in the browser's local storage.
- Admin dictionary and transcript corpus are stored in `data/mira.db`.
- Ollama weights, Whisper weights and Piper voice files stay in local model folders / Docker volumes.
- The app does not automatically collect user speech or chat as training data.
- Only save contributed speech/text into the admin corpus when the contributor knowingly consents.
- Do not expose port 8000 or Ollama's port to the public internet. Keep your Wi-Fi trusted and protect the admin password.
- Back up `data/`, `models/` and the Ollama Docker volume.

## Local model configuration

See `.env.local.example`. Change `MIRA_MODEL` to another model already supported by Ollama and pull it before use. Small models are faster but less capable. The correct model depends on your computer's RAM, CPU and GPU. The iPhone acts as a client and does not need to download the full model.

## Development

```bash
pip install -r requirements-local.txt
cp .env.local.example .env.local
uvicorn app:app --host 0.0.0.0 --port 8000
```

Run Ollama separately and set `OLLAMA_BASE_URL` to its local address. For Docker, use `docker compose up -d --build`.

## Current limitations

- This is a local-first computer/server-hosted build, not an on-device AI model for iOS or Android.
- Safari microphone access on a private LAN may require HTTPS / a trusted certificate. Text chat works without microphone permission.
- The starter TTS voice is English. Manipuri voices and high-quality Meitei STT require language-specific models/datasets.
- The admin workspace uses expiring, opaque cookie sessions; only SHA-256 hashes of session tokens are stored in SQLite. Mutating admin requests require a double-submit CSRF token, and sign-in attempts are rate-limited. Set `MIRA_COOKIE_SECURE=true` for HTTPS deployments. Admin credentials remain environment secrets and must be strong; they are not stored in the user database. Optional passkeys/2FA, account lockout, shared rate limiting, monitoring and a production security review remain outstanding. API rate limits are still per-process and are not a substitute for a shared limiter in a multi-worker/public deployment.
- Do not import this local stack into a cloud-only builder if the goal is fully offline operation.


## Product roadmap and funding

See [ROADMAP.md](ROADMAP.md) for the planned security, subscriptions, sponsorship and community-funding work. Payments and subscriptions are **not enabled** in this local-first starter. Do not collect payment details until account security, privacy terms, tax/compliance requirements and a verified payment provider are in place.


## 30,000-entry Meitei dataset

The admin workspace now includes a batch importer and browser for 10,000 words, 10,000 phrases and 10,000 sentences. The database starts empty; source data must be imported with provenance and license metadata, then reviewed by fluent speakers. See [DATASET_SOURCES.md](DATASET_SOURCES.md) for candidate datasets, licensing restrictions and the import format.


### Import real Meitei datasets

Use [MEITEI_DATASET_IMPORT.md](MEITEI_DATASET_IMPORT.md) and run `python scripts/prepare_meitei_datasets.py` on the Mira host after accepting the Hugging Face dataset access conditions. The script prepares 10,000 word, phrase and sentence JSON records with source/license metadata for the admin importer. The UKC word data is CC BY-NC-SA 4.0 (non-commercial); keep it out of commercial releases unless separately licensed. Generated data files remain local under `data/imported/`.

## Final feature integration plan

The complete staged feature inventory is maintained in [FINAL_FEATURE_PLAN.md](FINAL_FEATURE_PLAN.md). This is a delivery plan, not a claim that every listed capability is implemented. Features are marked by status and must pass their acceptance checks before being described as available.

## Account security foundation

A first-party account portal is available at `/account`. It provides registration, sign-in, PBKDF2-HMAC-SHA256 password hashing, opaque server-side sessions, profile-name updates, session listing/revocation, password change, account export/deletion, and user-scoped conversation storage APIs. Session cookies are HttpOnly and SameSite=Lax; set `MIRA_COOKIE_SECURE=true` behind HTTPS. Unsafe authenticated account requests require the double-submit CSRF token header. Profile images accept validated JPG/PNG/WEBP signatures up to 2 MB.

**Deployment note:** this is an initial account foundation, not a complete public-production security certification. The existing admin endpoints still use their legacy HTTP Basic gate. Email password-reset delivery is disabled until an outbound mail provider and verified reset flow are configured. TOTP/passkeys are not yet implemented. Account conversation APIs exist, but the existing chat browser UI still stores its active workspace in localStorage and has not yet been migrated to automatic account sync. Before public exposure, add shared rate limiting, email verification, recovery delivery, MFA/passkeys, security review and backup/restore testing.

## Advanced assistant functions

The chat toolbar now discovers installed Ollama models from `/api/models`; selecting another installed model applies to the next turn and leaves the current conversation history intact. Assistant modes include Balanced, Coding (fenced code output), Reasoning (concise rationale, not private hidden reasoning) and Task planning. Messages support copy, edit-and-resubmit, regenerate, and stopping a streamed answer; stopped partial text is retained. The sidebar search filters saved conversation titles and message text on the current browser/device.

Optional **web search with citations** uses a SearXNG instance with JSON search enabled. Configure `MIRA_SEARCH_URL` to its base URL. Search is opt-in per prompt; Mira includes up to six retrieved results as untrusted evidence and asks the model to cite numbered sources and URLs. Search is unavailable until a provider is configured.

Optional **image generation** uses a local AUTOMATIC1111-compatible Stable Diffusion API. Configure `MIRA_IMAGE_URL` to its base URL (for example, a local API endpoint) and enable its API. The Create image control sends the description to that service. No image-generation model or server is bundled by default.

These integrations are opt-in and are not currently deployed or live-tested. Only models already pulled into the Ollama server appear in the selector. Conversation search is browser-local; it does not search another device or server account. Model selection does not install or download models automatically.

## Meitei language API foundation

- `GET /api/language/status` reports actual database counts and explicitly reports whether a dedicated model, OCR provider and native-speaker evaluation are available.
- `POST /api/language/translate` first checks exact bilingual matches in the imported parallel corpus. If no match exists, it can use a locally installed, rights-checked Ollama model configured with `MIRA_MEITEI_MODEL`. Model outputs are labelled machine-generated and unreviewed. Without an exact match or configured model, the endpoint returns a clear 503 rather than inventing a translation.
- The same endpoint accepts `task: "correct"` for model-assisted spelling/grammar suggestions. These are not validated corrections.

The current MIT parallel dataset supports Meitei Mayek and English only. The separate MWirelabs monolingual corpus is Bengali-script Meitei under CC BY-SA 4.0 and contains no English parallel text, so it cannot by itself power Bengali-to-English translation. Romanized Manipuri needs its own reviewed parallel data. No verified script-conversion mapping, production Meitei OCR pipeline, trained dedicated model, or native-speaker benchmark is bundled yet. Do not describe those features as complete.

The current 30,000 target is not a claim of 30,000 imported or reviewed records. The existing preparation script creates 20,000 phrase/sentence examples from the MIT parallel corpus (10,000 each); it does not create a 10,000-word lexicon. The separate Bengali-script corpus importer can import source sentences with CC BY-SA attribution, but it does not provide English translations. Check live `/api/language/status` after imports to see the real counts.


## Android build and mobile status

The native Android starter lives in `android/` and its debug APK compile is checked by [Android build workflow](.github/workflows/android-build.yml). The native iOS starter lives in `ios/MiraAI/`. Neither client has yet been validated on a physical device or released through an app store. See [ANDROID_APP.md](ANDROID_APP.md) and [VOICE_PRODUCTIVITY_CLOUD_ROADMAP.md](VOICE_PRODUCTIVITY_CLOUD_ROADMAP.md) for current boundaries and next steps.


## Email password recovery

The account page includes a **Forgot password?** flow. Configure `MIRA_PUBLIC_BASE_URL` with the canonical HTTPS origin and set `MIRA_SMTP_HOST`, `MIRA_SMTP_PORT`, `MIRA_SMTP_FROM`, and the SMTP credentials in the server environment. Port 587 with STARTTLS is the default; set `MIRA_SMTP_SSL=true` for an implicit-TLS SMTP endpoint. Never commit mail credentials or place them in frontend code. `MIRA_SMTP_TIMEOUT` bounds connection time.

Reset requests return the same generic message whether or not an account exists. When an account is found, Mira emails a cryptographically random one-time link; only its SHA-256 token hash is stored in SQLite. Links expire after 30 minutes. Successful reset validates the new password, consumes all outstanding reset links, and revokes every active session for that account. SMTP delivery errors are logged without logging the reset token or recipient; the API keeps its generic response to avoid account enumeration. Use a real HTTPS base URL and test delivery with your mail provider before enabling this publicly. Email verification and MFA enrollment/recovery remain separate work items.


## Shared Redis rate limiting

Mira uses an atomic Redis sliding-window limiter for chat, voice, account authentication, password recovery, and admin endpoints whenever `MIRA_REDIS_URL` is configured. The Lua script performs expiry, counting, insertion, and TTL updates atomically, so multiple Mira workers share the same limits. The client IP is taken from the direct network peer; forwarded headers are not trusted automatically.

For the included Docker Compose stack, Redis runs privately on the Compose network with AOF persistence and no host port published. Mira is configured to require that Redis service. For a public deployment, set `MIRA_REDIS_URL` to a private Redis endpoint (prefer TLS and authentication when crossing hosts) and set `MIRA_RATE_LIMIT_REQUIRE_SHARED=true`. If Redis is configured but unavailable, limited endpoints return HTTP 503 rather than silently falling back to process-local limits. If shared mode is not required and Redis is not configured, local development uses the in-memory fallback.

Tune per-minute limits with `MIRA_CHAT_LIMIT`, `MIRA_TRANSCRIBE_LIMIT`, `MIRA_SPEAK_LIMIT`, `MIRA_AUTH_REGISTER_LIMIT`, `MIRA_AUTH_LOGIN_LIMIT`, `MIRA_AUTH_RECOVERY_LIMIT`, `MIRA_ADMIN_LOGIN_LIMIT`, and `MIRA_ADMIN_API_LIMIT`. Redis is infrastructure for rate limiting only; it does not replace HTTPS, account security, or monitoring.


## Admin authenticator-app two-factor authentication

Admin login can require RFC 6238 TOTP codes from standard authenticator apps. Generate a unique Base32 secret on the server, store it only in the server environment as `MIRA_ADMIN_TOTP_SECRET`, and set `MIRA_ADMIN_TOTP_REQUIRED=true`. Configure the same secret manually in your authenticator app as a time-based six-digit code. Never commit the secret or share it in chat.

When enabled, username and password alone cannot create an admin session. Accepted time-step counters are stored in SQLite and updated in a serialized transaction to prevent code replay, including concurrent attempts. Missing or malformed secrets fail closed. This milestone does not include self-service enrollment, QR provisioning, or recovery codes; keep a secure backup of the secret. With the setting false, existing admin login remains unchanged.


## Meitei speech recognition (Shruti)

Mira can use the Apache-2.0 Shruti Manipuri model through the optional `shruti-onnx` package. It recognises Manipuri/Meitei and English speech and emits Meitei in Meitei Mayek. Select **Meitei / Manipuri** in the app language selector; Mira automatically routes that speech request to Shruti. Rebuild the container after changing local requirements. Optionally set `MIRA_ASR_PROVIDER=shruti` to use Shruti for every voice transcription, including English. The first transcription downloads the model; later use can work offline with the model cached. Audio is processed by the Mira host server, not by the iPhone browser in this integration.

The default remains `faster-whisper`. If Meitei is selected while that provider is active, Mira returns a clear 503 rather than pretending Whisper supports Meitei. This integration is an initial model path, not a claim of native-speaker accuracy: test with varied speakers, dialects, code-switching and real microphone recordings before production use. Shruti's published evaluation is limited and reports known weaknesses; see [Shruti Manipuri](https://udgamlabs.com/models/shruti/manipuri) and the [Shruti source repository](https://github.com/udgamlabs/shruti). Model and runtime are Apache-2.0.


## Experimental Meitei Mayek text-to-speech

Mira includes an optional local integration for the Apache-2.0 [AI4Bharat Indic Parler-TTS](https://huggingface.co/ai4bharat/indic-parler-tts) checkpoint. Its model card lists Manipuri and the speakers Laishram and Ranjit. Choose **Meitei / Manipuri** in the language selector and **Indic Parler · Meitei** in voice output. The integration sends the text to the local model and returns WAV audio. Speaker, speed and pitch controls are passed to the model. The default Piper voice remains unchanged.

This model is gated on Hugging Face: the server operator must sign in, accept the model's access conditions and provide a Hugging Face token in the server environment if required. Install the optional, large dependencies with pip install -r requirements-tts.txt, set MIRA_PARLER_MODEL=ai4bharat/indic-parler-tts, and select the Parler voice in the UI. The first use downloads model weights; subsequent use can work offline from cache. CPU inference may be slow and memory-intensive; a compatible GPU is recommended.

**Quality boundary:** Manipuri is listed as supported, but this does not prove accurate Meitei Mayek grapheme-to-speech behavior or native-speaker quality. Validate with fluent Meitei speakers before relying on it. Do not use non-commercial speech datasets in Mira's commercial build. This integration does not train a new voice or clone a user's voice.

 
### Meitei pronunciation evaluation lab

The admin Voice lab can generate an Indic Parler-TTS Meitei sample, play it back, and collect 1–5 ratings for intelligibility, pronunciation and naturalness. Reviewers may use a pseudonymous reviewer code. Saving a rating requires explicit consent. Mira stores the sample text and ratings, never the microphone recording or generated audio. Evaluation records are admin-only and are not automatically used to train a model. Collect a diverse set of native-speaker ratings before drawing conclusions about quality.


## Script-aware Meitei translation retrieval

The Language Lab now performs exact parallel-corpus lookup across explicitly labelled Meitei Mayek, Bengali-script and Romanized Manipuri entries. Romanized lookup uses only the curated `transliteration` field. When duplicate exact matches exist, reviewed records are preferred. The API returns source/license/review metadata and clearly labels the result as an exact phrase match, not a general translation engine.

The system does **not** convert between scripts by guessing. English-to-Bengali or English-to-Romanized results are returned only when the dataset contains a matching entry in that target representation. Missing matches continue to the optional local model, or return a clear unavailable response when no model is configured. Native-speaker review and broader translation coverage remain necessary.


## Experimental Meitei script converter

The Language Lab includes a partial character-mapping converter between Meitei Mayek and Bengali script. It deliberately preserves unsupported characters and reports them instead of silently dropping them. This first mapping is a development scaffold, not a complete linguistic transliteration system: vowel signs, final consonants, tone marks, conjuncts and context-sensitive spellings still require verified rules and native-speaker review. Do not use its output as publication-ready text.


## Meitei OCR image extraction

The Language Lab provides an image OCR interface and a backend proxy for a configured local OCR service. Set `MIRA_OCR_URL` to the service's full recognition endpoint. The service must accept multipart `file` and `script` fields and return JSON containing a non-empty `text` string; optional `confidence` and `script` fields are displayed when supplied. The default request timeout is 90 seconds and the upload limit is 10 MB.

Supported image MIME types are JPEG, PNG, WEBP, TIFF and BMP. PDF/document OCR is not enabled in this first version. Mira validates the upload, sends it to the configured service and does not save the image or extracted text. The service itself may have its own logging/retention, so configure it as a trusted local service. OCR availability is not the same as verified Meitei Mayek accuracy; fluent-speaker review remains required.


## Built-in Meitei OCR model (optional)

Mira can use [MWire Labs NE-OCR](https://huggingface.co/MWirelabs/ne-ocr), released under CC BY 4.0 (attribute MWire Labs and retain the license notice). The model card documents Meitei Mayek and Bengali-script Meitei recognition. It is a ViTSTR word/line recogniser: provide one tightly cropped word or line (up to about 32 characters), not a full page. Full-page layout detection and PDF OCR are not included.

To enable it on the Mira host, install the optional dependencies with `pip install -r requirements-ocr.txt`, then set `MIRA_OCR_PROVIDER=ne-ocr` and restart Mira. The first OCR request downloads the model weights (about 344 MB) and vocabulary from Hugging Face; later requests use the cached files. In Docker, install this optional requirements file in a custom image build if you want the model included; it is intentionally not part of the default image because PyTorch is large. Inference currently runs on CPU.

The model card's published character-accuracy figures are benchmark claims from its authors, not a Mira validation result. Mira does not produce confidence scores for this model. Review every result with a fluent Meitei reader before using it in a document or dataset.


## Experimental full-page Meitei OCR

The Language Lab adds a full-page image workflow when `MIRA_OCR_PROVIDER=ne-ocr`. It uses docTR's pretrained DBNet MobileNetV3 text detector (Apache-2.0) to locate word regions, then sends each crop to MWirelabs NE-OCR (CC BY 4.0) for Meitei Mayek or Bengali-script recognition. The detector is language/script agnostic at the region-localisation stage; NE-OCR performs the script recognition. docTR's documented detection predictor returns word boxes in page-relative coordinates ([docTR standalone predictors](https://mindee.github.io/doctr/latest/user_guide/standalone_predictors.html)).

Install the same optional dependencies with `pip install -r requirements-ocr.txt`. The first full-page scan also downloads docTR's pretrained detector weights. Use a sharp, upright JPG, PNG, WEBP, TIFF or BMP image (max 10 MB and 40 megapixels). The current implementation limits each image to 200 detected regions and runs on CPU; full-page requests have a 300-second timeout and a separate rate limit. The Language Lab also accepts PDF documents up to 10 MB and 10 pages. Each PDF page first uses a substantial selectable text layer when present. Pages without enough embedded text are rendered one at a time with optional pypdfium2/PDFium and passed through NE-OCR. Text-layer-only PDFs do not require the large OCR model dependencies; scanned pages still require `MIRA_OCR_PROVIDER=ne-ocr` and `requirements-ocr.txt`. pypdfium2 is Apache-2.0/BSD-3-Clause; PDFium and bundled dependencies have additional notices that must be retained when redistributing binaries. PDF OCR has a 600-second timeout and its own rate limit. Rotated-page correction, columns/layout understanding and handwritten text are not supported.

This is an experimental detection-plus-recognition pipeline, not a verified production OCR system. Generic text detection may miss stylised or low-contrast Meitei characters; word grouping and reading order may be imperfect. The NE-OCR model is applied independently to each detected word crop. Inspect and correct all output with a fluent Meitei reader before use. Mira processes uploaded images and PDFs in memory and does not save them.
