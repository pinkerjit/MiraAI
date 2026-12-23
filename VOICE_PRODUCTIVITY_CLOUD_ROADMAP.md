# Mira AI — Voice, Productivity, Cloud, Community and Integrations Roadmap

This document tracks the remaining capabilities requested for Mira AI. A roadmap item is not an implementation claim. Features become complete only after implementation, automated tests, documented configuration, and (where applicable) real-device or deployment validation.

## 1. Voice assistant

### Current baseline
The starter stack uses faster-whisper for speech-to-text and an English Piper voice for text-to-speech. Meitei recognition quality and a natural Meitei voice have not been validated. Do not advertise Meitei speech support as production-ready.

### Staged work
- [ ] Benchmark Meitei speech recognition with licensed, consented, native-speaker audio and held-out speakers.
- [ ] Build a consented Meitei speech corpus with dialect, script, speaker, recording, transcript, and license provenance.
- [ ] Evaluate Meitei TTS candidates; collect speaker consent and establish voice rights before training or distribution.
- [ ] Add a voice registry and multiple selectable voices, with language/locale metadata.
- [ ] Add safe speed and pitch controls where the selected TTS engine supports them.
- [ ] Build a full-duplex voice session with streaming STT/TTS, barge-in, cancellation, and recovery.
- [ ] Add configurable VAD with push-to-talk fallback and clear microphone state.
- [ ] Add hands-free continuous conversation with explicit user opt-in and visible listening indicators.
- [ ] Treat wake-word detection as a separate opt-in local component; no always-on recording by default.
- [ ] Add pronunciation dictionaries and multilingual text normalization, then evaluate with native speakers.

### Acceptance criteria
- Published word error rate and test-set description for Meitei STT.
- Native-speaker ratings and intelligibility tests for each Meitei voice.
- Interrupting speech cancels playback and stops the active response promptly.
- Microphone permissions, listening state, retention, and consent are visible and documented.
- English starter voice is never represented as a Meitei voice.

## 2. Documents and productivity

### Current baseline
The chat supports limited PDF/TXT attachment extraction for a prompt. This is not a searchable document library or robust office-document analysis. Conversation backup exists as JSON; PDF/TXT/Markdown export and long-term user-controlled memory are separate features.

### Staged work
- [ ] Add DOCX parsing, safe text extraction, and document summarization.
- [ ] Add XLSX workbook/sheet inspection, formula/value distinction, and tabular analysis.
- [ ] Add PPTX slide text extraction and presentation summarization.
- [ ] Improve PDF extraction with page references, scanned-PDF OCR pipeline, size/page limits, and extraction diagnostics.
- [ ] Create a per-account document library with metadata, ownership, deletion, and retention controls.
- [ ] Index document chunks and support permission-scoped search with citations/page references.
- [ ] Add conversation export to PDF, plain text, and Markdown.
- [ ] Add user-controlled memory with inspect, edit, pause, and delete controls; do not silently store sensitive content.
- [ ] Add reminders and task management with timezone-aware scheduling and notification preferences.
- [ ] Add calendar integration through explicit account connection and least-privilege scopes.

### Acceptance criteria
- File type, size, page/sheet/slide, and decompression limits are enforced.
- Documents are isolated by account; deletion removes source and derived indexes.
- Answers cite document names and page/slide/sheet locations where available.
- Spreadsheet calculations are reproducible and do not silently treat formulas as cached values.
- Memory is user-visible and user-controllable.

## 3. iPhone and cloud

### Current baseline
The PWA and starter native clients for iOS (SwiftUI) and Android (Kotlin/Jetpack Compose) can connect to a Mira server over HTTPS. The project has not been validated on a public cloud deployment or on physical iPhone/Android devices. The mobile apps are API clients, not on-device model runtimes.

### Staged work
- [ ] Select and document a hosting target, CPU/GPU sizing, storage, backup, and operational budget.
- [ ] Deploy to a staging server with HTTPS, health checks, persistent volumes, monitoring, and rollback.
- [ ] Complete production security review before public access: secure cookies, CSRF, shared rate limits, email verification/recovery, MFA/passkeys, hardened admin auth, secrets management, and abuse controls.
- [ ] Add secure remote access using TLS and account-scoped authorization; never expose Ollama directly to the public internet.
- [ ] Migrate the chat UI to authenticated server-side conversation sync with conflict handling and offline queueing.
- [ ] Add encrypted backups with key management, restore drills, and documented recovery objectives.
- [x] Add starter native iOS and Android API clients; document build and security boundaries.
- [ ] Complete native app signing, permissions, accessibility, physical-device testing, and App Store/Play Store release process.
- [ ] Research on-device iPhone inference against device memory, thermal, latency, and model licensing constraints; do not assume desktop Ollama runs in Safari.
- [ ] Add push notifications only with explicit opt-in and secure device registration.
- [ ] Improve offline access for cached conversations and queued drafts, with clear sync status.
- [ ] Run a real iPhone 16 test matrix: Safari/PWA install, microphone, HTTPS trust, uploads, streaming, interruption, background/resume, offline, and sync.

### Acceptance criteria
- Public deployment has a documented threat model, HTTPS, monitored backups, restore evidence, and tested rollback.
- Cross-device sync is account-scoped and conflict-safe.
- iPhone 16 results include OS/browser versions and reproducible test cases.
- Offline mode clearly distinguishes cached data from unsent or unsynced data.

## 4. Admin and community

### Current baseline
Admin dataset tools and basic consent/review workflows exist. They are not a complete multi-role community contribution platform, model-training dashboard, or comprehensive audit/backup system.

### Staged work
- [ ] Add contributor and native-speaker reviewer roles with least-privilege permissions.
- [ ] Add contribution submission, review, rejection, correction, and appeal workflows.
- [ ] Add explicit consent records, withdrawal, and downstream-use tracking.
- [ ] Add immutable dataset release manifests with versions, source/license provenance, hashes, and changelogs.
- [ ] Add automated validation for duplicates, script consistency, malformed records, alignment, and license policy.
- [ ] Add dataset quality and evaluation reports, including train/validation/test separation and leakage checks.
- [ ] Add model training/evaluation job tracking with reproducible configs, metrics, artifacts, and approvals.
- [ ] Add audit logging for authentication, role changes, imports, edits, exports, consent changes, and administrative actions.
- [ ] Add scheduled encrypted database backups, retention policy, and alerting.
- [ ] Add an admin restore workflow with confirmation, integrity checks, and pre-restore snapshot.

### Acceptance criteria
- Contributor and reviewer access is role-scoped and audited.
- Consent withdrawal blocks future use and triggers documented handling of derived datasets/models.
- Dataset releases are reproducible and traceable to source records.
- Restore is tested in a non-production environment before being relied on.

## 5. Optional future capabilities

- [ ] Improve image understanding with explicit vision-model selection and upload safeguards.
- [ ] Add video understanding through bounded frame sampling and audio extraction, with clear processing limits.
- [ ] Add audio-file transcription, diarization where supported, and timestamped summaries.
- [ ] Add website/browser assistance with safe URL handling, user confirmation for consequential actions, and prompt-injection defenses.
- [ ] Add email integration with explicit account connection, scoped permissions, and confirmation before sending.
- [ ] Add calendar integration (shared with productivity scope; avoid duplicate implementations).
- [ ] Add a third-party integration framework with OAuth, permission review, revocation, and audit trails.
- [ ] Add a versioned developer API with authentication, scopes, quotas, and usage reporting.
- [ ] Add team workspaces with tenant isolation, role management, and shared-resource permissions.
- [ ] Consider optional subscriptions/donations only after cost accounting, privacy disclosures, payment security, and legal review.

## Delivery order

1. Reliability and security prerequisites (including passing the account-authentication rate-limit regression test; limits remain per-process until a shared gateway/Redis limiter is deployed).
2. Productivity foundations: document extraction, account-scoped library, cited retrieval, export.
3. Voice foundations: VAD, cancellable streaming sessions, voice controls, then Meitei data and evaluation.
4. Cloud staging, secure sync, backups, and physical iPhone 16 testing.
5. Community roles, consent lifecycle, dataset releases, audit and restore.
6. Optional integrations and monetization only after the foundations are stable.

## Project status rules

- `Planned`: documented only.
- `In progress`: code exists but acceptance criteria are not all met.
- `Implemented`: code and automated tests are merged.
- `Validated`: acceptance criteria including required real-device, native-speaker, or deployment tests have evidence.

Do not mark a feature validated solely because a pull request merged or CI passed.