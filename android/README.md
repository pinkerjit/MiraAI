# Mira AI — Android starter app

This is a native Android Kotlin + Jetpack Compose client for the existing Mira server.

## Included
- Native Android chat screen.
- Configurable Mira server URL, stored in app preferences.
- Uses the existing `POST /api/chat` endpoint and request shape.
- Local chat history on the device (last 100 messages).
- HTTPS-only server connection; cleartext HTTP traffic is disabled.
- No Gemini, OpenAI, or other hosted model dependency.

## Build
1. Install Android Studio (current stable) and Android SDK Platform 35.
2. Open the `android/` directory in Android Studio.
3. Allow Gradle to sync and download the declared Android Gradle Plugin and dependencies.
4. Run the `app` configuration on an Android device or emulator (Android 8.0/API 26 or later).
5. Enter the HTTPS URL of your running Mira server.

A Gradle wrapper is not included in this starter; Android Studio can import the project and configure Gradle. A wrapper can be added from an Android Studio/Gradle environment.

## Important limitations
- This is a native Android **client**, not an on-device LLM. The Mira backend and Ollama model must be running on a reachable computer/server.
- The Android debug APK has been compiled successfully by the repository's GitHub Actions workflow; no physical-device test or Play Store release has been completed.
- No account login/session integration, cross-device sync, voice controls, push notifications, offline model, or Play Store packaging is included yet.
- Conversation history is stored in app preferences on this device. Do not treat it as encrypted cloud backup.
- The client requires HTTPS and uses the Android platform trust store. A private Caddy certificate must be installed and trusted on the device before connecting.
- Do not expose Ollama directly to the internet.

## iOS counterpart

Mira also has a native SwiftUI starter in [ios/MiraAI/](../ios/MiraAI/). Both clients currently use the same `/api/chat` backend and remain API clients rather than on-device AI runtimes.
