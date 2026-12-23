# Mira AI Advanced — Google AI Studio handoff

Import this repository into Google AI Studio Build using **Add files (+) → Import from GitHub**. Select `pinkerjit/MiraAI`, branch `main`.

## Project state
The repository contains a working starter UI and a FastAPI backend. It is not yet converted to Google AI Studio's runtime. AI Studio must adapt the backend to its supported Node.js server runtime (and React/client structure if its importer requires it).

## Preserve and finish these features
1. Gemini chat with streaming responses and secure server-side API key handling.
2. iPhone 16 Safari responsive UI and installable PWA.
3. Voice input with microphone permission and graceful keyboard-dictation fallback.
4. Spoken replies, voice on/off, stop and replay.
5. Language preferences: English, Hindi, Meitei/Manipuri, Bengali, Assamese, Spanish, French, Japanese and Mandarin Chinese. Do not promise speech recognition support for every language; detect browser support.
6. Local conversation history, new chat, clear history and JSON export.
7. Dark/light appearance and personalization: warm, professional, concise and creative.
8. Optional memory notes, stored locally with clear controls to edit and erase them. Explain that notes are sent to Gemini with requests; do not encourage storing secrets or sensitive data.
9. Optional Google Search grounding, controlled by the user's search toggle.
10. Image/PDF/TXT attachments with previews, validation, size limits and multimodal Gemini requests.
11. Accessible loading/error states, keyboard navigation and screen-reader labels.

## Critical implementation/security instructions
- Convert the FastAPI `POST /api/chat` endpoint to a server-side Node.js endpoint suitable for AI Studio Build.
- Read `GEMINI_API_KEY` only from the server-side Secrets panel/environment. Never expose it in browser code, HTML, logs or Git.
- Use a currently supported Gemini model; start with `gemini-2.5-flash` unless the AI Studio environment recommends a newer generally available model.
- Preserve the request fields: `messages`, `language`, `web_search`, `memory`, `personality`, and optional `attachments` (MIME type, base64 data, file name).
- Use Gemini Google Search grounding only when `web_search` is true. Do not fabricate citations or search results.
- Validate attachment MIME types and sizes server-side; reject oversized/unsupported files. Never execute uploaded files.
- Do not persist uploaded files unless the user explicitly asks.
- Keep secrets out of local storage. Memory notes are optional and device-local; show users that notes are sent with prompts.
- Do not claim wake-word listening is always-on. Browsers/iOS restrict background microphone access. If offering “Hey Mira”, label it experimental and page-active only.
- Do not claim full offline AI. The current Gemini API requires internet.
- Add authentication, rate limits and quotas before public production deployment.
- No mock responses. Test an actual Gemini API request in the AI Studio preview and verify error states.

## Prompt to paste into Google AI Studio Build
> Upgrade this imported repository into **Mira AI Advanced**, a polished, production-minded, mobile-first assistant for iPhone 16 Safari. First inspect the existing files and preserve the Mira identity and current working features. Convert the Python FastAPI backend to the supported Google AI Studio full-stack Node.js runtime and use React only if required by the runtime. Implement a secure server-side Gemini endpoint using the GEMINI_API_KEY from the server Secrets panel only. Use a currently supported Gemini model, defaulting to gemini-2.5-flash unless a newer generally available model is recommended.
>
> Preserve and finish: responsive chat UI, streamed Gemini replies, voice input, spoken replies, language preferences, voice controls, local chat history, new chat, clear history, JSON export, dark/light theme, assistant personality settings, optional device-local memory notes, optional Google Search grounding, and image/PDF/TXT uploads with previews and strict server-side validation. Pass language, personality, memory and web_search settings to the backend. Use Gemini multimodal input for attachments and Google Search grounding only when enabled. Never expose API keys in client code. Make the PWA installable on iPhone, handle microphone permissions and unsupported speech features gracefully, and provide clear offline/network messaging. Do not claim always-on wake-word or offline Gemini operation. Add robust loading, error, empty and rate-limit states, accessible controls and deployment instructions. Run the project, test a real Gemini request, test image and PDF handling, inspect browser console/server errors, and fix issues before declaring completion. Do not replace features with placeholder UI.

## Original starter run instructions
1. Install Python 3.10+.
2. `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `GEMINI_API_KEY`.
4. `uvicorn app:app --host 127.0.0.1 --port 8000`.
5. Open `http://127.0.0.1:8000`.

AI Studio should use its own runtime after import; these Python instructions are for the original starter only.
