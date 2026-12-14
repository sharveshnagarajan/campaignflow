# Local API foundation
From repository root:
```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/alembic -c backend/alembic.ini upgrade head
.venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8001
```
Open http://127.0.0.1:8001/docs. Health is process liveness only. POST /api/v1/quality validates a draft without saving it. No authenticated CRUD yet. Do not expose this development API publicly.
Run tests: .venv/bin/python -m unittest discover -s backend/tests -v

Development authentication: register and login at /api/v1/auth/register and /api/v1/auth/login; send returned bearer token in Authorization header. Sessions expire after one hour and logout revokes them. Organization creation grants owner membership. Organization reads require membership. Do not store tokens in browser localStorage. Public registration, email verification, rate limits, recovery, invitations, role administration and production session transport remain release blockers. Argon2id is a maintained hashing library, not a complete identity provider.

Catalog API: /api/v1/organizations/{org_id}/brands and /campaigns support GET list, POST create, GET item, PUT item and DELETE item. Lists return up to 100 records with offset. Owners/admins manage brands and delete drafts; authors can edit campaigns; viewers read only. Campaign transition endpoint accepts draft -> in_review, in_review -> draft or archived, draft -> archived. Publishing is deliberately disabled pending immutable revisions and quality gates. Dashboard integration is pending; use local OpenAPI docs to exercise endpoints.

Dashboard: after migration and local Uvicorn startup, open http://127.0.0.1:8001/workspace/. Register with fictional test data, create an organization, add a brand and campaign, submit for review, return to draft and sign out. Tokens remain in JavaScript memory and reload signs out locally. Do not expose the development server publicly. Lists show the first 100 records; edit forms and pagination controls are pending. Chrome headless rendering and asset loading verified; interactive browser workflow still requires verification.

Dashboard acceptance: run node backend/browser-tests/acceptance.mjs with Node 22+ and Chrome (set CHROME to its executable path on other platforms). Uses a temporary database and browser profile, loopback server, fictional accounts, and cleans up afterward. Tested registration, login, creation, title/slug and brand-name edits, review transitions, logout, tenant UI isolation and 390px horizontal overflow. Editing currently uses native prompts; campaign brand reassignment and polished edit forms are pending.

Page builder: open a draft campaign's Page builder button. Add hero, heading, text or CTA blocks, move blocks up, remove blocks and save. Each save creates a new numbered revision; stale saves return 409. CTA URLs require HTTPS; preview uses text nodes and non-clickable CTA styling. No arbitrary HTML, publishing, revision history UI or restoration yet. Unsaved changes are discarded when leaving the editor.

Quality and history: the page builder checks the saved revision, reports critical findings and warnings, and lists the latest 100 revision numbers. Restore copies the selected revision into a new version. Review submission requires one leading hero, nonempty text and CTA, and HTTPS CTA URLs. Descriptive CTA labels and shorter headlines are advisory. These are heuristic accessibility checks, not WCAG certification or destination reputation checks. Editor navigation is restricted while open; closing, logout and browser unload have unsaved-change guards. Session expiry can still discard edits. Concurrent lifecycle transitions require further hardening before public deployment.

Publishing: reviewers and owners/admins may approve or return a submitted campaign to draft. Only owners/admins publish or unpublish. Approval copies the validated revision and title into a snapshot; published content is read-only. Unpublishing returns to draft and removes the active snapshot (content revisions remain). Public route /p/{organization-slug}/{campaign-slug} returns 404 until published. Escaped HTML and restrictive CSP are used. Campaign writes and transitions acquire a database write lock before checking state; concurrent stress testing and PostgreSQL verification remain pending. Reviewer membership provisioning UI, approval audit history and independent reviewer requirements are not implemented. Local testing only; do not expose publicly.
