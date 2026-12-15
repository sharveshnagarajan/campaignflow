# CampaignFlow 2.0.0-rc.1 · Local evaluation report

> Historical checkpoints. For the current local decision, item scores and outstanding checks, see the [release audit](LOCAL_RELEASE.md).

## 1. Executive summary

The release candidate adds shared quotas, independent moderation, privacy actions, durable automation, an optional writing assistant, encrypted recovery drills, local HTTPS and a redesigned workspace. It is suitable for evaluation on fictional data. The stable v2 release is withheld. The strongest demonstrated results are **92.3% of the original roadmap** and **77.8% of the separate v2 gates** under the scoring rules below. These are scope assessments. They do not measure engineering effort, risk or commercial readiness.

## 2. Baseline

The immutable v1.0.0 tag resolves to 968b3595ff43433e08008b7a3072e15b008acfa4 on release/v1-local. The [baseline](FINAL_PROJECT_REPORT.md) recorded 58 backend executions from 31 test methods and nine paired application races. The original dirty checkout, stash a82757951271782044ecc72717d5d4bfaf3de91c, six file hashes, detached demo checkout and loopback server on 8001 were preserved. The isolated v2 branch inherited the original project history and Apache 2.0 attribution.

## 3. Completed functionality

- Shared, bounded database quotas with three-process SQLite and two-process PostgreSQL checks. Fixed request windows remain independent of failed sign-ins.
- Explicit enquiry consent receipts, individual owner exports, withdrawal and erasure, role-scoped audit events, verified independent moderation, suspension and restoration.
- Organization-specific daily retention, preview, cancellation, retries and execution history. Scheduled approval-bound publication and withdrawal with revalidation. Revocation invalidates an old schedule even if identical content is approved later.
- Account inbox, read state, preferences, event notifications and a test SMTP transport. Form controls, actual campaign metrics, calendar, filters and operational views are available in the workspace.
- EDS asset manifest, authoring placeholders, reusable decorators, deterministic AI-provider contract tests, local TLS, restore drills, a private monitoring panel, reproducible demo and automated browser checks.

## 4. Partially completed functionality

Model support has an implemented loopback adapter and mock tests but no verified installed weights. Workload evidence covers timed concurrent reads, paired mutations and small database fixtures. Backup scheduling uses an operator-installed schedule. There is no service-level availability claim. Desktop and mobile Chrome testing cannot establish coverage on every device.

## 5. Pending functionality

Manual assistive-technology assessment, additional browser engines, high-volume mixed write workloads, production privacy review, independent security testing, model quality and memory measurements, and a full license and deployment review remain pending. Some selectors and summaries are limited to 100 records. The schedule list shows up to 100 rows and the most recent ten attempts per job.

## 6. Unstarted functionality

No public deployment, customer email relay, managed monitoring fleet, external appeal service, immutable audit storage, automated post-restore erasure replay or hosted Adobe publishing was built. No traditional Java, Sling or OSGi implementation is claimed.

## 7. External blockers

The Ollama service was reachable on loopback with an empty inventory. No model download was authorized. No Adobe site or content source, production email provider, hosted staging environment or trusted public domain was supplied. Local Docker and Restic executables were absent. Container, proxy and encrypted restore evidence comes from standard public-repository CI. No trust store was modified.

## 8. Architecture

A modular FastAPI application serves a same-origin HTML, CSS and JavaScript workspace. SQLAlchemy transactions coordinate PostgreSQL or SQLite, and a polling worker handles due actions and local mail. The [architecture and entity diagrams](../architecture/V2.md) describe trust boundaries. Reusing the database avoids a required Valkey service. The small local environment uses an operator-only dashboard in place of an additional metrics stack.

## 9. Database changes

Revision 0010 adds quotas, consents, reports and decisions. Revision 0011 adds jobs, job runs, preferences and notices. Upgrade tests start at v1 revision 0009 and include existing SQLite user and membership data. PostgreSQL CI applies both revisions, exercises the application, restores data to a new database, rolls back and migrates again. A downgrade discards v2 records. Preserve a verified snapshot before migration and follow the [recovery procedure](../../deploy/V2_OPERATIONS.md).

## 10. Security assessment

The quota path uses serialized database operations, expiration and a 10,000-key ceiling. Database failure returns a service error. The local memory option remains per process. Server commands ignore untrusted forwarding headers, which can aggregate peer traffic behind a proxy. Other controls include hashed expiring single-use tokens, origin and cookie checks, bounded authentication input, file validation and access checks on moderation, operator, privacy and schedule endpoints.

Gitleaks checked the current tree in CI. Bandit found no medium or high issues in the scanned backend scope. pip-audit reported no known vulnerabilities in the tested requirements. npm reported six moderate development findings in the glob, rimraf, flat-cache, file-entry-cache, eslint and eslint-config-airbnb-base chain. Runtime code does not serve those dependencies. Keep tooling isolated and migrate the lint configuration with a separate compatibility test. No forced major upgrade was applied. These point-in-time checks do not establish independent assurance or a complete historical secret audit.

Lockfile and installed metadata were inspected, including the 79 npm entries without lockfile license fields. Python metadata includes MIT, BSD, Apache, PSF, MPL and Pillow-related licenses. Node tooling includes MIT, ISC, BSD and other permissive or attribution licenses. The original license, upstream credit and scripts/aem.js remain unchanged. No model weights are redistributed. This is an inventory check, not a legal opinion.

## 11. Privacy controls

Only newly submitted consented enquiries receive a policy, timestamp and collection purpose. Legacy receipts remain unknown. The tenant owner verifies the requester outside the application. Withdrawal or deletion removes the enquiry and its receipt. Analytics totals remain aggregated. Backups may retain earlier copies until expiry. Operators must reconcile erasures before bringing restored data into service. Do not put personal details into moderator notes. These controls do not certify privacy-law compliance.

## 12. Automation

A conditional claim prevents two workers executing the same due job. Authorization and lifecycle checks run again before effects are committed. Failed transient work retries within a bounded policy. Once a notification is accepted by SMTP, a crash before commit could cause redelivery. The test delivery uses fictional .test accounts and a local receiver. The optional Mailpit profile has no verified external relay. No scheduler was activated on an existing user database.

## 13. AI capabilities

The interface supports headline, description, CTA, rewriting, tone, summary, SEO title, SEO description, quality and improvement tasks. Only explicitly selected text goes to the fixed local endpoint. Output is validated, shown as text and applied to an unsaved draft only after confirmation. No provider tool access or automatic publishing exists. API tests simulate timeouts, malformed results, unavailability and authorization. Chrome checks the review and acceptance path using a deterministic fixture. **Real inference was not executed.**

## 14. Frontend improvements

The dashboard includes organization navigation, metric cards, status bars, performance tables, upcoming jobs, native dialogs, notifications, privacy actions and filtered campaign pagination. The Chrome suite checks skip-link focus, labels, dialog actions, text escaping, cross-tenant clearing and 390 px layout. axe-core 4.10.3 reported zero violations in the tested login, editor, overview and mobile states. Manual screen-reader testing and formal WCAG conformance remain open. [Screenshots and narrated demonstration](../portfolio/V2_DEMO.md) use fictional data.

## 15. Infrastructure

The Compose environment includes PostgreSQL 17, two API workers and optional worker, SMTP and unprivileged HTTPS proxy profiles. PostgreSQL 16 CI exercises application concurrency separately. A disposable certificate verifies local HTTPS and secure cookie login. Process duration, error and rate-limit counters, memory, CPU, uptime, queue status and database readiness are available to verified operators. Logs omit request payloads. Backups are encrypted with Restic, checked and restored. Job [151879537712](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49353124498/job/151879537712) measured 0.757 seconds for the small PostgreSQL archive restore pipeline. The last successful snapshot defines the recovery point. Neither a recovery time nor a recovery point is guaranteed.

## 16. Performance benchmarks

Four fictional tenants, four clients, two Uvicorn workers and 200 SQLite campaigns ran for 45 seconds on loopback. The timed mix was brand and campaign list reads. Across 38,026 responses there were zero HTTP errors, 844.9 requests per second, 4.54 ms median, 7.06 ms p95 and 10.33 ms p99. Child processes used 53.47 CPU seconds including setup, equivalent to approximately 1.19 CPU cores over the timed interval with setup included in the numerator. Peak child RSS was 162,906,112 bytes on macOS. This was measured before the brand query optimization. Reproduce with `CF_BENCH_SECONDS=45 python tools/workload.py`.

For 100 brands the list handler previously performed 102 SQL statements including membership. A single outer join reduced this to two. In separate fresh sessions on the same synthetic SQLite fixture the median of 30 calls after one warmup changed from 4.658 ms to 0.208 ms. The API regression budget also covers session lookup.

[PostgreSQL application job](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49354603832/job/151884911700) on 58296a6 used five warmups and 50 sequential calls per operation. The first three workloads use an authenticated in-process test client. The SQL workload reuses a connection.

| Workload | Median ms | p95 ms |
|---|---:|---:|
| Organizations | 6.211 | 8.182 |
| Revision write | 10.222 | 11.940 |
| Content read | 7.266 | 7.880 |
| Latest revision SQL | 0.244 | 0.316 |

Do not compare those CI measurements with the networked SQLite workload as equivalent conditions. Publication, public requests, media and enquiries received concurrency checks, not sustained throughput measurements.

## 17. Test results

| Scope | Execution and outcome |
|---|---|
| Python regression | 73 passed, 0 failed, 0 skipped across 46 distinct test methods. Includes inherited checks. |
| PostgreSQL and SQLite | Nine paired application scenarios covered verification, stale content, review, approval, publication, views, enquiries, uploads and password reset. Two further process-level checks accepted 6 of 10 quota requests and executed one due job once. |
| Governance | Three SQLite processes accepted seven of eighteen calls. Moderator exclusion, suspension and restoration, privacy consent and role checks passed. |
| Scheduling | Due boundaries, separate engines, cancellation, revoked and reapproved snapshots, retries, retention and inbox state passed. A loopback SMTP receiver captured one message. |
| Browser | Chrome registration, token resend, verification, recovery, membership, editing, publication, dashboard, scheduling, private field clearing, moderation API boundaries, asset manifest and EDS decoration were covered across browser and API suites. Chrome tested mock AI review. Four axe states passed. |
| Recovery and clean setup | Python and Node installation, dependency consistency, SQLite upgrade fixture, Docker build, local TLS, Restic integrity, restored SQLite integrity and PostgreSQL 56-revision assertion passed. |
| Earlier failures | An SMTP fixture mishandled command case. Chrome startup timed out. A mismatched PostgreSQL client produced an incompatible archive. A TLS probe raced startup. Each was corrected and rerun. |
| Blocked or unexecuted | Real AI inference, live Adobe preview, hosted services, external mail, human assistive-technology review, non-Chrome engines and an independent audit. These are outside the passing test count. |

## 18. GitHub Actions evidence

The last integrated development revision 58296a6 has [Build](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49354603824), [Local release](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49354603832) and [Deployment validation](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49354603958) evidence. The [candidate branch runs](https://github.com/sharveshnagarajan/campaignflow/actions?query=branch%3Arelease%2Fv2.0.0-local) identify the candidate commit separately. Confirm the exact SHA before promotion. No tag or GitHub release for stable v2 is implied.

## 19. Commit history

| Revision | Scope |
|---|---|
| 467093e | Shared limits, privacy and moderation |
| 97850eb | Scheduling, worker and notifications |
| 24a1c8c | Local provider and review controls |
| 971acc2 | Metrics, TLS, workloads and backup drills |
| 4853bd0 | Dashboard, browser checks and infrastructure corrections |
| e1e9485 | EDS handoff and decorator verification |
| 81f01b3 | Upgrade, resource limits, process checks and security gates |
| 4170110 | Documentation, demo and portfolio |
| 58296a6 | Revocation regression, mock UI acceptance and brand query optimization |

See the [persistent tracker](V2_DEVELOPMENT_TRACKER.md) for intermediate CI results, failed attempts and follow-up actions.

## 20. Release information

The candidate branch is release/v2.0.0-local. The API and npm metadata identify 2.0.0-rc.1. This is a local evaluation prerelease. No merge into main, default-branch change, production release or public deployment is authorized by this report. The v1 tag and release branch remain independent.

## 21. Known limitations

Shared database quotas prioritize correctness over peak throughput. Operator flags are static ID lists. Reports are deduplicated per campaign for a day and retain a database reference that restricts deletion. Inbox delivery can repeat after process interruption. Test identity codes are accessible only inside the test process. AI cannot be assumed accurate. The dashboard shows a bounded view of history and process-level indicators. Old backups can retain deleted information.

## 22. Hardware and resources

The development host reported 10 CPU cores, 16 GiB memory and 306 GiB available disk at inspection. This is an observed host, not a minimum configuration. The API and worker have individual 1 GiB Compose limits. PostgreSQL has 1 GiB, the proxy 128 MiB and optional mail sink 256 MiB. Docker overhead and optional model memory are additional. No GPU or external subscription is required for the core demo.

## 23. Installation

Start from a fresh candidate checkout with Python 3.13 and Node 24.

```sh
git clone --branch release/v2.0.0-local https://github.com/sharveshnagarajan/campaignflow.git campaignflow-evaluation
cd campaignflow-evaluation
npm ci
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m backend.demo --check
python -m backend.demo
```

Follow the [user guide](V2_GUIDE.md) for fictional accounts and [operations guide](../../deploy/V2_OPERATIONS.md) for persistent databases, migrations and testing.

## 24. Additional expenditure

₹0. The repository is public. Standard GitHub-hosted Ubuntu runners, local tools and disposable test services were used. No paid runner, cloud account, domain, commercial license or model API was provisioned.

## 25. Original roadmap score

Using the unchanged [13-item method](ROADMAP.md), CF-01 through CF-09, CF-11 and CF-12 are complete. CF-09 now meets the stated negative-test, quota and reporting criteria with shared quotas, independent decisions and owner privacy controls. CF-11 retains the original documented-blocker option. CF-10 remains partial because hosted staging is unverified. CF-13 remains partial because live model behavior and production delivery are unverified. Thus 11 complete plus two half credits yield **12 / 13 = 92.3%**, up from the v1 baseline of 88.5%. This is the maximum demonstrated here under the current zero-cost constraints.

## 26. Separate v2 score

The tracker defines nine equally weighted gates. Each complete gate earns 1, each partially verified gate 0.5, and a pending gate 0. This is a project-specific assessment.

| Gate | Credit | Evidence or remaining condition |
|---|---:|---|
| 1 Security and privacy | 1 | Shared quotas, negative cases, consent, independent moderation and documented scans |
| 2 Automation | 1 | Scheduled operations, restart and duplicate tests, persistent notices and captured SMTP |
| 3 Local AI | 0.5 | Review UI, validated adapter and mocks. No real model measurement. |
| 4 Operations | 0.5 | Local TLS, recovery, metrics and timed reads. Full workload mix and operational alerting pending. |
| 5 Workspace | 1 | Scoped responsive, accessibility and end-to-end checks, real screenshots |
| 6 EDS | 1 | Local export, asset handoff, decorators and documented hosted blocker |
| 7 Comprehensive tests | 0.5 | Executed automated gates. Real inference, more engines and independent checks pending. |
| 8 Documentation | 1 | Guides, demo, diagrams, portfolio and attribution |
| 9 Release | 0.5 | Local candidate and evidence. Stable release withheld. |

Five completed gates and four partial gates yield **7 / 9 = 77.8%**. No additional credit is assigned for unverified functionality.

## 27. Production readiness

**Local evaluation only.** The tested two-worker setup is useful for development and demonstrations. Production requires identity delivery, operator procedures, certificate lifecycle, independent security and privacy review, recovery exercises at realistic scale, capacity validation and explicit authorization.

## 28. Recommendations

First verify a licensed local model with explicit download authorization and a resource budget. Extend browser coverage and manual accessibility review. Exercise worker crashes, mixed load, retention and delivery failure recovery at higher scale. Reassess lint dependencies, backup erasure handling and audit integrity. Pursue hosted staging and Adobe authoring only with authorized infrastructure and content.
