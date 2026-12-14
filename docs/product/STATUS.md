# Project tracker
2026-12-14: repository audit verified develop 8bce86d, main c2430d2, npm lint and demo CSS lint passed. Desktop rendering previously observed. Browser interaction tests pending.
Product requirements, architecture proposal, threat model and prioritized backlog drafted.
No backend, production authentication, tenant isolation or public deployment implemented yet.
Docker and uv not detected on PATH; Python 3.15 compatibility requires verification.
Next: runtime selection, CI and database foundation. No paid resources authorized.
2026-12-14: initial pure Python quality rules and four passing unit tests; frontend lint and demo CSS lint passed. Added CI workflow (remote execution pending) and backend delivery exclusions. HTTPS URL validation is syntactic only, not a phishing or destination safety guarantee. No HTTP API or authentication yet.

2026-12-14: FastAPI health and quality endpoints, pinned dependencies, SQLAlchemy organization/brand/campaign models, Alembic initial migration and rollback tested on SQLite. Eight local tests passed. CI remote run not verified. Auth, CRUD and PostgreSQL testing pending.

2026-12-14: previous CI and Adobe Build passed. Added development registration/login/logout, hashed expiring sessions, owner membership and protected organization reads. Eleven tests passed, including cross-tenant denial and expiry. Dependency warnings resolved locally. Public authentication remains blocked pending abuse controls, verification and recovery.

2026-12-14: prior CI passed. Added tenant-scoped brand/campaign CRUD and restricted draft/review/archive transitions. Dashboard integration pending; publishing disabled.

2026-12-14: dashboard implemented, organization list API added, JS/CSS lint and 15 test executions passed; Chrome headless initial rendering and assets verified. Interactive browser flows, edit forms and production session security pending.

2026-12-14: prior CI passed. Chrome DevTools acceptance script passed real registration/login, organization and catalog creation, edits, review transitions, logout, tenant UI isolation and 390px overflow check. Native prompt editing added.

2026-12-14: prior CI passed. Structured page builder, content revision migration and tenant-scoped read/write endpoints added. Chrome acceptance includes save/reopen and literal HTML preview check.

2026-12-14: previous CI passed; saved revision quality report, review gate, history and restore endpoints, dashboard controls and unsaved-change guards added. Backend 19 executions and Chrome acceptance passed.

2026-12-14: previous CI passed; approval snapshot migration, reviewer authorization, locked campaign mutations, local public renderer and dashboard publish/unpublish controls implemented. 23 backend executions and Chrome acceptance passed. Production concurrency and membership provisioning pending.

2026-12-14: previous CI passed; enquiry blocks, lead persistence, owner/admin dashboard, status/delete/export, basic rate limit and honeypot, styled public pages implemented. 27 backend executions and Chrome acceptance passed (browser fetch submission and dashboard status update).

2026-12-14: Pillow installed; media uploads, optimized database storage, tenant access, image blocks, alt text, quota and reference guards added. 31 backend executions and extended Chrome acceptance passed. Brand logos and thumbnails pending.

2026-12-14: previous CI passed; brand logo assignment, authenticated thumbnails and editor images, aggregate views/enquiries, filtered analytics, migration 0007. 32 backend executions and extended Chrome acceptance passed. Production load tests and byte quota test pending.

2026-12-14: previous CI passed; EDS-style published snapshot export, three custom blocks, local fixture and document-authoring mapping added. Hosted Adobe preview and actual authoring round trip pending.

2026-12-14: authentication throttling, session revocation, owner membership API, audit migration 0008 and security headers implemented. 41 backend executions and Chrome regression passed.

2026-12-14: security dashboard, manual lead retention, lead audit events, SQLite recovery and concurrent throttle tests; 44 backend executions and extended Chrome passed. Six moderate npm development findings remain.

2026-12-14: deployment Dockerfile draft and retention authorization/boundary tests added. Identity, cookie/CSRF, scheduled retention and PostgreSQL runtime validation pending.

2026-12-14: Identity migration 0009, test outbox, verification, recovery, optional HTTPS cookies and CSRF checks, and per-organization retention command implemented. Local checks passed including 56 backend executions, SQLite migration round trip, lint and Chrome acceptance. No scheduler installed. External delivery, PostgreSQL runtime, hosted staging, monitoring, abuse reporting, Adobe authoring and later enhancements remain unverified or outstanding.
## Deployment validation
GitHub Actions run 49258535335 passed Compose build, PostgreSQL startup, migration revision 0008, health and workspace checks, container regression tests and cleanup. Dedicated PostgreSQL application tests and identity verification remain release blockers. No public deployment.

## 2026-12-14 local v1.0.0 candidate

Application commit 90595c5 passed all three GitHub workflows, including PostgreSQL application races, recovery, clean-install Chrome and Compose. The [final project report](FINAL_PROJECT_REPORT.md) supersedes earlier pending-work notes for this release.

## Isolated v1 follow-up · identity

Based on the existing v1.0.0 tag. All six Mac ZIP entries matched the original checkout. The release already included the sentinel correction and secure session checks. Added transactional signup and verification issuance, throttled confirmations, explicit handling of disabled verification transport, independent recovery and verification lifetimes, and a controlled login/reset race test. Passed 13 identity executions, 63 total SQLite suite executions, Chrome, lint and a migrated PostgreSQL 17.12 integration run. The broader backlog remains 88.5% under the 13-item scoring method. No hosted capabilities were added. Additional cost ₹0.

## PostgreSQL follow-up

PostgreSQL 17.12 ran on a private Unix socket without TCP. The new runner creates and migrates a database per direct API case, checks the actual connection and revision, and exercises rollback. One SQLite-only quota fixture failed initially. After binding binary data, all 25 PostgreSQL checks and all six SQLite media executions passed. A database-template copy restored 56 revisions, two assets, two leads and one membership. Portable dump validation remains in CI. No added expense. Broader scope remains 88.5% because these checks strengthen existing items.

## Publication and privacy follow-up

All 63 SQLite and 25 PostgreSQL executions passed after locking publication reads, moving enquiry database operations off the event loop, selecting only media metadata for lists, recording transition actors, and adding optional slug matching for retention. No automatic purge enabled on a real database. Scope 88.5%, ₹0.

## Dashboard, EDS and measurement follow-up

Real Chrome exercised 390, 768 and 1440 px layouts, navigation visibility, editor focus entry and return, revocation through another session, and all five local EDS decorators. API workloads now include campaigns, asset metadata and analytics. The SQLite suite recorded 81% statement coverage across the selected backend files. Scope remains 88.5%. Additional cost ₹0.
