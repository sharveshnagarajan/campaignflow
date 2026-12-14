# CampaignFlow

A local-first, multi-tenant marketing campaign management prototype built on Adobe Edge Delivery Services boilerplate with a standalone FastAPI workspace.

## Features

- Organization-scoped brands, campaigns and role-based access
- Landing-page block editor, revision history and quality checks
- Review, approval, publication and enquiry collection
- Media library, aggregate analytics and administrative audit events
- Experimental EDS markup export and custom blocks

## Application screenshots

Captured from the actual local Chrome acceptance workflow using fictional test data.

![Campaign workspace](docs/portfolio/screenshots/workspace.png)

![Content editor](docs/portfolio/screenshots/editor.png)

![Analytics](docs/portfolio/screenshots/analytics.png)

## Run locally

From the repository root:

```sh
npm ci
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
alembic -c backend/alembic.ini upgrade head
uvicorn backend.app:app --host 127.0.0.1 --port 8001
```

Open http://127.0.0.1:8001/workspace/ and use fictional data only.

## Verification

```sh
npm run lint
python -m unittest discover -s backend/tests
node backend/browser-tests/acceptance.mjs
```

See [demo workflow and interview notes](docs/portfolio/DEMO.md), [architecture](docs/architecture/architecture.md), and [EDS integration](docs/architecture/eds.md).

## Scope and limitations

This is a development MVP, not a production SaaS service. Email verification, password recovery and secure cookie integration remain unverified and excluded from this branch. PostgreSQL and Docker runtime integration are not validated. EDS export is a prototype, not a live Adobe authoring integration. No real customer data is required.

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
