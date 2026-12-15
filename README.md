# CampaignFlow

**A multi-tenant marketing operations workspace — from content authoring to campaign performance.**

[![Release candidate](https://img.shields.io/badge/release-v2.0.0--rc.2-25634f)](https://github.com/sharveshnagarajan/campaignflow/releases/tag/v2.0.0-rc.2)
[![Build](https://img.shields.io/badge/verified%20build-passed-brightgreen)](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49496943875)
[![Local release](https://img.shields.io/badge/local%20release-passed-brightgreen)](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49496943872)
[![Deployment validation](https://img.shields.io/badge/deployment%20validation-passed-brightgreen)](https://github.com/sharveshnagarajan/campaignflow/actions/runs/49496943735)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

CampaignFlow brings campaign creation, reusable landing page content, quality checks, approval-based publishing, lead collection and analytics into a single workspace. Built with AI-assisted engineering and open-source tools, it is intended for local evaluation and portfolio demonstrations.

> **Release scope:** v2.0.0-rc.2 is a locally verified pre-release, not a production-ready hosted service. Use fictional data and loopback services.

![CampaignFlow V2 workspace](docs/portfolio/screenshots/v2-workspace.png)

## Product capabilities

| Area | Capabilities |
| --- | --- |
| Marketing operations | Multi-tenant brands, campaigns, scheduling and notifications |
| Content authoring | Reusable blocks, live preview, revisions and quality gates |
| Governance | Role-based access, approval snapshots, consent and audit events |
| Publishing | Local landing pages, enquiry forms and EDS-compatible HTML export |
| Analytics | Campaign views, enquiries and performance reporting |
| Writing assistance | Optional local Qwen2.5 1.5B generation, deterministic advice and source-grounded alternatives |

## Application gallery

Existing V2 application captures use fictional demonstration data.

### Landing page editor
![V2 landing page editor](docs/portfolio/screenshots/v2-editor.png)

### Campaign analytics
![V2 analytics](docs/portfolio/screenshots/v2-analytics.png)

### Responsive workspace
![V2 mobile workspace](docs/portfolio/screenshots/v2-mobile.png)

## Architecture and technology

```mermaid
flowchart LR
    A[HTML CSS JavaScript workspace] --> B[FastAPI]
    B --> C[SQLAlchemy and Alembic]
    C --> D[(SQLite or PostgreSQL)]
    B --> E[Local writing assistant]
    E --> F[Optional Ollama]
    B --> G[Published pages and EDS export]
    H[Background worker] --> D
```

Python · FastAPI · HTML5 · CSS3 · JavaScript · SQLAlchemy · Alembic · SQLite · PostgreSQL · Docker · Ollama · Adobe Edge Delivery Services-compatible export

## Verified engineering results

| Check | Release evidence |
| --- | --- |
| Backend regression | 92/92 local test executions passed |
| Assistance tests | 20/20 passed |
| Mixed workload | 200/200 successful requests |
| Hybrid writing benchmark | 162/180 accepted responses |
| Editorial usefulness | 108/180 usable drafts |
| GitHub Actions | Build, Local release and Deployment validation passed |

The badges above refer to recorded checks for release commit [`ceec200`](https://github.com/sharveshnagarajan/campaignflow/commit/ceec20095fb66b2437f58495d4d8748bbe6a4a7e), not a claim that every future commit passes. Model-only acceptance was 73/180; most hybrid successes came from deterministic rules or fallback edits. Human review remains necessary. Hosted staging, live Adobe integration, production email and independent security/accessibility assessment remain outside the verified scope.

## Documentation

[Release audit](docs/product/LOCAL_RELEASE.md) · [Offline installation](docs/product/INSTALL_LOCAL.md) · [Editorial review](docs/EDITORIAL_REVIEW.md) · [Historical RC report](docs/product/V2_FINAL_PROJECT_REPORT.md) · [User and API guide](docs/product/V2_GUIDE.md) · [Operations](deploy/V2_OPERATIONS.md) · [Architecture](docs/architecture/V2.md) · [Demo walkthrough](docs/portfolio/V2_DEMO.md) · [Security](SECURITY.md) · [Tracker](docs/product/V2_DEVELOPMENT_TRACKER.md)

## Start with installed dependencies

From the repository root run `.venv/bin/python -m backend.demo --check`, then `.venv/bin/python -m backend.demo`. Use the [offline guide](docs/product/INSTALL_LOCAL.md) for isolated setup and recovery checks. Keep linked dependency directories intact. The verified release candidate is available as `v2.0.0-rc.2`. No stable V2 release is claimed.

## Fresh local installation with registry access

Use a clean checkout, Python 3.13, Node 24 and a POSIX shell. Keep all v1 data separate.

```sh
npm ci
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m pip check
python -m backend.demo --check
python -m backend.demo
```

Open http://127.0.0.1:18767/workspace/ with owner@example.test or review@example.test and the password you supplied. Stop with Ctrl-C. This demonstration is temporary.

## Persistent development

Use a fresh file path and activate the same environment in the worker terminal. Do not start the persistent installation against the original demo.

```sh
export DATABASE_URL=sqlite:///./campaignflow-v2.sqlite3
export CF_LIMIT_MODE=database
alembic -c backend/alembic.ini upgrade head
uvicorn backend.app:app --host 127.0.0.1 --port 18001 --no-proxy-headers --no-access-log
```

Open http://127.0.0.1:18001/workspace/. Run `python -m backend.worker` with the same environment for scheduled operations. See [operations](deploy/V2_OPERATIONS.md) for Compose, certificates and the backup drill. The development server uses bearer sessions unless cookie mode is explicitly configured.

## Verification

```sh
npm run lint
npx --no-install stylelint demo/demo.css backend/dashboard/workspace.css backend/dashboard/public.css
python -m unittest discover -s backend/tests
python -m tools.verify_release
python tools/check_secrets.py
node backend/browser-tests/acceptance.mjs
```

Chrome acceptance requires a local Chrome executable. Set CHROME on platforms where the macOS application path does not apply. The [EDS guide](docs/architecture/eds.md) covers local authoring placeholders. Installed Qwen2.5 1.5B was tested separately from rule-based suggestions. Hosted staging, production email and live Adobe authoring remain outside the local evaluation. See [v1 evidence](docs/product/FINAL_PROJECT_REPORT.md) for the preserved baseline.

## Attribution

Based on Adobe's [AEM boilerplate](https://github.com/adobe/aem-boilerplate). Original upstream licensing and attribution are retained. See LICENSE.

<details><summary>Original upstream setup guidance</summary>

# Your Project's Title...
Your project's description...

## Environments
- Preview: https://main--{repo}--{owner}.aem.page/
- Live: https://main--{repo}--{owner}.aem.live/

## Documentation

Before using the aem-boilerplate, we recommend you to go through the documentation on https://www.aem.live/docs/ and more specifically:
1. [Developer Tutorial](https://www.aem.live/developer/tutorial)
2. [The Anatomy of a Project](https://www.aem.live/developer/anatomy-of-a-project)
3. [Web Performance](https://www.aem.live/developer/keeping-it-100)
4. [Markup, Sections, Blocks, and Auto Blocking](https://www.aem.live/developer/markup-sections-blocks)

## Installation

```sh
npm i
```

## Linting

```sh
npm run lint
```

## Local development

1. Create a new repository based on the `aem-boilerplate` template
1. Add the [AEM Code Sync GitHub App](https://github.com/apps/aem-code-sync) to the repository
1. Install the [AEM CLI](https://github.com/adobe/helix-cli): `npm install -g @adobe/aem-cli`
1. Start AEM Proxy: `aem up` (opens your browser at `http://localhost:3000`)
1. Open the `{repo}` directory in your favorite IDE and start coding :)

</details>
