# Mira AI product, security and funding roadmap

This roadmap separates features that can be safely built into the local-first app from features that require a hosted service, legal review or a payment provider. The roadmap is a plan, not a claim that these features are already implemented.

## Product principles

1. Local inference remains the default. A user's local model must not require a paid subscription.
2. Private chats, prompts, uploaded files and voice recordings are never advertising inventory.
3. Never sell personal data or use contributed speech for training without explicit, informed consent.
4. Clearly label sponsored content and keep it outside the private chat transcript.
5. Keep a useful free tier and make paid plans pay for optional convenience, hosted capacity and development.

## Security and reliability

### Added in this branch
- Per-IP, per-endpoint in-memory rate limits:
  - Chat: 10 requests per minute.
  - Speech transcription: 5 requests per minute.
  - Speech generation: 20 requests per minute.
  - Registration: 5 requests per minute; login: 5 per minute; password recovery: 3 per minute.
  - Admin API: 60 requests per minute; admin sign-in: 5 requests per minute.
- HTTP security headers: content-type sniffing protection, frame denial, referrer policy, camera/microphone permission policy and same-origin resource policy.
- Rate limits can be adjusted with `MIRA_CHAT_LIMIT`, `MIRA_TRANSCRIBE_LIMIT`, `MIRA_SPEAK_LIMIT`, `MIRA_ADMIN_API_LIMIT`, `MIRA_AUTH_REGISTER_LIMIT`, `MIRA_AUTH_LOGIN_LIMIT` and `MIRA_AUTH_RECOVERY_LIMIT`, `MIRA_ADMIN_LOGIN_LIMIT`, `MIRA_ADMIN_SESSION_HOURS` and `MIRA_COOKIE_SECURE`.

### Implemented in the admin security milestone
- Replaced HTTP Basic admin access with opaque, expiring cookie sessions; only SHA-256 token hashes are stored in SQLite.
- Added a separate readable CSRF cookie and matching request-header validation for all state-changing admin endpoints.
- Added admin sign-in, sign-out and current-session endpoints, secure-cookie configuration for HTTPS, and a dedicated sign-in rate limit.
- Admin credentials are read from environment secrets and compared in constant time; passwords are not stored in the application database.

### Next security work
- Add optional passkeys/2FA and account lockout/backoff.
- Add persistent audit events for admin sign-ins, dictionary edits, corpus approvals/exports and settings changes. Never log passwords, raw prompts or private audio.
- Add account lockout/backoff, admin allow-list options and safer recovery.
- Add malware scanning and strict content validation for uploads; retain the current file-size limits.
- Add encrypted, tested backups and a documented restore process.
- Add dependency scanning, secret scanning, container image pinning, SBOM generation and security CI.
- For public or multi-worker hosting, use a shared Redis-backed rate limiter and trusted-proxy configuration. The current limiter is in-memory, per process, and can be bypassed by restarting or scaling workers.
- Add monitoring for service health, resource exhaustion and suspicious activity without collecting chat content.

## Suggested plans

These are product ideas, not active billing entitlements or fixed prices.

| Plan | Suggested value |
| --- | --- |
| Community / Free | Local chat, basic local voice, local history, Manipuri dictionary and community language tools |
| Plus | Optional hosted access, higher hosted usage, cloud sync, extra model choices and longer document workflows |
| Pro | Team/workspace features, advanced model routing, developer API, integrations and admin controls |
| Community Partner | Sponsored access for schools, libraries, language groups and research projects |

Keep local Ollama usage available without a subscription. Hosted inference, hosted storage and managed services have real operating costs and can be metered separately.

## Funding options

1. Voluntary one-time donations.
2. Monthly supporters with public funding transparency.
3. Optional subscriptions for hosted convenience and premium workflows.
4. Grants for language preservation, accessibility and open-source research.
5. University, school, library and cultural-organisation partnerships.
6. Clearly labelled sponsorships on a public community page, documentation or events.

Avoid ad networks inside private chat. If sponsorships are ever shown, do not target them using chat history, voice, uploaded documents or inferred sensitive traits. Offer an ad-free supporter option.

## Billing architecture (future)

Do not implement real payments until the product has secure accounts and a published privacy/refund policy.

- Use a reputable payment provider; never store card numbers or CVVs in Mira.
- Verify webhook signatures and make webhook handling idempotent.
- Keep subscription state server-side and reconcile it with provider events.
- Define cancellation, refunds, failed-payment grace periods and tax handling.
- Separate billing identity from local chat data wherever practical.
- Make it clear that subscriptions do not unlock or control a user's local model.

## Language and community roadmap

- Native-speaker review workflow for Meitei/Manipuri dictionary and speech data.
- Explicit consent records, contributor withdrawal process and dataset provenance.
- Dataset versioning, quality checks, train/validation/test separation and benchmark reports.
- Evaluate STT and TTS with native speakers before claiming language support.
- Build a community contribution portal with moderation and anti-spam controls.

## Mobile and platform roadmap

- **Implemented starter clients:** web/PWA, native iOS SwiftUI under `ios/MiraAI/`, and native Android Kotlin/Jetpack Compose under `android/`.
- **Not yet validated:** physical iPhone/Android device testing, App Store/Play Store packaging, and on-device inference.
- Add voice, account authentication, optional encrypted sync, and push notifications only after the relevant security and privacy work is complete.
- Keep a local-only mode that works without an account or subscription.

## Release stages

- **Stage 1 — Local safety:** rate limits, security headers, secrets hygiene, backups and iPhone LAN testing.
- **Stage 2 — Admin hardening:** secure sessions, CSRF, audit trail and recovery.
- **Stage 3 — Community launch:** Manipuri language review, consent workflow, documentation and feedback.
- **Stage 4 — Optional hosted service:** accounts, quotas, monitoring and cost controls.
- **Stage 5 — Funding:** donations/sponsorships first; subscriptions only after billing and compliance review.
- **Stage 6 — Native iOS:** on-device model evaluation and app-store readiness.

## Launch checklist

- [ ] Run Docker end-to-end tests and test PWA microphone access on iPhone.
- [ ] Verify admin authentication and rate-limit behaviour.
- [ ] Review all exposed ports and TLS configuration.
- [ ] Test backup restoration.
- [ ] Publish privacy, terms, community-data consent and deletion policies.
- [ ] Complete security review before public internet exposure.
- [ ] Complete payment-provider, tax and consumer-protection review before taking payments.
