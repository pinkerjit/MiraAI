# Mira AI — native iPhone starter

This folder contains the first SwiftUI client for the local Mira server.

## What it does

- Provides a native iPhone chat screen.
- Sends chat requests to your own Mira computer using the existing `POST /api/chat` endpoint.
- Stores the server address on the iPhone.
- Requires HTTPS and does not call Gemini, OpenAI, or another hosted model provider.

## Important distinction

This first iOS version is a **private-network client**, not yet a standalone offline model running inside the iPhone. The Ollama model still runs on your own computer. The iPhone and computer must be on the same trusted Wi-Fi network.

A later stage can add on-device inference and native speech recognition/speech output. Apple Foundation Models is an option on supported iPhones with Apple Intelligence and a compatible iOS release; it must be checked at runtime and cannot be assumed available on every device or language. See Apple's [Foundation Models documentation](https://developer.apple.com/documentation/foundationmodels).

## Build with Xcode

1. On a Mac, install a current version of Xcode.
2. Open Xcode and choose **File → New → Project → iOS → App**.
3. Set Product Name to `MiraAI`, Interface to **SwiftUI**, and Language to **Swift**.
4. Replace the generated app entry file with `MiraAIApp.swift`.
5. Add `ContentView.swift` and `MiraAPI.swift` to the app target.
6. Select your iPhone 16 as the run destination, connect it, and press Run.
7. In Mira, set the server address to the HTTPS hostname configured in `.env.local` (for example, `https://mira.local` only if that is the hostname you configured).
8. Install and trust the local Caddy root certificate on the iPhone as described in the main README before connecting.

## Current limitations

- Text chat only; voice controls are not wired into this native screen yet.
- No native local model bundled in the app yet.
- The server must be running and reachable on your private Wi-Fi.
- Do not expose the Ollama or FastAPI ports directly to the public internet.
