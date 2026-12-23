# Mira AI — deployment note

Mira's local-first build is developed on the `local-ai-stack` branch.

**Do not import this branch into a cloud-only builder if your requirement is fully local/offline inference.** Google AI Studio Build is a hosted development/runtime environment and cannot bundle Ollama, local Whisper model weights, Piper voice files and persistent on-device storage into an offline iPhone app.

Use the Docker Compose setup in [LOCAL_MODELS.md](LOCAL_MODELS.md):
- Ollama runs the chat model on your computer.
- faster-whisper runs speech recognition on your computer.
- Piper runs speech synthesis on your computer.
- The iPhone connects to the computer over private Wi-Fi.

If you later choose a hosted deployment, that is a different architecture and may send prompts/audio to a server outside your home network. Keep the local-only provider and do not add cloud API fallbacks unless you explicitly change that requirement.
