# CampaignFlow portfolio demonstration

## Reproducible fictional workflow

Run CF_CAPTURE_DEMO=1 node backend/browser-tests/acceptance.mjs from the repository root. The script creates a temporary SQLite database, runs migrations, starts a loopback server and launches Chrome. It registers fictional accounts, creates Alpha organization and North brand, creates and edits a seasonal campaign, uploads a test image, builds landing-page blocks, verifies the quality gate, restores a revision, submits for review, approves and publishes, submits a fictional enquiry, updates its status, checks analytics, unpublishes and verifies tenant isolation. Temporary database and browser profile are removed on exit.

## Architecture

```mermaid
flowchart TD
  UI[Browser workspace] --> API[FastAPI REST API]
  API --> AUTH[Authentication and organization roles]
  API --> CAT[Campaign and content services]
  API --> MEDIA[Media and enquiries]
  AUTH --> DB[(SQLite development database)]
  CAT --> DB
  MEDIA --> DB
  CAT --> PUB[Published snapshot and public page]
  CAT --> EDS[Experimental EDS markup export]
```

## Interview explanation

I built CampaignFlow as a marketing operations prototype to understand how content authors, reviewers and administrators collaborate. The backend uses FastAPI and SQLAlchemy, with tenant-scoped access, versioned content and an approval workflow. The browser workspace uses HTML, CSS and JavaScript. I extended Adobe's EDS boilerplate with custom blocks and an experimental markup export, rather than claiming a live AEM enterprise integration. I used AI-assisted development and verified behavior with automated backend and real Chrome tests. The application remains local; production identity and PostgreSQL validation are unfinished.

## Resume project description

**CampaignFlow — Marketing Campaign Management Prototype** | Python, FastAPI, SQLAlchemy, HTML, CSS, JavaScript, Adobe EDS boilerplate

- Developed an AI-assisted multi-tenant campaign workspace with role-based access, versioned landing-page content and approval workflows.
- Implemented customer enquiry management, media handling, aggregate analytics and experimental EDS-compatible markup export.
- Validated core workflows using automated backend tests and real Chrome acceptance tests.

Do not claim production deployment, enterprise AEM experience, live customer adoption or completed production identity security.
