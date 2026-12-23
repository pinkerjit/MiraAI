# Mira AI — multilingual voice and chat assistant

Mira AI is a mobile-first, ChatGPT-style assistant designed for iPhone Safari and desktop browsers.

## Features
- Gemini-powered AI chat through a FastAPI server endpoint.
- Responsive dark violet interface designed for phone screens.
- Voice input using browser SpeechRecognition when supported.
- iPhone keyboard dictation fallback when browser speech recognition is unavailable.
- Spoken replies using the browser's speech synthesis voices.
- Voice on/off control and stop-speaking button.
- Language preference selector, including English, Hindi, Meitei/Manipuri, Bengali and Assamese.
- Conversation history saved locally in the current browser.
- Installable PWA shell.

## Requirements
- Python 3.10+
- A Gemini API key from Google AI Studio: https://aistudio.google.com/app/apikey

## Run locally

### 1. Install dependencies

Windows:
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure the API key

Copy `.env.example` to `.env` and add your key:

```env
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.8-flash
```

Never put the API key in frontend JavaScript or commit your real `.env` file to GitHub.

### 3. Start Mira

```bash
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000

## Use on iPhone 16
Deploy the app to an HTTPS host, then open its URL in Safari. Use Share → Add to Home Screen to install the PWA. Allow microphone access if Safari offers it. If the in-page microphone is unsupported, use the microphone button on the iPhone keyboard to dictate into the message box.

AI responses require an internet connection and a server-side Gemini API key. Browser speech output runs on the device, but available voices and languages depend on iOS. This is not a fully offline AI model.

## Environment variables
- `GEMINI_API_KEY` — required; server-side Gemini API key.
- `GEMINI_MODEL` — optional; defaults to `gemini-2.5-flash`.

## API
- `GET /api/health`
- `POST /api/chat` with `{"messages":[{"role":"user","content":"Hello"}],"language":"auto"}`

## Google AI Studio handoff
See [AI_STUDIO_HANDOFF.md](AI_STUDIO_HANDOFF.md) for the project continuation brief and prompt.

## Security and deployment
- Do not commit `.env` or expose your Gemini key in frontend code.
- Configure the key as a server-side environment variable on your hosting provider.
- Add authentication, rate limiting and abuse protection before making a public service available to everyone.
- The service worker caches only the app shell and never caches API responses.

## License
Provided as a starter project. Review Google Gemini API terms and any third-party service terms before commercial use.
