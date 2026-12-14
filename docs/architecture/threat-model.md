# Initial threat model
Assets: credentials, sessions, organization data, drafts, published content, leads, audit history.
Actors: anonymous visitor, tenant member, malicious tenant, administrator, compromised dependency.
| Threat | Required control | Verification |
|---|---|---|
| Cross-tenant access | membership checks and scoped queries | two-tenant negative API tests |
| XSS/phishing | typed content, escaped output, safe URLs, moderation | malicious content fixtures |
| SQL injection | parameterized ORM queries | hostile input tests |
| CSRF/session theft | proven auth, secure cookies, CSRF protection | session and CSRF tests |
| Spam | rate limits, quotas, abuse reporting | repeated submission tests |
| Secret leakage | environment secrets, ignore rules, CI scanning | tracked-file and secret checks |
| SSRF | no arbitrary server-side URL fetching | reject private destinations if fetching introduced |
| Malicious uploads | defer uploads until validation and storage isolation | upload tests before release |
| Data loss | backups and restore drills | staging restoration |
Public registration and publishing remain gated until abuse and privacy controls are verified.

## V2 residual risks

| Boundary | Implemented checks | Residual risk |
|---|---|---|
| Multi-worker authentication | Hashed quota keys, bounded shared windows and replay tests | Shared proxy peers, clock skew, contention and untrusted local administrators |
| Data subject requests | Owner export and destructive withdrawal, cascading receipts, non-content audit names | Identity proof is external. Backup copies survive until expiry. |
| Moderation | Independent verified allow-list, tenant exclusion, transactional state and notes | No appeals, escalation service or independent note redaction |
| Worker | Conditional claim, role recheck, approved snapshot version, bounded retry | SMTP duplicates after a crash, clock skew and changes in administrator authority |
| Local AI | Disabled default, fixed loopback route, bounded text, no tools and explicit acceptance | Prompt manipulation, inaccurate claims, pasted secrets and local daemon configuration |
| Operational visibility | Request IDs, aggregate counters, verified operator roles | Process-local statistics reset, no external alert receiver or immutable audit archive |

Security checks are defensive checks on disposable resources. No live target scan or external penetration testing was performed.
