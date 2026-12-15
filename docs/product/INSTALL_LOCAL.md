# Install and verify CampaignFlow locally

Use a separate working copy, fictional data and IPv4 loopback. The local candidate adds no dependency or migration beyond the existing RC. The historical CI baseline uses Python 3.13 and Node 24. This review also exercised Python 3.15.2 and Node 26.13.1 on macOS. Chrome is needed for browser acceptance. No model is required to run the core product.

## Existing isolated environment

From the project root, use the existing executables without modifying shared environments. In the review clone, .venv and node_modules are links. Do not reinstall over them.

```sh
.venv/bin/python -m pip check
.venv/bin/python -m backend.demo --check
.venv/bin/python -m backend.demo
```

Choose a temporary password of 12–128 characters. Open [the local workspace](http://127.0.0.1:18767/workspace/) and sign in as owner@example.test. Choose Juniper Workshop. Use review@example.test for independent moderation. The demo has no polling worker or external mail delivery. Ctrl-C stops the server and discards the temporary records.

For optional creative suggestions, confirm the existing local Ollama inventory with `ollama list`. Only if qwen2.5:1.5b is already installed, start the demo with `CF_OLLAMA_MODEL=qwen2.5:1.5b .venv/bin/python -m backend.demo`. Never paste personal data. The two advice tasks use local rules without inference. See [review and limitations](../EDITORIAL_REVIEW.md).

## Fresh offline installation

Start in a clean separate copy with no existing .venv or node_modules. Supply a trusted local wheel directory containing the pinned Python packages for this interpreter. Frontend source runs without a build step. Node checks need the lockfile packages in the local npm cache. Stop on a cache miss. The commands below avoid network installation.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --no-index --only-binary=:all: --find-links "$WHEELHOUSE" -r backend/requirements.txt
.venv/bin/python -m pip check
npm ci --offline --ignore-scripts --no-audit --no-fund
.venv/bin/python -m backend.demo --check
```

For a persistent SQLite workspace, follow [operations](../../deploy/V2_OPERATIONS.md) and the [root startup commands](../../README.md#persistent-development). Migrate an empty file to 0011 before startup. Use the same absolute DATABASE_URL and database quota mode in the worker terminal. Keep the demo, persistent environment and any previous release data separate.

## Repeat local acceptance

Run the following from the root. The release drill creates temporary files, uses in-process clients and starts two short-lived competitors. It ignores the application database URL and requires no external server. The complete test suite needs permission to bind a temporary SMTP capture socket. Chrome launches an isolated profile and temporary server on port 18765. Set CHROME to an existing executable outside macOS.

```sh
.venv/bin/python -m unittest discover -s backend/tests
.venv/bin/python -m tools.verify_release
.venv/bin/python tools/check_secrets.py
npm run lint
node_modules/.bin/stylelint demo/demo.css backend/dashboard/workspace.css backend/dashboard/public.css
node backend/browser-tests/acceptance.mjs
git diff --check
```

With the installed model running, use `CF_REAL_AI=1 CF_OLLAMA_MODEL=qwen2.5:1.5b node backend/browser-tests/acceptance.mjs`. For both measured suites see the [benchmark commands](../LOCAL_AI_VERIFICATION.md). Keep the model-only and hybrid totals separate. For the authorized EDS handoff, follow the [local export guide](../architecture/eds.md). No hosted service is needed for the fixture.

If the sandbox denies a socket, report that check as blocked until it is repeated with local permission. For an old token after a restore, expect 401 after session invalidation. For a nonmember, expect 403. A creative request may return 503 if disabled, invalid or unsupported. The draft remains available for manual editing.
