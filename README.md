# CampaignFlow 2.0.0-rc.1

Local evaluation candidate for a multi-tenant campaign workspace. Use only fictional data and loopback services. The application includes approval snapshots, scoped moderation, consent receipts, durable scheduling, notifications, optional local writing assistance and EDS-compatible downloads.

[Local release decision and roadmap audit](docs/product/LOCAL_RELEASE.md) · [Offline installation](docs/product/INSTALL_LOCAL.md) · [Editorial review](docs/EDITORIAL_REVIEW.md) · [Historical RC report](docs/product/V2_FINAL_PROJECT_REPORT.md) · [User and API guide](docs/product/V2_GUIDE.md) · [Operations](deploy/V2_OPERATIONS.md) · [Architecture](docs/architecture/V2.md) · [Demo](docs/portfolio/V2_DEMO.md) · [Security](SECURITY.md) · [Tracker](docs/product/V2_DEVELOPMENT_TRACKER.md)

![CampaignFlow dashboard with fictional activity](docs/portfolio/screenshots/v2-analytics.png)

## Start with installed dependencies

From the repository root run `.venv/bin/python -m backend.demo --check`, then `.venv/bin/python -m backend.demo`. Use the [offline guide](docs/product/INSTALL_LOCAL.md) for isolated setup and recovery checks. Keep linked dependency directories intact. This development snapshot preserves the RC version and adds the reviewed hybrid assistant. It has no stable tag.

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
