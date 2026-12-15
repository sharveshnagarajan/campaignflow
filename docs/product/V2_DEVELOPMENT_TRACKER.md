# CampaignFlow v2 development tracker

> Historical checkpoints. For the current local decision, item scores and outstanding checks, see the [release audit](LOCAL_RELEASE.md).

Base v1.0.0 at 968b3595ff43433e08008b7a3072e15b008acfa4. Tag, default release/v1-local, public repository and successful Actions runs 49280263408, 49280263232 and 49280263303 verified. Original dirty files and stash a8275795 preserved. Demo on 8001 excluded. Use development/v2.0.0 and disposable databases only. No deployment or paid resources.

| Phase | Acceptance gate | State |
|---|---|---|
| 1 Security | Shared atomic limits, consent, independent moderation, isolation and scans | Started |
| 2 Automation | Durable scheduling, retention, notifications and local delivery | Pending |
| 3 Assistance | Optional local model, bounded validated review, mock and separate real evidence | Pending |
| 4 Operations | HTTPS, monitoring, recovery and measured workloads | Pending |
| 5 Workspace | Responsive design, accessible controls, charts and Chrome captures | Pending |
| 6 EDS | Export, local decorators and author guidance | Pending |
| 7 Tests | Regression, clean install, upgrade and CI | Pending |
| 8 Documentation | Guides, evidence and fictional demo | Pending |
| 9 Release | Candidate branch, report, preservation and exact CI | Pending |

Original score 11.5/13. V2 uses nine equally weighted phase gates with 1 for completed, 0.5 for implemented and verified in part, 0 otherwise. No credit for planning. Current next action is to verify cross-process quotas and privacy controls.

### Phase 1 checkpoint

Migration 0010 adds bounded database quotas, cascading consent receipts, reports and moderator decisions. PostgreSQL uses a transaction advisory lock and SQLite uses an immediate transaction. This avoids a mandatory Valkey service at local scale. Operator-provided verified moderator IDs cannot review their own organizations. Owner-assisted withdrawal and erasure require external requester identity checks. SQLite upgrade and downgrade passed. Three Python processes accepted seven and rejected eleven attempts. 62 backend executions passed. Lightweight secret patterns passed. pip-audit found no known pinned Python issues. npm reported six moderate development findings in the ESLint chain. Real model inventory empty. Next verify CI and implement durable jobs and notification delivery.

Phase 1 commit 467093e passed runs 49344034812, 49344034700 and 49344034796.

### Phase 2 checkpoint

Migration 0011 adds transactional schedules, runs, inbox and preferences. One worker command polls every five seconds. Calendar and retention APIs enforce roles. Publication reuses lifecycle checks. Retention retries and SMTP delivery use bounded retries. Local TCP SMTP receiver verified one fictional message after correcting its handling of uppercase QUIT. All 66 executions passed. SQLite migration cycle and application races passed. Next verify remote checks and add optional assistance. UI work remains in phase 5.

Phase 2 commit 97850eb passed Build 49344830906, Compose 49344830867 and PostgreSQL job 151849701047. Clean browser job 151849700613 timed out awaiting Chrome DevTools startup before any UI assertions. Local Chrome passed. Added browser diagnostics and a 30-second startup deadline with unchanged assertions.

### Phase 3 checkpoint

Explicit writing requests for ten tasks operate on one user-selected block. Fixed loopback provider, disabled default, bounded response, plain text schema and unsaved review. API regression passed for roles, mock output, timeout, HTML rejection and disabled state. No installed model, no download or measured inference. Next recheck CI and build local operations.

Phase 3 commit 24a1c8c passed Build 49345307196, Local release 49345307208 and Compose 49345307361. The browser startup rerun passed.

### Phase 4 checkpoint

Two workers on port 18766 served 600 authenticated list requests over 200 campaigns and four tenants. Zero errors, 921 requests/s, median 4.28 ms, p95 5.77 ms, p99 7.01 ms, child CPU 2.80 s and native macOS peak RSS 162611200 bytes including setup. Short workload only. Added private metrics, request IDs, disposable certificate TLS, optional worker and mail profiles, encrypted Restic backup and CI restore drills. Docker and Restic absent locally. Next verify Actions and update the workspace.

Infrastructure commit 971acc2 passed Build 49346999909 and Chrome 151857501703. Job 151857501120 exposed a PostgreSQL client archive mismatch. Job 151857501826 exposed a TLS startup race. Matching container dump tooling and bounded certificate-verified readiness retries included with phase 5.

### Phase 5 checkpoint

Updated HTML, CSS, JavaScript, catalog API and browser tests with responsive dashboard, native dialogs, keyboard checks, search/filter/sort/paging, schedule controls, inbox, moderation, operator panel, privacy actions and real analytics. Chrome verified scheduling and cancellation, retention preview, inbox acknowledgement, search and inherited workflows. Four real captures under docs/portfolio/screenshots/v2-*. Lint and tracked-file pattern checks passed. Next verify infrastructure reruns and improve EDS.

Phase 5 commit 4853bd0 passed Build 49348776413 and Local release 49348775467. Compose 49348775799 completed TLS, secure login, worker presence and database checks. Encrypted PostgreSQL and SQLite restore assertions passed.

### Phase 6 checkpoint

Added authorized asset manifests with alt text, position and publication revision. Updated three decorators and authoring guidance. Chrome downloaded real exports and checked empty cells, repeat decoration, link filtering and manifest metadata. Five EDS test executions passed. No authorized Adobe content source or live preview. Next extend CI for upgrade, accessibility, and two-process tests.

Phase 6 commit e1e9485 passed Build 49350882229, Local release 49350881540 and Deployment validation 49350881850.

### Phase 7 checkpoint

71 successful backend executions across 44 distinct methods. Added migration fixture preserving v1 user and membership, chunked auth cap, permission checks and two-process integration. SQLite accepted 6/10 shared quota attempts and ran the due retention job once. Local axe-core 4.10.3 returned zero violations on four tested states. Bandit medium/high check passed. CI now runs axe, Gitleaks, pip-audit, npm audit and Bandit. Next check remote conclusions and prepare documentation, repeatable demo and RC.

Phase 7 commit 81f01b3 passed Build 49353124415, Local release 49353124498 and Compose 49353124423. Job 151879537712 verified both processes, Gitleaks, Python advisory scan, 71 executions and 0.757 s restore pipeline. No phase equates these checks with production assurance.

### Phase 8 checkpoint

Added fictional seed and demo, ER and service diagrams, security, privacy, moderation, API, user, recovery and operations guidance, release notes, walkthrough and transparent portfolio wording. Demo self-check exercised 19 requests for published pages and three enquiries. Next run CI and create release/v2.0.0-local with consistent candidate identifiers and the final evidence report.

Phase 8 commit 4170110 passed Build 49353966305, Local release 49353966207 and Deployment validation 49353966281.

### Candidate review

Revoked approval now invalidates queued bindings, including reapproval of the same revision. Added browser checks for explicit acceptance of a deterministic suggestion without saving. Timed four-client run with CF_BENCH_SECONDS=45 on loopback recorded 38,026 authenticated reads, zero errors, 844.9/s, 4.54/7.06/10.33 ms median/p95/p99, 53.47 child CPU seconds and 162906112 native peak bytes including setup. Measured 102 SQL statements for a 100-brand page including membership. Outer join cut that to two with the same SQLite fixture and 30 measured fresh-session calls after warmup. Handler median was 4.658 ms before and 0.208 ms after. Added an API query budget test. Next verify CI, branch the local candidate and record exact release evidence.

Development tip 58296a6 passed Build 49354603824, Local release 49354603832 and Compose 49354603958. 73 executions across 46 methods passed. Check the release branch for the separate candidate commit.

### Phase 9 candidate

The [final report](V2_FINAL_PROJECT_REPORT.md) records all nine gates. Phases 1, 2, 5, 6 and 8 met their local gates. Phases 3, 4, 7 and 9 are partial. Original roadmap 12/13 (92.3%), separate enhancements 7/9 (77.8%). The RC uses version 2.0.0-rc.1. Next confirm candidate checks by exact SHA using [Actions](https://github.com/sharveshnagarajan/campaignflow/actions?query=branch%3Arelease%2Fv2.0.0-local) before any further promotion. Real model and mixed-load validation remain open. Preserve the v1 default branch, demo worktree and stash. No stable release or deployment.
