$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  throw "Docker Desktop is required. Install and start Docker Desktop, then retry."
}
if (-not (Test-Path ".env.local")) {
  Copy-Item ".env.local.example" ".env.local"
  Write-Host "Edit .env.local: set MIRA_LOCAL_HOST to this PC's Wi-Fi IPv4 address and choose a strong MIRA_ADMIN_PASSWORD."
  notepad .env.local
  Read-Host "Press Enter after saving .env.local"
}
New-Item -ItemType Directory -Force -Path "data","models/whisper","models/piper" | Out-Null
$voice = "models/piper/en_US-lessac-medium.onnx"
if (-not (Test-Path $voice)) {
  Invoke-WebRequest -Uri "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx" -OutFile $voice
  Invoke-WebRequest -Uri "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json" -OutFile "$voice.json"
}
$envLines = Get-Content ".env.local"
$model = ($envLines | Where-Object { $_ -match "^MIRA_MODEL=" } | Select-Object -First 1) -replace "^MIRA_MODEL=",""
if (-not $model) { $model = "qwen2.5:3b" }
docker compose up -d ollama
docker compose exec -T ollama ollama pull $model
docker compose up -d --build mira caddy
$whisper = ($envLines | Where-Object { $_ -match "^MIRA_WHISPER_MODEL=" } | Select-Object -First 1) -replace "^MIRA_WHISPER_MODEL=",""
if (-not $whisper) { $whisper = "small" }
docker compose exec -T mira python -c "from faster_whisper import WhisperModel; WhisperModel('$whisper', device='cpu', compute_type='int8', download_root='/app/models/whisper')"
docker compose exec -T caddy cat /data/caddy/pki/authorities/local/root.crt | Set-Content -Encoding ascii "mira-local-root.crt"
$hostName = ($envLines | Where-Object { $_ -match "^MIRA_LOCAL_HOST=" } | Select-Object -First 1) -replace "^MIRA_LOCAL_HOST=",""
Write-Host ""
Write-Host "Mira: https://$hostName"
Write-Host "Admin: https://$hostName/admin"
Write-Host "Transfer mira-local-root.crt to iPhone, install the profile, and enable full trust in Settings > General > About > Certificate Trust Settings."
