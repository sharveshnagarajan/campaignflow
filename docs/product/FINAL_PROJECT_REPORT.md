# CampaignFlow v1.0.0 local release report

**14 December 2026 · Verified application commit [90595c5](https://github.com/sharveshnagarajan/campaignflow/commit/90595c50ead9aee857ed18d2c15503535e60ca06) · ₹0 additional expenditure**

CampaignFlow is ready for local evaluation with fictional data. The verified workflow covers registration through campaign publication, enquiry handling and withdrawal. The application remains restricted to local use. No public deployment, production mail delivery, hosted staging or live Adobe authoring occurred.

**Overall roadmap completion is 88.5%.** The [roadmap](ROADMAP.md) has 13 items. This assessment weights them equally, with one point for complete, half for partial, and zero for pending or unstarted. Ten complete and three partial items yield 11.5 / 13. This is a scope estimate. It measures neither engineering effort nor production readiness. The local release excludes hosted services. The broader roadmap still includes those items.

## Completed work

| ID | Verified result |
|---|---|
| CF-01 | Clean Node 24 and Python 3.13 installation, dependency consistency, lint, Chrome and automated API checks on GitHub Actions. |
| CF-02 | Alembic through 0009, rollback and reapplication. SQLite backup integrity and membership recovery. PostgreSQL dump and restore into a second database with 56 revisions. |
| CF-03 | Argon2 password hashing, expiring hashed sessions, tenant checks, membership roles and revocation. Single-use verification and recovery tested through Chrome with isolated test mail. HTTPS cookie flags, origin and CSRF checks tested through the API client. |
| CF-04 | Authorized brand and campaign creation, editing, transitions and deletion. Cross-tenant denials and state checks covered. |
| CF-05 | Structured page editor, safe preview, saved revision history, restoration and stale-write conflict handling. |
| CF-06 | Quality checks for saved content and blocking findings before review and publication. |
| CF-07 | Approval snapshots, publishing, withdrawal, draft isolation and competing lifecycle requests. |
| CF-08 | Validated opt-in enquiries, honeypot, rate limits, private leads, status updates, CSV escaping, deletion and retention. |
| CF-11 | Local EDS acceptance and documented hosted limitation. Chrome downloaded the published campaign HTML and ran banner, action, image and enquiry decorators. The fixture also checked lazy image loading. [Authoring mapping](../architecture/eds.md) documents the remaining external dependency. |
| CF-12 | Image resizing and re-encoding, scoped reads, reference checks, count and byte quotas, paired uploads, logos and aggregate view and enquiry counters. |

The workspace includes a skip link, visible focus styles, labeled controls, status announcements, focus after sign-out, a narrow-screen check and keyboard-accessible recovery forms. Sign-out and organization changes clear private fields and editor remnants. Authentication validation errors omit submitted secrets. The test browser receives codes through a parent-process pipe with no HTTP outbox endpoint.

## Partially completed work

| ID | Delivered | Remaining |
|---|---|---|
| CF-09 | Role checks, negative tests, security headers, no-store responses, throttling, owner-visible campaign flags, quotas, retention preview and audit events. | Throttling is process-local. Reports are deduplicated for 24 hours and visible to owners only. Independent moderation, distributed controls, consent history and a full privacy review remain open. |
| CF-10 | Loopback Compose, PostgreSQL migration and recovery, clean-install browser tests and HTTPS cookie simulation. | No hosted staging, managed TLS, encrypted operational backups, alerting or production recovery drills. |
| CF-13 | Per-organization retention command, dry run, scheduler example, test mail and audit events. | No active deletion schedule. Campaign scheduling, outbound notifications and AI enhancements remain outside this local version. |

## Pending verification and known constraints

- **Security and operations.** Use fictional data only. Verification and recovery require test mail configured in an isolated process. Default local sessions use bearer tokens in memory. Cookie mode needs HTTPS and a configured origin. A real email provider, production session infrastructure and independent security assessment are pending. Earlier tracking recorded six moderate npm development-tool findings. This release did not establish a new vulnerability count.
- **Accessibility and usability.** Chrome automation covers control labeling, focus, tenant changes, literal HTML rendering and 390 px horizontal overflow. Screen-reader review, full keyboard traversal, contrast auditing, additional browser engines and user studies remain pending. Some edits use native prompts and workspace lists expose the first 100 records.
- **Performance.** Concurrent pairs and short benchmarks cover correctness and a baseline. Multi-worker soak testing, large datasets, network latency and production capacity measurements remain pending.
- **EDS.** Exports include image authoring placeholders and a non-submitting enquiry placeholder. A configured Adobe content source and hosted authoring round trip are outside scope.
- **Unstarted enhancements.** Campaign publication scheduling, general outbound notification delivery, AI assistance and independent moderation tooling have no implementation in this release. No external resources were purchased.

## Test evidence

The following runs tested the application commit linked above.

| Check | Result |
|---|---|
| [Build](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49279923700) | Passed clean npm installation and project lint. |
| [Local release](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49279923504) | Passed fresh Python installation, dependency checks, additional stylesheet lint, Chrome and PostgreSQL 16 integration. |
| [Compose validation](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49279923507) | Passed container build, PostgreSQL 17 startup, revision 0009, health, workspace and regression checks. The Compose regression suite uses SQLite fixtures. |
| Local backend | 58 successful unittest executions across 31 distinct test methods. Shared base tests run in multiple classes. |
| Local Chrome | Passed registration, code resend and confirmation, password recovery and subsequent login, organization and campaign flows, safe preview, publication, leads, analytics, membership, logout, privacy checks and EDS export. |
| Concurrency | Nine paired scenarios. Verification and reset each accepted one token use and rejected replay. Concurrent saves, review, approval and publication each returned one 200 and one 409. Paired views and enquiries returned two 200 responses each with correct counters. Both uploads returned 201. |
| Recovery | PostgreSQL dump restored 56 revisions into cf_restore before rollback and re-upgrade. SQLite backup tests verified integrity, foreign keys and restored application records. |

## Benchmark results

Milliseconds per operation, measured with five warmups followed by 50 sequential samples per workload. Values show median and nearest-rank p95. API measurements use an authenticated FastAPI TestClient against a migrated disposable database. The SQL measurement reuses a connection. Hardware and environments differ, so these are separate baselines.

| Workload | Local SQLite median | SQLite p95 | CI PostgreSQL median | PostgreSQL p95 |
|---|---:|---:|---:|---:|
| List organizations | 1.154 | 1.363 | 4.271 | 4.608 |
| Save revision | 2.081 | 2.389 | 8.100 | 9.360 |
| Read campaign content | 1.314 | 1.437 | 5.185 | 5.597 |
| Latest revision SQL | 0.013 | 0.014 | 0.170 | 0.234 |

See the [PostgreSQL job](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49279923504/job/151619774510) and [local reproduction steps](../../deploy/README.md).

## Release and preservation

The release branch `release/v1-local` descends from identity and retention commit `16b7cd6` and merges the validation branch through `c19d41d`. It also includes the existing develop history. The original checkout, six uncommitted identity files and stash `a8275795` were preserved. Existing branches remain available. No merge to main, public release, tag or live deployment was performed.

Use the [installation guide](../../README.md) in a separate checkout of the release branch. The version is 1.0.0 in the API, npm package and lockfile. [Local operational notes](../../deploy/README.md) cover mail, cookie sessions, retention and Compose. The historical tracker records earlier milestones and may describe limitations resolved since those entries.
