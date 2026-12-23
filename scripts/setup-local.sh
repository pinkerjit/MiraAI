#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is required. Install Docker Desktop (Mac/Windows) or Docker Engine (Linux), then retry."
  exit 1
fi
if [ ! -f .env.local ]; then
  cp .env.local.example .env.local
  echo "Created .env.local. Edit it and set a strong MIRA_ADMIN_PASSWORD before continuing."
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
docker compose up -d --build mira
echo
echo "Mira is starting at http://localhost:8000"
echo "Admin panel: http://localhost:8000/admin"
echo "For iPhone access, find this computer's private Wi-Fi IP and open http://IP:8000"
echo "Speech models are optional: see LOCAL_MODELS.md to install Whisper and Piper voice files."
