# Contributing to CampaignFlow

CampaignFlow extends Adobe's Edge Delivery Services boilerplate with a standalone marketing workspace. Preserve upstream attribution and Apache-2.0 licensing.

Use a feature branch from develop. Keep changes scoped and include tests. Never commit credentials, customer records, local databases or environment files.

From the repository root, install Node dependencies with npm ci, create a Python virtual environment and install backend/requirements.txt. Run npm run lint and python -m unittest discover -s backend/tests. For the local Chrome acceptance test, use node backend/browser-tests/acceptance.mjs with the project's .venv and Chrome installed.

Describe verification results and limitations in pull requests. Do not deploy publicly or use real customer data in tests. Identity security remains unfinished; use fictional accounts on loopback only.
