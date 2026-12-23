# Mira AI — Google AI Studio handoff

This repository contains a mobile-first Mira AI web app intended to be opened, reviewed and extended in Google AI Studio.

## Current implementation
- FastAPI backend serving the web app and a Gemini chat endpoint.
- Gemini 3.8 Flash is the default model. The Gemini API key is read only from the server-side `GEMINI_API_KEY` environment variable.
- Responsive chat interface designed for iPhone Safari.
- Browser speech recognition where available; iPhone keyboard dictation is the fallback.
- Browser text-to-speech for spoken replies.
- Local conversation history and an installable PWA shell.
- Language preference selector, including English, Hindi, Meitei/Manipuri, Bengali and Assamese.

## Google AI Studio instructions
When continuing this repository in Google AI Studio, preserve the existing Mira branding and working features. Improve the app without exposing any API key in browser code.

Suggested instruction to AI Studio:

> Continue the existing Mira AI project. Keep its dark violet mobile-first design and make the experience excellent on iPhone Safari. Preserve the chat history, language selector, voice toggle, speech input fallback and text-to-speech. Use Gemini through a secure server-side endpoint; never put GEMINI_API_KEY in frontend JavaScript. Add polished streaming responses if supported by the backend, graceful errors, accessibility, and robust iOS PWA behavior. Do not replace working features with mock UI. Keep the project easy to deploy and document every required environment variable.

## Run locally
1. Install Python 3.10 or newer.
2. Create a virtual environment and install `requirements.txt`.
3. Copy `.env.example` to `.env` and add a Gemini API key.
4. Run `uvicorn app:app --host 0.0.0.0 --port 8000`.
5. Open `http://127.0.0.1:8000`.

## Important
The app shell may be cached by the service worker, but AI conversations require an internet connection and a valid Gemini API key. Speech recognition support varies by browser. iPhone users can use the iOS keyboard dictation button when browser speech recognition is unavailable.
