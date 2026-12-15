# Local writing assistant verification

Evaluation in the isolated development clone based on d7e0319. Existing releases remain unchanged.

## Routing and review

The editor always sends the selected brief through the authenticated draft endpoint. The server supplies the metadata below. Model JSON may contain only the suggestion field.

| source | kind | fallback | Editor behavior |
| --- | --- | --- | --- |
| model | copy | false | AI-generated copy, explicit replacement available |
| rules | advice | false | Rule-based editorial advice, read-only |
| rules | copy | true | Rule-based alternative from the source, explicit replacement available |

The quality task looks for missing event details such as a day, start time or meeting point. Improvements examines the requested action, channel and destination. Both bypass inference and ignore tone. Rules request verified information without supplying missing values. They can abstain if the source appears complete, restricted or unclear.

Creative requests try Qwen, including at most one retry. An editorial rejection can trigger a narrowly defined transformation of two independent sentences. Examples include extracting the original next step, moving an explicit date within the same invitation, combining two instructions or adding a courtesy marker for formal tone. A short heading may omit the action and a button may omit the event description. Neither is a complete replacement for a full campaign brief. Compare the source and suggestion before replacing a block. The editor never saves a suggestion automatically.

All candidates must pass strict structural and task checks. Full edits must retain the source content words, allowing limited stylistic substitutions. A change in punctuation or capitalization alone cannot pass as a rewrite. The editor receives a failure if no supported suggestion exists. A timeout, disabled model or malformed final response cannot authorize a fallback.

## Evidence

The owner reported 27/30, then 25/30, then 23/30 HTTP successes in the three earlier evaluations. The last pre-hybrid run had 20/30 first-pass successes, approximately 1.03 GiB residency and 12.865 seconds elapsed. These historical figures used different acceptance checks.

The first development comparison with stricter grounding yielded 12/30 model-only and 24/30 hybrid. The latter comprised seven AI outputs, six rule-based recommendations and eleven fallback edits. Review identified three failed descriptions, two tone requests and one button, along with short model outputs that dropped subject details. This motivated controlled date movement, formal courtesy phrasing, concise contact instructions and closer checks of titles and buttons.

### Final comparison on the original three briefs

| Mode | HTTP successes | First-attempt model acceptances | Total model acceptances | Advice from rules | Fallback copy | Failures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Model only | 10/30 | 7 | 10 | 0 | 0 | 20 |
| Hybrid | 29/30 | 2 | 4 | 6 | 19 | 1 |

Qwen2.5 1.5B reported 1,108,554,546 bytes (about 1.03 GiB). The combined test took 27.602 seconds. Summed API time was 16.845 seconds for model only and 10.493 seconds for hybrid, with the model-only run first. The hybrid neutral garden tone request failed because both outputs repeated the original. There is no deterministic neutral-tone change for already neutral prose.

Review of the hybrid responses found no new event channel, studio access or unsupported date in this set. Editorial value varies. The formal courtesy change is small, the compressed booking button reads stiffly and some SEO titles duplicate the headline. HTTP success is not editorial approval. The stricter content checks account for many model-only rejections, including legitimate paraphrases. Do not describe the hybrid result as improved Qwen performance.

### Expanded comparison

Six sources crossed with all three tones and ten tasks produced the following results in 173.913 seconds. The additional briefs covered an online astronomy lecture, a textile exhibition with online ticketing and a choir rehearsal with telephone reservations.

| Mode | HTTP successes | First-attempt model acceptances | Total model acceptances | Advice from rules | Fallback copy | Failures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Model only | 73/180 | 58 | 73 | 0 | 0 | 107 |
| Hybrid | 162/180 | 17 | 30 | 36 | 96 | 18 |

| Tone | Model only | Hybrid |
| --- | ---: | ---: |
| Neutral | 23/60 | 53/60 |
| Friendly | 24/60 | 54/60 |
| Formal | 26/60 | 55/60 |

Eight of the 18 hybrid failures were tone edits. Three were buttons, three were SEO titles, two were descriptions and two were headlines. Eleven failures came from the rehearsal brief. The conservative event vocabulary did not identify it as a supported case for rule-based copy. It still produced advice about missing contact details. The rules can repeat a recommendation across both advice tasks when only one gap is detected. Tone and wording variety remain limited. A successful response does not guarantee a perceptible tone change.

The next checkpoint is human scoring of meaning and usefulness on independently written briefs, including complete or restricted copy where abstention is preferable. Evaluate whether safe transformations can be recognized by sentence structure across unfamiliar event types. Keep that evaluation separate from this measured matrix.

All 92 backend tests passed with the local SMTP fixture permitted, including 20 assistance tests. The fixture Chrome run verified all three labels, discard and explicit replacement. Real Chrome with Ollama also passed review, replacement without saving and tenant UI isolation. JavaScript and CSS lint and diff checks passed.

## Earlier diagnostics for the 25/30 run

Five friendly requests failed twice for the pottery workshop (headline, description, summary, SEO title and quality recommendations). The saved rows contain the final 503 and attempt count only. They cannot distinguish malformed generation, schema rejection or a factual check. The same tasks succeeded with the other tones. Each tone was paired with a different source, so this cannot isolate a tone effect.

The old prompt mentioned online booking for every source and included an unrelated example in improvements. Those are plausible cues for a small model. The old retry repeated them. The prior guard required an online reservation in the source before checking the output. It missed entirely invented methods, event formats and benefits. Conversely, a phrase like “Book the workshop online” could trigger the old event check even when modifying the booking verb. The prior model also produced “Join our pottery workshop online”, which correctly fails for reservation-only copy.

Replaying the 25 saved HTTP successes against the revised checks accepted 15 and rejected 10. Three omitted registration, two omitted time qualifiers, two introduced unsupported details, two invented online roles and one changed evening to this evening. These are first rejection reasons. Replay cannot predict regeneration, retry success or editorial quality.

The pre-hybrid prompt avoids unrelated examples and scopes method references to source evidence. The retry gives a controlled reason and a task-specific instruction. No rejected suggestion is copied into the prompt. The manual test instruments generation and validation only in its own process. It records stage and reason codes alongside the synthetic brief and final API result. It never records raw rejected text, exception bodies or headers. Keep these diagnostics confined to the disposable test.

## Repeat with the installed model

Run from the isolated clone. The browser fixture uses disposable drafts. The real run requires the existing local Ollama process. Stop if the exact model is absent.

```sh
cd /private/tmp/cf-ai-review
.venv/bin/python -m unittest discover -s backend/tests -p test_assistance.py
.venv/bin/python -m unittest discover -s backend/tests
npm run lint
git diff --check
node backend/browser-tests/acceptance.mjs
ollama list
export CF_OLLAMA_MODEL=qwen2.5:1.5b
report=$(mktemp /private/tmp/campaignflow-hybrid.XXXXXX)
echo "$report"
CF_AI_MATRIX=0 .venv/bin/python -m unittest discover -s backend/tests -p verify_local_ai.py > "$report"
CF_REAL_AI=1 node backend/browser-tests/acceptance.mjs
```

The default run measures the original 30 requests separately in each mode. The optional matrix crosses six briefs with all three tones and ten tasks, producing 180 requests per mode. Keep those results separate.

```sh
matrix=$(mktemp /private/tmp/campaignflow-matrix.XXXXXX)
echo "$matrix"
CF_AI_MATRIX=1 .venv/bin/python -m unittest discover -s backend/tests -p verify_local_ai.py > "$matrix"
```

Inspect every row. Substitute the matrix path and 180 for the expanded run.

```sh
.venv/bin/python - "$report" 30 <<'PYTHON'
import json, sys
with open(sys.argv[1]) as stream:
    rows = [json.loads(line) for line in stream]
for mode in ("model_only", "hybrid"):
    group = [r for r in rows if r["mode"] == mode]
    assert len(group) == int(sys.argv[2])
    for r in group:
        print(mode, r["text"], r["tone"], r["task"], r["status"], r["diagnostics"], r["result"])
    print("Largest resident model size in bytes", max(r["loaded_bytes"] or 0 for r in group))
    print("API seconds", round(sum(r["seconds"] for r in group), 3))
PYTHON
```

The benchmark prints separate totals to stderr. The JSONL file contains synthetic inputs, controlled per-attempt reason codes, the final API response and reported model residency. It excludes raw rejected output and exception bodies. The manual test temporarily routes all tasks to the model in its first pass, including advice. This option is unavailable to API clients. The second pass uses the production route with fresh model calls for creative tasks. Do not interpret the difference as a paired retry experiment. Cache warmth and sampling can differ.

A passing test verifies routing, accounting and unchanged saved content. It does not imply all requests succeeded. Report 503 responses as failures even when abstention is appropriate. Count first-pass model success only for accepted model responses with one attempt. Check method, subject, place, timing, intent, tone and editorial usefulness against the original for each success. Report human acceptance separately. Keep release approval pending.

## Limits

The 20-second deadline covers generation, one retry and any fallback. Client cancellation cannot guarantee the local model stops computing. There is one inference slot per process. A 2,048-token context can truncate long inputs. The English rules cannot infer details in other blocks or reliably parse ambiguous dates, multiple events, negation, unusual locations or every paraphrase. A lexical match cannot prove semantic equivalence. A complete brief may have no supported recommendation, and already neutral copy may have no meaningful tone change. A null model size means residency was unavailable. Reported residency is distinct from peak process memory.
