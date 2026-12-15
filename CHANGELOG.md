# Changelog

## Unreleased local verification

- Separated local editorial checks from Qwen copy generation. The API identifies the origin and use of each suggestion. The workspace requires manual replacement and separate saving.
- Added independent benchmark totals, an [editorial review](docs/EDITORIAL_REVIEW.md) and a disposable mixed workload and recovery drill.
- Retained database head 0011 and existing dependencies. See the [release decision](docs/product/LOCAL_RELEASE.md) for evidence and holds.

## 2.0.0-rc.1 — local evaluation

- Added shared database quotas and independent moderation, consent receipts, owner-assisted privacy workflows and bounded authentication input.
- Added a polling worker for approved campaign changes, retention, persistent activity and optional test mail.
- Added an opt-in loopback writing provider and review UI. Real inference remains unverified.
- Added local TLS, a private metrics view, Restic recovery drills, a multi-worker benchmark and disposable demo.
- Updated the workspace, native dialogs, campaign filters, responsive summaries and EDS asset handoff. Added Chrome and axe checks.
- Upgrade requires Alembic 0011. Downgrade removes v2-only data. Read the recovery guide first.

No public deployment, official stable v2 release or live Adobe integration.

## 1.0.0

Original local evaluation release at 968b359. See the preserved [v1 project report](docs/product/FINAL_PROJECT_REPORT.md).
