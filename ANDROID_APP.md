# Android app integration

Mira now has an initial native Android client under [android/](android/). It uses Kotlin, Jetpack Compose, and the existing FastAPI chat endpoint.

See [android/README.md](android/README.md) for setup and current limitations. This is a client shell for a remotely hosted/self-hosted Mira server; it does not run Ollama or a language model on the phone. APK generation, account authentication, voice, push notifications, offline inference, and physical-device validation remain future work.
