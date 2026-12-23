# Mira AI Advanced — multilingual voice and chat assistant

Mira AI Advanced is a mobile-first assistant for iPhone Safari and desktop browsers, designed for Google AI Studio handoff.

## Advanced features
- Gemini-powered chat through a server-side FastAPI endpoint.
- Mobile-first dark violet interface, with an optional light theme.
- Browser voice input and spoken replies, voice on/off and stop-speaking controls.
- Language preferences: English, Hindi, Meitei/Manipuri, Bengali, Assamese, Spanish, French, Japanese and Mandarin Chinese.
- Local conversation history, new-chat and clear-history controls.
- Export conversation history as a JSON file.
- Personalization settings: warm, professional, concise or creative response style.
- Optional user-controlled memory notes stored in browser local storage and sent with chat requests.
- Optional Google Search grounding for current-information questions.
- Image, PDF and TXT attachments for Gemini multimodal understanding (up to four files, 8 MB each).
- Installable PWA shell for iPhone home screen.

## Run locally
1. Install Python 3.10+.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `GEMINI_API_KEY`.
4. Optional: set `GEMINI_MODEL=gemini-2.5-flash`.
5. Run: `uvicorn app:app --reload --host 127.0.0.1 --port 8000`.
6. Open `http://127.0.0.1:8000`.

Get an API key from https://aistudio.google.com/app/apikey. Never put the key in frontend JavaScript or commit a real `.env` file.

## Use on iPhone 16
Deploy behind HTTPS, open the URL in Safari, then use Share → Add to Home Screen. Allow microphone access. Speech recognition varies by browser; if unavailable, use iPhone keyboard dictation. Spoken replies use the voices installed on iOS.

The AI request requires internet and a server-side Gemini key. Browser speech output is local, but the AI model is hosted; this is not a fully offline assistant.

## Google AI Studio handoff
Read [AI_STUDIO_HANDOFF.md](AI_STUDIO_HANDOFF.md). Import this repository through Google AI Studio Build → Add files → Import from GitHub. AI Studio should convert the current FastAPI/static app to its supported full-stack runtime, preserve all features and verify the real API.

## Security before public launch
- Keep `GEMINI_API_KEY` server-side only.
- Add user authentication, rate limiting, request quotas and abuse protection.
- Set upload size and MIME restrictions (already enforced in the starter backend).
- Do not treat browser-local memory as secure storage for sensitive information.
- Review Gemini API terms, data handling and costs before commercial use.

## API
- `GET /api/health`
- `POST /api/chat`: messages, language, web_search, memory, personality and optional attachments.

This is a starter project; test the converted AI Studio deployment before sharing it publicly.
