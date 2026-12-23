#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is required. Install Docker Desktop (Mac/Windows) or Docker Engine (Linux), then retry."
  exit 1
fi
if ! command -v curl >/dev/null 2>&1; then
  echo "curl is required to download the Piper voice model."
  exit 1
fi
if [ ! -f .env.local ]; then
  cp .env.local.example .env.local
  echo "Created .env.local. Edit MIRA_LOCAL_HOST to this computer's private Wi-Fi IP and set a strong MIRA_ADMIN_PASSWORD."
  read -r -p "Press Enter after editing .env.local..."
fi
mkdir -p data models/whisper models/piper
if [ ! -f models/piper/en_US-lessac-medium.onnx ]; then
  echo "Downloading local Piper English voice (about 63 MB)..."
  curl -L --fail --retry 3 -o models/piper/en_US-lessac-medium.onnx https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx
  curl -L --fail --retry 3 -o models/piper/en_US-lessac-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json
fi
docker compose up -d ollama
echo "Waiting for Ollama..."
for i in $(seq 1 60); do
  if docker compose exec -T ollama ollama list >/dev/null 2>&1; then break; fi
  sleep 2
done
MODEL="$(grep '^MIRA_MODEL=' .env.local | cut -d= -f2- | tr -d '\r' | head -n1)"
MODEL="${MODEL:-qwen2.5:3b}"
echo "Downloading local chat model: $MODEL"
docker compose exec ollama ollama pull "$MODEL"
docker compose up -d --build mira caddy
WHISPER="$(grep '^MIRA_WHISPER_MODEL=' .env.local | cut -d= -f2- | tr -d '\r' | head -n1)"
WHISPER="${WHISPER:-small}"
echo "Downloading local Whisper model: $WHISPER (this can take several minutes)..."
docker compose exec -T mira python -c "from faster_whisper import WhisperModel; WhisperModel('$WHISPER', device='cpu', compute_type='int8', download_root='/app/models/whisper')"
HOST="$(grep '^MIRA_LOCAL_HOST=' .env.local | cut -d= -f2- | tr -d '\r' | head -n1)"
echo "Waiting for local HTTPS certificate..."
for i in $(seq 1 30); do
  if docker compose exec -T caddy test -f /data/caddy/pki/authorities/local/root.crt >/dev/null 2>&1; then break; fi
  sleep 2
done
docker compose exec -T caddy cat /data/caddy/pki/authorities/local/root.crt > mira-local-root.crt || true
echo
echo "Mira: https://$HOST"
echo "Local computer only: http://localhost:8000"
echo "Admin: https://$HOST/admin"
echo "Transfer mira-local-root.crt to your iPhone, install the profile, then enable full trust in Settings > General > About > Certificate Trust Settings."
echo "Chat, Whisper STT and Piper TTS models are now installed locally. See LOCAL_MODELS.md for offline checks."
