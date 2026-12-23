# Android app integration

Mira now has an initial native Android client under [android/](android/). It uses Kotlin, Jetpack Compose, and the existing FastAPI chat endpoint.

See [android/README.md](android/README.md) for setup and current limitations. This is a client shell for a remotely hosted/self-hosted Mira server; it does not run Ollama or a language model on the phone. The Android debug APK compiles in GitHub Actions, but no APK release artifact or physical-device test is currently provided. Account authentication, voice, push notifications, offline inference, and Play Store packaging remain future work.


The matching native iOS starter is documented in [ios/MiraAI/README.md](ios/MiraAI/README.md). Both clients use the same Mira HTTP API; neither runs Ollama on-device.
