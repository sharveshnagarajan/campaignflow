# Local writing assistant verification

Development branch based on v2.0.0-rc.1 (9e0c7f3). Evaluation only.

| Evidence | Result |
| --- | --- |
| Prior Qwen2.5 1.5B run, supplied by project owner | 9/10 schema valid. Quality advice sometimes malformed or replacement copy. |
| Current authenticated API with synthetic provider responses | 30/30 across ten tasks and three tones. Each rejected one bad response, accepted the second and preserved the saved version. |
| Chrome with fixture provider | Passed review and discard for both advice tasks and explicit headline replacement. |
| Regression | 74/75 passed in 6.904 seconds. Sandbox denied SMTP listener bind. |
| npm run lint | Passed |
| Current real Qwen | 0/30 measured. Loopback denied before inference. Latency, memory, validity and editorial quality unscored. |

Keep real-model release approval pending. The benchmark itself produced 30 verified rows with simulated HTTP responses. Fixture timings and simulated memory have no value for inference estimates.

## Repeat with a running local Ollama instance

From the repository root with existing dependencies and the model installed, run

```sh
export CF_OLLAMA_MODEL=qwen2.5:1.5b
.venv/bin/python -m unittest discover -s backend/tests -p verify_local_ai.py > /tmp/campaignflow-qwen.jsonl
CF_REAL_AI=1 node backend/browser-tests/acceptance.mjs
```

The manual test uses disposable authenticated drafts. Inspect all 30 rows even if the test exits with failures. Record the first request separately, then median and maximum API seconds including retries. Model residency before the first request can affect latency. Record the largest loaded_bytes from Ollama /api/ps as reported model size, distinct from peak process RSS or system memory. A null reading means unavailable. The browser switch removes the fixture for two advice tasks and a headline.

Score first-pass and eventual success separately out of 30. Give editorial credit only after human review confirms task fit, factual fidelity and usable language. Count failed requests as zero. Review advice for specificity and reject disguised rewrites.

## Limits

The provider allows one retry for malformed or rejected output, with a 20-second socket timeout per attempt. This timeout does not cap total elapsed time. A single in-process slot limits concurrent calls. Long inputs may exceed the 2048-token context. Short limits and English advice verbs can reject useful answers. Structural checks cannot establish truth, relevance or resistance to misleading input. Advice is read-only. Review other suggestions before applying them to the draft and saving separately.
