# CampaignFlow V2 local release decision

**Ready for a maintainer-led demonstration with fictional data. Stable and public release remain on hold.** This review covers the local changes based on `d7e0319` on `development/local-ai-verification`. The existing v1.0.0 and v2.0.0-rc.1 references remain at `968b359` and `9e0c7f3`. The application still identifies itself as 2.0.0-rc.1. No stable version was assigned. No new runtime dependencies, schema revision, deployed service or additional expenditure (₹0).

[Installation](INSTALL_LOCAL.md) · [Operations](../../deploy/V2_OPERATIONS.md) · [Architecture](../architecture/V2.md) · [Workspace and API](V2_GUIDE.md) · [Portfolio demo](../portfolio/V2_DEMO.md) · [Editorial review](../EDITORIAL_REVIEW.md)

## Decision and scope

The hybrid assistant is frozen. Suggestions remain optional, and authors must check sources before replacing text. The release review found no blocker for isolated evaluation that required an application change. It added an offline recovery drill and updated documentation. The remaining limitations below block broader claims.

The [original backlog](ROADMAP.md) and the [V2 tracker](V2_DEVELOPMENT_TRACKER.md) use equally weighted items. Full credit earns 1, partial earns ½, and pending earns 0. The fractions are exact. Decimal percentages are rounded to two places. These are scope scores, not estimates of security, reliability or effort.

| Roadmap | Full | Partial | Pending | Exact credit | Completion |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 12 | 1 | 0 | 12½ / 13 = 25/26 | **96.15%** |
| Expanded V2 | 6 | 3 | 0 | 7½ / 9 = 5/6 | **83.33%** |

The previous [RC report](V2_FINAL_PROJECT_REPORT.md) scored 12/13 and 7/9. CF-13 and V2 phase 3 now meet their written local test criteria. Local notification delivery and the real model were tested separately. External mail and perfect AI accuracy are not required by those criteria. Hosted staging remains partial. CF-11 expressly permits a documented blocker. No credit was added for a plan, a pending remote run or an unapproved release.

## Original roadmap evidence

| ID | Credit | Acceptance evidence and boundary |
| --- | ---: | --- |
| CF-01 Runtime and CI | 100% | Clean offline dependency setup, lint and backend regression. [CI definition](../../.github/workflows/campaignflow-ci.yml) and historical build evidence below. |
| CF-02 Database | 100% | [Migration tests](../../backend/tests/test_db.py) check clean creation, tenant foreign keys, 0009 records through upgrade and rollback. [Release drill](../../tools/verify_release.py) also rebuilds from base. |
| CF-03 Authentication and organizations | 100% | [Identity](../../backend/tests/test_identity.py) and [auth](../../backend/tests/test_auth.py) cover activation, expiration, recovery, cookie origins, logout and tenant denial. |
| CF-04 Brands and campaigns | 100% | [Catalog tests](../../backend/tests/test_catalog.py) exercise roles, lifecycle, validation and the brand query budget. Chrome exercises creation and editing. |
| CF-05 Structured editor | 100% | [Revision tests](../../backend/tests/test_content.py) and [Chrome](../../backend/browser-tests/acceptance.mjs) exercise stale writes, literal HTML preview, save and reopen. |
| CF-06 Quality checks | 100% | [Quality cases](../../backend/tests/test_quality.py) and [publication tests](../../backend/tests/test_publication.py) exercise invalid copy, links and the review gate. |
| CF-07 Approval and publication | 100% | [Publication tests](../../backend/tests/test_publication.py) cover permission, snapshot and withdrawal. [Jobs](../../backend/tests/test_jobs.py) checks that reapproval cannot revive a revoked schedule. |
| CF-08 Enquiries | 100% | [Lead tests](../../backend/tests/test_leads.py) cover the public form and private lead workflow. [Governance](../../backend/tests/test_governance.py) covers consent, erasure and scope. |
| CF-09 Security and abuse | 100% | [Security](../../backend/tests/test_security.py), governance and [API bounds](../../backend/tests/test_api.py) cover unauthorized membership, throttling, role withdrawal, moderation and limits. This gate does not certify security. |
| CF-10 Staging and deployment | 50% | Local Chrome and recovery passed. Historical TLS, Compose and encrypted backup evidence below. No hosted HTTPS staging or live operational trial. |
| CF-11 Adobe integration | 100% | [EDS tests](../../backend/tests/test_eds.py) check published-only export, escaping and manifest authorization. Chrome ran four decorators. [Authoring guide](../architecture/eds.md) documents the missing authorized site and source. No hosted round trip claimed. |
| CF-12 Media and analytics | 100% | [Media lifecycle and quotas](../../backend/tests/test_media.py), [integration counts](../../backend/integration.py) and the demo verify private media, published requests and consented enquiries. |
| CF-13 Scheduling, notifications and AI | 100% | [Worker and SMTP tests](../../backend/tests/test_jobs.py), [assistance tests](../../backend/tests/test_assistance.py) and [Qwen measurements](../LOCAL_AI_VERIFICATION.md) exercise all three independently. Mail uses a local capture fixture. |

## Expanded V2 evidence

| Phase | Credit | Verified work and open conditions |
| --- | ---: | --- |
| 1 Security and privacy | 100% | CF-03, 08 and 09 plus [retention](../../backend/tests/test_retention.py), competing quota processes and local secret-pattern check. Earlier advisory and static scans are historical. |
| 2 Automation | 100% | CF-13 tests, restart and duplicate-worker cases, retention retries, inbox state and captured SMTP. One due job ran once across two processes. |
| 3 Assistance | 100% | The independent comparison and hybrid runs, failure cases, source labels, real Chrome review and [editorial audit](../EDITORIAL_REVIEW.md) cover the local gate. Model-only reliability remains limited. |
| 4 Operations | 50% | [Private monitoring](../../backend/tests/test_operations.py), recovery, a short concurrent mix and historical HTTPS passed. Sustained representative load, live alert delivery and operator response remain unverified. |
| 5 Workspace | 100% | [Chrome workflows](../../backend/browser-tests/acceptance.mjs) include keyboard, dialogs, analytics, sign-out and mobile overflow. [Four captures](../portfolio/V2_DEMO.md) and historical axe checks support the scoped gate. |
| 6 EDS | 100% | Local HTML, manifest, inert enquiry placeholder, repeated decoration, omitted cells and [author guidance](../architecture/eds.md). See CF-11 for the hosted boundary. |
| 7 Comprehensive tests | 50% | Regression, offline clean installation, upgrade, restore, AI and Chrome passed. Prior CI cannot establish this commit’s CI result. Additional browser engines, manual accessibility and independent assessment remain outstanding. |
| 8 Documentation | 100% | Linked install, architecture, security, user, recovery, editorial and portfolio guides. Fictional seed verified two organizations, four campaigns, 19 views and three enquiries. |
| 9 Release | 50% | The existing RC, [change history](../../CHANGELOG.md), preservation check and this local decision are available. The current branch lacks exact-commit remote CI, approval and stable promotion. |

## Verification ledger

**Current local application.** Reused the passing 92 backend executions, including 20 assistance tests and local SMTP capture. Real Chrome passed with the fixture and again with installed Qwen. The browser exercised accounts, edits, review, explicit unsaved replacement, recovery, tenant clearing, mobile overflow, EDS downloads and decorators. Application and browser sources were unchanged during release review. The tests count inherited executions. The browser review does not establish compatibility with every browser.

**Current local release checks.** Python 3.15.2, Node 26.13.1 and npm 11.20.0. A disposable source copy without the linked environments installed 29 pinned Python packages from locally cached wheels and 293 Node packages offline with lifecycle scripts disabled. Dependency consistency, the demo self-check, the release drill, JavaScript and CSS lint including dashboard styles passed. The scanner checks selected key patterns, not history. No dependency upgrades or registry queries were performed.

**Database and recovery.** The release drill ran the migrated SQLite integration suite, nine paired scenarios, six of ten allowed quota attempts, and one retention execution. It cycled back to base and head. A separate seeded database handled 50 draft writes, 50 draft reads, 50 EDS exports and 50 published requests across four in-process clients in 0.392 seconds on the clean copy. This is a smoke test. It is not a capacity or service-level claim. A snapshot and a second restore passed integrity, foreign-key and row comparisons on nine populated tables. The drill revoked restored sessions and identity tokens before reopening, denied the old token, checked draft revision 51, three leads, publication, HTML, manifest and four nonmember denials. This local SQLite drill did not test encryption or remote recovery.

**AI and editorial safety.** Original model-only 10/30, hybrid 29/30. Expanded model-only 73/180, hybrid 162/180. The hybrid totals include 25 and 132 rule outputs respectively. The editorial review rated 17/30 and 108/180 usable as drafts. Some wording can move a date from the visit to a walk or tour. Confirm those cases with the author. The two runs overlap. Neither benchmark grants publication approval.

**Historical evidence only.** The [RC report, sections 10–18](V2_FINAL_PROJECT_REPORT.md) and [phase log](V2_DEVELOPMENT_TRACKER.md) record prior CI at 58296a6 (Build 49354603824, Local release 49354603832, Compose 49354603958), PostgreSQL concurrency, disposable HTTPS and cookies, Restic restore, four axe states and earlier Gitleaks, Bandit, pip-audit and npm results. The earlier npm scan reported six moderate development findings. Docker, PostgreSQL tools and Restic were absent locally. No new remote checks were requested. No historical scan is a current advisory assessment.

## Promotion hold and handoff

1. The maintainer should approve the editorial limits, demo wording and acceptable use of fictional data. Keep workers and outbound mail stopped during restore. Reconcile prior erasures and operator permissions before reopening any persistent copy.
2. With separate authorization, run exact-commit CI, including PostgreSQL, TLS, encrypted restore, dependency and static checks. Verify the workflow branch filters first. Test more browser engines, assistive technology and representative sustained workloads with operator alerts.
3. Hosted staging requires an authorized host, domain, certificate lifecycle and recovery ownership. Adobe authoring needs an authorized site and content source. Real delivery needs an approved relay, sender controls and privacy procedures. Managed infrastructure or commercial delivery may incur costs. No purchase is assumed.
4. Obtain independent security, privacy and license assessment for real users or data. Resolve any findings before considering stable promotion. Keep the existing tags intact. Publishing, deployment and tagging require a separate explicit decision.

To abandon this candidate, stop the disposable demo and use the preserved RC in a separate workspace. No schema change was introduced after the RC. For a persistent database, verify an isolated restore before switching versions. Never downgrade a live database as a test.
