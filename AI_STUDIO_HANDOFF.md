# Mira AI — Google AI Studio handoff

Import pinkerjit/MiraAI, branch main, into Google AI Studio Build. This repo contains a FastAPI/Python starter; adapt it to the runtime AI Studio currently supports.

## Product requirement — do not change this distinction
**Public user app:** ChatGPT-style text-only chat interface. Do NOT add microphone controls, speech recognition/STT, text-to-speech/TTS, voice mode, wake word, voice recordings or audio capture to the user-facing app. Keep a polished familiar chat assistant: conversation list/new chat, message composer, send button, responsive layout, attachments and settings.

**Private admin area:** separate /admin route, accessible only after server-side administrator authentication. It contains a Manipuri / Meitei language resource workspace:
- Dictionary CRUD: read, add, edit and delete terms, meanings, examples, dialect/script labels and notes.
- Speech-to-text transcript collection: admins manually add or import text transcripts contributed by users. Store source/contributor code, optional translation, consent flag, review status and admin notes.
- Review queue: pending, approved and rejected.
- Export only approved records with explicit consent.
- Do not add any microphone/STT interface to the public app. This starter admin collection stores text transcripts; it does not capture or transcribe user audio.

## Privacy and language-data requirements
- Only include contributed transcripts where the contributor explicitly agreed to language dataset development.
- Keep consent status and source metadata; reject/hold records without consent.
- Remove names, phone numbers, addresses and other personal information before approval.
- Do not silently collect chat messages or speech from public users.
- Do not store raw audio in this initial version.
- Dictionary + text transcripts are a curated dataset, not a trained TTS/STT model. Actual speech model training requires licensed audio paired with accurate transcripts, a separate ML pipeline, evaluation and suitable compute.
- Keep the dictionary/corpus private to authenticated admins.

## Backend conversion requirements
1. Convert FastAPI endpoints to secure server-side Node.js routes supported by AI Studio Build.
2. Preserve Gemini text chat and multimodal image/PDF/TXT support, search grounding toggle, language preferences, and server-side API key handling.
3. Preserve admin endpoints for session/auth, stats, dictionary CRUD, corpus CRUD and consent-filtered export.
4. Use proper secure admin authentication. The Python starter uses HTTP Basic credentials from MIRA_ADMIN_USERNAME and MIRA_ADMIN_PASSWORD as a simple bridge; for production use secure session cookies, CSRF protection, rate limiting, lockout, password rotation and audit logging.
5. Never expose Gemini keys or admin credentials in browser JavaScript, local storage, HTML, logs or Git.
6. Use durable database storage for dictionary and corpus. The Python starter uses SQLite; configure persistent storage or migrate to a managed database. Do not rely on ephemeral container filesystems.
7. Preserve HTTPS, validation, access checks and attachment size/MIME validation.
8. Do not add STT/TTS controls or audio capture to the public UI during conversion.

## Required environment secrets/config
- GEMINI_API_KEY — server-side only.
- GEMINI_MODEL — choose a currently supported Gemini model.
- MIRA_ADMIN_USERNAME and MIRA_ADMIN_PASSWORD — server-side admin credentials for the starter; replace with secure production auth.
- Database URL or durable storage path for dictionary and transcript corpus.

## Prompt to paste into AI Studio Build
> Convert this Mira AI repository to the currently supported Google AI Studio full-stack runtime. Preserve the public product as a clean, ChatGPT-style **text-only user app**. Absolutely do not add user-facing microphone, STT, TTS, voice chat, wake word, audio recording or audio capture features. Keep the text composer, chat history, new chat, mobile layout, optional attachments and user settings.
>
> Build a separate private /admin section with real server-side authentication. Admins must be able to read, add, edit and delete a Meitei/Manipuri dictionary; manage a speech-to-text text-transcript collection manually entered/imported from contributors; record source code, optional translation, explicit consent, review status and admin notes; review pending/approved/rejected records; and export only approved records with explicit consent. Do not collect public chat content or audio automatically. Do not expose admin APIs without authentication.
>
> Keep Gemini API keys and admin secrets server-side only. Use durable database storage, not ephemeral local files. Add validation, audit-friendly timestamps, HTTPS deployment guidance, secure sessions/CSRF protection, rate limits and backups. The corpus is not a trained speech model: document that TTS/STT training requires separately licensed audio and a separate ML training pipeline. Test both the public chat and all admin CRUD flows, including unauthenticated access denial, consent filtering and mobile responsiveness. Do not mark the project complete until tests pass.

## Starter admin URL
After local setup, public chat is / and admin is /admin. Set unique server environment credentials before enabling the admin route. Use HTTPS when deployed.

## Important status
This repository is a starter and has not been deployed or penetration-tested. Verify the AI Studio conversion, secure login, persistent storage and all CRUD/export flows before using real contributor data.