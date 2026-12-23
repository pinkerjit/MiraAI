#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is required. Install Docker Desktop (Mac/Windows) or Docker Engine (Linux), then retry."
  exit 1
fi
if [ ! -f .env.local ]; then
  cp .env.local.example .env.local
  echo "Created .env.local. Edit MIRA_LOCAL_HOST to this computer's private Wi-Fi IP and set a strong MIRA_ADMIN_PASSWORD."
  read -r -p "Press Enter after editing .env.local..."
fi
mkdir -p data models/whisper models/piper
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
echo "Whisper downloads its model on first use. Piper requires a .onnx voice + matching .onnx.json under models/piper; see LOCAL_MODELS.md."
