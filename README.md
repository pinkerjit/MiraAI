# Mira AI — ChatGPT-style text assistant + private Manipuri admin lab

Mira AI's public user interface is a clean, mobile-first, text-only chat experience inspired by familiar AI chat apps. Speech-to-text and text-to-speech controls are intentionally excluded from the user app.

## Public user app
- Gemini-powered text chat through a server-side API.
- Responsive iPhone Safari interface and installable PWA.
- Chat history stored locally in the browser.
- Optional device-local memory notes, personality preferences and Google Search grounding.
- Image, PDF and TXT attachments for Gemini understanding.
- No user-facing microphone, speech-to-text, text-to-speech or voice conversation controls.

## Private administrator area
Open `/admin` and sign in with server-configured credentials.
- Manipuri / Meitei dictionary: add, search, edit and delete words, meanings, examples, dialect/script and notes.
- Speech-to-text text collection: admin can enter and curate contributed transcripts, translations, source codes, consent status and review status.
- Review workflow: pending, approved and rejected.
- Export only approved records with explicit consent as JSON.
- SQLite storage; configure a persistent disk path for hosted deployment.

**Data protection:** only collect transcripts from people who knowingly consent to language dataset use. Remove names, phone numbers, addresses and other identifying details before approval. This panel accepts text transcripts; it does not record or transcribe audio. Do not upload raw voice recordings without a separately designed consent, retention and access process.

The dictionary and text corpus are curated resources, not a trained TTS/STT model. Training a real Manipuri speech model requires properly licensed audio paired with accurate reviewed transcripts, a separate model pipeline, evaluation and appropriate compute. No TTS/STT features are exposed in the public user app.

## Setup
1. Install Python 3.10+.
2. Install: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`.
4. Set `GEMINI_API_KEY`, `MIRA_ADMIN_USERNAME`, and a long unique `MIRA_ADMIN_PASSWORD`.
5. Run: `uvicorn app:app --host 127.0.0.1 --port 8000`.
6. User chat: `http://127.0.0.1:8000/`; admin: `http://127.0.0.1:8000/admin`.

Never commit real credentials. Use HTTPS for any hosted deployment. Set `MIRA_DB_PATH` to a persistent disk location; ephemeral server storage can lose the dictionary and corpus on restart/redeploy. Back up the database securely.

## Google AI Studio handoff
See [AI_STUDIO_HANDOFF.md](AI_STUDIO_HANDOFF.md). The importer must adapt the FastAPI backend to its supported runtime while preserving server-side admin authentication, database persistence, and private admin routes. Keep admin APIs inaccessible without authentication. Do not put admin credentials in frontend source or client-side storage.

## Security before public launch
Add rate limits and quotas to chat, CSRF protections where applicable, secure session management for admin, audit logging, database backups, and production-grade secrets management. Use HTTPS. Basic auth in this starter is a development bridge; for production, use a proper admin session/login provider with secure cookies, CSRF protection, lockout/rate limiting and password rotation.
