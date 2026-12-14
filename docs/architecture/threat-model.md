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
