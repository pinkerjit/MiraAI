# Mira AI — final feature integration plan

This document tracks the remaining work needed to turn the current local-first foundation into a complete, secure, multilingual assistant. A checkbox is not marked complete until the feature exists in code and has passed its acceptance checks. This document does not imply that cloud services, accounts, models or integrations are already available.

## Delivery principles

- Keep local inference free and usable without an account.
- Keep private prompts, conversations, files and recordings out of advertising and training pipelines.
- Use open-source models and datasets only where licensing and provenance permit the intended use.
- Do not claim Meitei language or speech quality without native-speaker evaluation.
- Keep optional hosted services separate from the local-only experience.

## Stage 1 — chat experience

- [ ] Stop generation using request cancellation, including cleanup of partial responses.
- [ ] Edit a previous user message and regenerate from that point.
- [ ] Regenerate the most recent assistant answer.
- [ ] Copy message content and export individual conversations to PDF, TXT and Markdown.
- [ ] Search, filter and pin conversations.
- [ ] Improve Markdown, code blocks, syntax highlighting and accessible message controls.
- [ ] Add robust attachment previews, validation and upload error recovery.
- [ ] Add automated browser tests for chat, streaming, attachments and backup/restore.

Acceptance: all controls perform real actions; cancellation leaves a consistent transcript; tests cover interrupted streams and failed uploads.

## Stage 2 — accounts and security

- [x] User registration, login, logout, password hashing, secure session cookies, session expiry and CSRF protection (foundation implemented).
- [ ] Password reset delivery; the recovery endpoint remains disabled until a verified email delivery flow exists.
- [x] User-owned server-side conversation APIs and access-control tests (the chat UI still needs automatic account sync).
- [ ] Optional passkeys or two-factor authentication.
- [x] Account deletion, data export and active-session management (starter implementation).
- [ ] Admin role separation, audit events and safer recovery.
- [ ] Malware scanning and strict validation for uploaded files.
- [x] Configurable per-process rate limits for chat, voice, admin and account authentication endpoints.
- [ ] Shared rate limiting for multi-worker hosting, monitoring and dependency/security scanning.

Acceptance: automated tests prove users cannot read or modify another user's data; secrets and private content are not written to logs.

## Stage 3 — Meitei / Manipuri language intelligence

- [ ] Populate the planned dataset only from verified, permitted source records.
- [ ] Preserve Meitei Mayek, Bengali-script Meitei and Romanized Manipuri as distinct script variants.
- [ ] Add translation and transliteration APIs with source attribution.
- [ ] Add spelling and grammar correction after native-speaker review.
- [ ] Build evaluation sets and report translation quality by script and task.
- [ ] Evaluate OCR for Meitei Mayek and Bengali-script Meitei.
- [ ] Integrate a dedicated model only after license, provenance, quality and runtime checks.

Acceptance: fluent speakers review the benchmark; dataset provenance and license metadata are retained; no unlicensed or fabricated entries are included.

## Stage 4 — voice assistant

- [ ] Evaluate Meitei speech recognition with consented, licensed audio.
- [ ] Train or integrate a Meitei TTS voice only with explicit speaker consent and permitted model/data licenses.
- [ ] Add voice selection, speed and pitch controls where supported.
- [ ] Add real-time voice sessions, interruption and voice activity detection.
- [ ] Add hands-free and wake-word modes with clear microphone privacy controls.

Acceptance: publish native-speaker evaluation results; never label the English Piper voice as Meitei.

## Stage 5 — documents and productivity

- [ ] DOCX, XLSX and PPTX extraction and safe previews.
- [ ] Search across a user's document library with access controls.
- [ ] Summaries, spreadsheet analysis and presentation outlines.
- [ ] User-controlled memory with inspect, edit and delete controls.
- [ ] Reminders and calendar integration through explicit user authorization.
- [ ] Export conversations and generated documents in common formats.

Acceptance: document parsing tests include malformed files, size limits and privacy isolation.

## Stage 6 — web and model tools

- [ ] Optional web search with source citations and clear source dates.
- [ ] Image generation through a configurable provider or local model.
- [ ] Coding mode with code formatting and downloadable project files.
- [ ] Model catalogue, capability labels and safe model switching.
- [ ] Optional tool integrations with per-integration permissions and revocation.

Acceptance: tools are disabled until configured; the UI clearly distinguishes local, hosted and third-party processing.

## Stage 7 — cloud and mobile

- [ ] Select a hosting provider and deploy a hardened server.
- [ ] Configure domain, HTTPS, secrets, persistent storage and backups.
- [ ] Add opt-in encrypted cross-device synchronization.
- [ ] Add health monitoring, restore drills, quotas and cost controls.
- [ ] Test the PWA on a physical iPhone 16.
- [x] Add native iOS SwiftUI and Android Kotlin/Jetpack Compose starter clients that connect to the existing HTTPS API.
- [ ] Validate both clients on physical devices; add native voice, secure account sessions, push notifications and app-store packaging.
- [ ] Evaluate on-device inference separately.

Acceptance: successful deployment, backup restore and iPhone tests are recorded. Do not expose Ollama directly to the public internet.

## Stage 8 — community and funding

- [ ] Contributor and reviewer roles with moderation and anti-spam controls.
- [ ] Consent withdrawal and dataset contribution history.
- [ ] Dataset versioning, quality dashboards and model evaluation reports.
- [ ] Donations and transparent funding page.
- [ ] Optional subscriptions only after secure accounts, privacy/refund policies, tax review and payment-provider integration.
- [ ] Never store payment card numbers or CVVs in Mira.

Acceptance: payment webhooks are verified and idempotent; local model use remains available without subscription.

## Current known limitations

- The current product is a local-first PWA plus native iOS/Android client starters and a computer-hosted Ollama stack, not a public cloud deployment.
- Browser conversation storage is local to each device; cloud synchronization is not implemented.
- The planned 30,000-entry dataset is not yet populated in the database.
- The starter Piper voice is English; Meitei STT/TTS quality is not established.
- The existing admin gate is starter HTTP Basic authentication, not production-grade user/session security.
- Current in-memory rate limits are not sufficient for multi-worker public hosting.
- No payment, subscription, native mobile voice, wake-word system or physical-device release is currently enabled.

## Release rule

Do not mark a stage complete merely because its UI exists. Merge code only with tests and documentation, then verify it in a running environment. Cloud deployment and device testing require an actual target server/device and must be reported separately from GitHub CI.
