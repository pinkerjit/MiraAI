# Mira AI — Google AI Studio handoff

This repository is the starter source for Mira AI. Import it into Google AI Studio Build using **Add files (+) → Import from GitHub**.

## What is in this repository
- Mobile-first, dark violet Mira chat interface designed for iPhone Safari.
- FastAPI starter backend with a server-side Gemini 3.8 Flash integration.
- Server-side `GEMINI_API_KEY` configuration; no secret is embedded in browser code.
- Browser speech recognition where supported, with iPhone keyboard dictation as fallback.
- Browser text-to-speech, voice on/off control and stop-speaking control.
- Local chat history, language selector and installable PWA shell.

## Important instruction for Google AI Studio
Google AI Studio Build uses a full-stack web runtime with a React frontend and Node.js server runtime. This repository currently has a FastAPI/Python backend and a static HTML/CSS/JavaScript frontend. When importing, adapt the project to the AI Studio runtime as needed:

1. Convert the FastAPI chat endpoint into a secure server-side Node.js endpoint compatible with AI Studio Build.
2. Read the Gemini API key only from AI Studio's server-side Secrets panel / environment. Never expose it in client-side code.
3. Use a currently supported Gemini model (default suggestion: `gemini-3.8-flash`); allow model selection/configuration server-side.
4. Preserve the Mira UI, brand, chat behavior, mobile layout, local chat history, language selection, speech input fallback and spoken replies.
5. Add microphone permission handling appropriate for the browser preview and iPhone Safari.
6. Do not leave placeholder/mock AI replies. Verify a real server-side Gemini request in the live preview.
7. Document any runtime-specific files and environment variables created during conversion.

## Prompt to paste after importing
> Continue and finish this existing Mira AI project. Convert the backend to the native Google AI Studio Build full-stack runtime if required (React client and Node.js server). Preserve the existing Mira dark violet visual design and all working mobile-first features. Use Gemini 3.8 Flash or another currently supported Gemini model through a secure server-side endpoint. Read GEMINI_API_KEY only from the server-side Secrets panel; never place secrets in frontend code. Keep text chat, multilingual response preferences, browser speech recognition where supported, iPhone keyboard dictation fallback, text-to-speech, voice on/off, stop speaking, local chat history and PWA behavior. Make it work well on iPhone 16 Safari. Test a real Gemini request, handle API errors and microphone permission failures gracefully, and do not replace working functionality with mock UI.

## Original FastAPI version: run locally
1. Install Python 3.10 or newer.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and add your Gemini API key.
4. Run `uvicorn app:app --host 0.0.0.0 --port 8000`.
5. Open `http://127.0.0.1:8000`.

## Notes
- The app shell may be cached by the service worker, but Gemini chat requires an internet connection and a valid server-side API key.
- Speech recognition support varies by browser. On iPhone, use the iOS keyboard dictation button if in-page recognition is unavailable.
- Google AI Studio's importer may modify project files to fit its runtime. Review the converted server code and secret handling before deployment.
