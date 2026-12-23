# Mira AI — local models and offline operation

## Architecture

- **Ollama** runs the chat LLM on the computer. Mira calls only its local HTTP API.
- **faster-whisper** performs speech-to-text in the Mira backend on the computer.
- **Piper** generates speech locally from a downloaded voice model.
- **FastAPI + SQLite** hold the app and private Manipuri dictionary/transcript lab.
- The iPhone 16 opens Mira as a PWA over your private Wi-Fi. Audio is recorded in the browser and sent to your computer for local inference; audio is not sent to a cloud provider.

The first installation needs internet to download container images and model weights. After all images and models are downloaded, turn off internet and test: local inference itself does not need an internet connection. Do not expose port 8000 or 11434 to the public internet.

## Recommended starter models

| Task | Project / model | Notes |
|---|---|---|
| Chat | Ollama + `qwen2.5:3b` | Small starter model; try a larger Qwen model if the computer has enough RAM. |
| STT | faster-whisper `small` | Local Whisper inference; CPU int8 is the compatibility default. |
| TTS | Piper `en_US-lessac-medium` | Lightweight local English voice; install the matching ONNX voice and JSON config. |

Ollama supports many open models and a local REST API. See https://github.com/ollama/ollama and https://docs.ollama.com/.
faster-whisper: https://github.com/SYSTRAN/faster-whisper
Piper voice project: https://github.com/OHF-Voice/piper1-gpl
Piper voice model downloads: https://huggingface.co/rhasspy/piper-voices

## Install

1. Install Docker Desktop (Windows/macOS) or Docker Engine (Linux).
2. Copy `.env.local.example` to `.env.local` and set a unique long admin password.
3. Edit `MIRA_LOCAL_HOST` in `.env.local` to the computer's private Wi-Fi IP.
4. Run `bash scripts/setup-local.sh` on macOS/Linux or `scripts/setup-local.ps1` in Windows PowerShell. It downloads the Ollama chat model, Whisper `small` weights and Piper English voice, then starts Mira and local HTTPS. (Windows users can run the Docker commands and download steps manually from PowerShell.)
5. On the computer, open `http://localhost:8000`. On the iPhone, use the HTTPS setup below. Admin is at `/admin`.

The setup script pre-downloads the configured Whisper model. To change or prewarm a different model while online, run:
```bash
docker compose exec mira python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8', download_root='/app/models/whisper')"
```

## iPhone 16

1. Keep the computer and iPhone on the same trusted Wi-Fi network.
2. Find the computer's private IPv4 address (for example, `192.168.1.20`).
3. Transfer `mira-local-root.crt` to your iPhone, install the downloaded profile, then enable full trust under Settings → General → About → Certificate Trust Settings. Only trust the certificate generated on your own computer.
4. On iPhone Safari, open `https://192.168.1.20` (replace with your configured `MIRA_LOCAL_HOST`). Use Share → Add to Home Screen.
5. Allow microphone access when Safari asks. HTTPS is required for microphone APIs on a LAN IP.

The iPhone is a client in this architecture; Ollama, Whisper and Piper execute on the computer. Caddy provides a local HTTPS endpoint. Install and trust the generated root certificate on iPhone before using the microphone.

## Manipuri / Meitei quality

Do not assume the starter English Piper voice can speak Manipuri. Kokoro and Piper voices are language-specific, and Whisper accuracy depends on language coverage and training data. Test Meitei speech recognition with native speakers before relying on it. The admin dictionary and consented transcript corpus are a data-curation workflow, not a trained Meitei model. Building a high-quality Manipuri STT/TTS model requires properly licensed Meitei audio, accurate transcripts, speaker consent, a training/evaluation pipeline and compute. Do not silently treat English output as Meitei speech.

## Offline checklist

- Pull the Ollama model before disconnecting internet.
- Download Docker images and Whisper/Piper model files before disconnecting internet.
- Confirm `/api/health` reports the local provider and model.
- Test text chat, microphone transcription and audio playback while offline.
- Keep `data/` and `models/` backed up. They contain your local database and model weights.
- Never port-forward the Mira or Ollama ports. Use a VPN you control if remote access is needed.
