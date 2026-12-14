# CampaignFlow evaluation security

Use fictional data on loopback. This candidate has no public service, production mail or independent security certification. Do not expose the API, dashboard, inbox, databases or backup repositories on public interfaces.

Report suspected vulnerabilities privately through the repository's security reporting channel if enabled, or ask the maintainer for a private channel. Do not include credentials, live records, exploit code or private keys in public issues. Include the version, affected component, expected behavior and a minimal redacted local reproduction.

## Boundaries

- The server authorizes tenant membership independently of the workspace. Independent moderation requires a verified operator-selected account outside the tenant. Revisit operator allow-lists after database restores.
- Cookies require HTTPS, an exact origin and the custom CSRF header. Bearer mode is for isolated development. Keep secrets out of URLs. Never expose test mail through HTTP.
- PostgreSQL counters give shared fixed windows. Losing the counter database fails closed. The memory fallback is per process. Forwarded addresses are ignored by the supplied server commands. Behind the local proxy, peer limits can therefore be shared by clients. Do not blindly trust a forwarded header.
- Auth bodies are bounded to 8 KiB. Other buffered API JSON is bounded to 1 MiB. Media and public forms use separate streaming limits. Treat all written copy and AI suggestions as untrusted.
- The scanner gate covers the checked-out tree. It is not a complete history audit. Audit records are append-oriented application records. A database administrator can change them. They are not tamper-proof.

See [threat model](docs/architecture/threat-model.md), [operations](deploy/V2_OPERATIONS.md) and [privacy workflow](docs/product/V2_GUIDE.md).
