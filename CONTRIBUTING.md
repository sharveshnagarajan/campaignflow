# Contributing to CampaignFlow

CampaignFlow extends Adobe's Edge Delivery Services boilerplate with a standalone marketing workspace. Preserve upstream attribution and Apache-2.0 licensing.

For v2 use an isolated branch based on the current v2 candidate. Keep the v1 tag and release branch immutable. Keep changes scoped and include tests. Never commit credentials, customer records, local databases or environment files.

From the repository root, install Node dependencies with npm ci, create a Python virtual environment and install backend/requirements.txt. Run npm run lint and python -m unittest discover -s backend/tests. For the local Chrome acceptance test, use node backend/browser-tests/acceptance.mjs with the project's .venv and Chrome installed.

Describe verification results and limitations in pull requests. Do not deploy publicly or use real customer data in tests. Use fictional accounts on loopback only.


Run the [verification commands](README.md) in a disposable environment. For schema changes include both migration directions and an upgrade fixture. Include tenant-negative cases, accessibility coverage and a record of security scans. Keep real records, service credentials, generated certificates and backup artifacts outside Git. Identify AI-assisted changes and limits of verification. Include the branch-specific aem.page preview link required by AGENTS.md for any PR. Never merge to main or change the default branch during local release preparation.
