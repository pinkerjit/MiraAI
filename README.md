# Mira AI — Local multilingual voice assistant

A simple ChatGPT-style web assistant using:
- **Ollama** for a locally hosted open model (`qwen2.5:3b` by default)
- **KokoroTTS** for local multilingual speech generation
- **FastAPI** as the backend
- Browser SpeechRecognition for microphone input, when supported

No paid API key is required. Model downloads and local compute use disk, memory, electricity and bandwidth.

## Requirements

- A computer (Windows, macOS or Linux); this project is not intended to run directly on an iPhone.
- Python 3.10+
- Ollama
- Docker Desktop (recommended for Kokoro TTS)
- A reasonably capable computer. If memory is limited, choose a smaller Ollama model.

## 1. Install and start Ollama

Install Ollama: https://ollama.com/download

Then in a terminal:

```bash
ollama pull qwen2.5:3b
```

Keep Ollama running. The API is normally available at `http://localhost:11434`.

If your computer has limited RAM, try `qwen2.5:1.5b` and set `OLLAMA_MODEL=qwen2.5:1.5b` in your environment.

## 2. Start Kokoro TTS

Install Docker Desktop: https://www.docker.com/products/docker-desktop/

Run CPU mode:

```bash
docker run -p 7860:7860 hangrylabs/kokorotts:v0.2
```

For a compatible NVIDIA GPU setup:

```bash
docker run -p 7860:7860 --gpus all hangrylabs/kokorotts:v0.2
```

Open http://localhost:7860 to check that the service is running. First start may need to download assets.

The bundled voice choices include English, Hindi, Spanish, French, Japanese, Mandarin Chinese, Italian and Brazilian Portuguese. Not every language is supported by every voice. Kokoro does not currently provide every language or regional accent; browser speech fallback may offer different voices.

## 3. Start Mira

Open a terminal in this project folder.

### Windows

Double-click `run_windows.bat`, or run:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000

## 4. How to use

- Type a message and press Enter.
- Use the microphone button for speech input (browser support and microphone permission required).
- Select a language to guide the AI response and choose the corresponding Kokoro voice.
- The Voice checkbox controls automatic spoken replies.
- Use Listen below any assistant response to replay it.

## Configuration

Copy `.env.example` to `.env` and edit the values if you want to change defaults. The app loads `.env` automatically.

Environment variables:
- `OLLAMA_URL` (default `http://localhost:11434`)
- `OLLAMA_MODEL` (default `qwen2.5:3b`)
- `KOKORO_URL` (default `http://localhost:7860`)

## Important notes

- Ollama and Kokoro are local services: they need to be running on the same computer as this app unless you deliberately configure remote service URLs.
- The web speech recognition API is browser-dependent and may use an online recognition service; it is not guaranteed to work offline. It is commonly available in Chromium-based browsers. For production-grade multilingual speech input, add a self-hosted Whisper/faster-whisper service.
- This starter keeps conversation history in page memory only; refreshing the page clears it.
- Add authentication, rate limiting, HTTPS, CSRF protection and a deployment-specific security review before exposing this app publicly. Do not expose Ollama or Kokoro ports directly to the internet.
- This is a local development starter, not a production-hardened public service.

## API

- `GET /api/health`
- `POST /api/chat` with `{"messages":[{"role":"user","content":"Hello"}],"language":"auto"}`
- `POST /api/tts` with `{"text":"Hello","voice":"af_heart"}`

## License

This starter code is provided as-is. Review the licenses and terms of the third-party models/services you choose before commercial deployment.
