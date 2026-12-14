> Historical v1 reference. For v2 follow [current setup](../../README.md) and [operations](../../deploy/V2_OPERATIONS.md).

# Proposed architecture
## ADR-001: modular monolith
Use a Python HTTP API and relational database with a same-origin dashboard and standalone public renderer. Preserve existing Adobe blocks separately. Avoid microservices until justified by measured load.
Candidate stack: FastAPI, SQLAlchemy, Alembic, PostgreSQL production; SQLite for local tests only. Verify supported Python runtime and dependencies before implementation. Authentication provider selection remains open; do not invent cryptography.
## Trust boundaries
Browser -> HTTPS application -> authorization/service layer -> database.
Public renderer reads immutable published revisions only. Public enquiry endpoint validates campaign publication and applies quotas. Dashboard uses authenticated organization membership on every request.
Adobe EDS is an optional adapter, not a prerequisite for standalone publishing. No live authoring access verified.
## Proposed data model
Users 1:N memberships N:1 organizations.
Organizations 1:N brands 1:N campaigns 1:N revisions.
Campaigns reference an approved published revision; revisions contain validated structured blocks.
Organizations 1:N audit events; campaigns 1:N enquiries and approval requests.
All tenant-owned rows carry organization ID; composite foreign keys enforce tenant consistency. Unique organization slug and campaign slug within organization. UTC timestamps, indexes on tenant and status, transactional publication.
Later: media assets, notifications, analytics events, publishing jobs.
## API contract
/api/v1/organizations, /brands, /campaigns, /revisions, /reviews, /publish, /enquiries; public routes separate from authenticated routes. Pagination, structured errors, request IDs, explicit authorization. Final OpenAPI schema follows implementation.
## Deployment
Local -> staging -> production. Managed PostgreSQL, HTTPS, secrets via environment, migrations, health checks, backups, rollback. Hosting and Docker availability not yet verified.
