# User, administrator and API guide

## Local evaluation

Run the [quick start](../../README.md). For a repeatable demonstration use `python -m backend.demo`. Enter a temporary password. Choose owner@example.test and Juniper Workshop. The demo seeds an isolated temporary database. It does not start a scheduler. Closing it discards those fictional records. Use the separate persistent development configuration for worker tests.

Choose an organization before working. Create a brand, then a draft with a lowercase hyphenated slug. Campaign search matches a literal title substring, including punctuation. Filter by status, sort by title or newest and navigate eight rows per page. The overview and scheduling selector cover the first 100 campaigns. View and enquiry bars represent cumulative requests, including repeated views. The ratio is enquiries per 100 views. There is no claim of unique visitors.

Add a hero, description and descriptive HTTPS action. Add optional images with meaningful alternative text and an enquiry block. Review any local suggestions before applying them, save, then run the saved quality checks. Address blocking findings, submit, approve and publish. Only the approved snapshot is visible. Unpublishing returns it to draft. If a save conflicts, preserve your text locally, reopen the latest revision and reconcile. Do not paste sensitive information into an AI request.

## Review a writing suggestion

Select one block and a task. **Rule-based editorial advice** identifies a missing detail and cannot replace the text. **AI-generated copy** comes from the local model. A **rule-based alternative** uses source text after a rejected model suggestion. If neither is suitable, keep the original. Check dates, venues, actions, booking methods and tone. Replace only the intended field. A short button label can omit important information from a full paragraph. Discard clears the suggestion. Replacement changes the unsaved draft only.

The authenticated assist response includes suggestion, source (model or rules), kind (copy or advice) and fallback (true only for alternative copy). A 503 can indicate that no reliable suggestion exists. See the [editorial review](../EDITORIAL_REVIEW.md).

## Calendar and inbox

Owners and admins can schedule publication of approved campaigns or withdrawal of approved or live campaigns. Select a device-local time. The browser converts it to UTC. Rescheduling accepts an ISO timestamp with an explicit offset. Check the conversion around daylight-saving transitions. Times after the signed 32-bit timestamp boundary in January 2038 are unavailable. Cancel pending entries from Schedule. History shows the last ten attempts per displayed job.

Owners can preview eligible enquiry counts and choose a daily retention task for 30–3650 days. Confirm the preview, backup policy and organization before scheduling deletion. Edit timing or cancel and recreate to change the period. The worker must be running. The older manual purge remains available. Aggregate counters persist after deletion.

Notifications list the latest 50 entries. Mark all read affects all visible entries. Preferences can suppress future organization activity and request test mail. Security notices remain in the inbox. Membership changes take effect on the next request. Reload the workspace to refresh data after external changes.

## Privacy and reporting

The public form requires consent to share details with the organization to answer the enquiry. New records receive an enquiry-v1 timestamp and purpose. The organization must verify the requester's identity outside the system first. An owner can export the individual receipt and enquiry, withdraw consent and immediately erase both, or use the erasure API. A manager's existing lead deletion also cascades to the receipt. Confirm the correct record before acting. No recipient delivery, external identity proof, portable consent archive or legal compliance certification is included.

The owner handles tenant membership. A separate operator configures CF_MODERATORS and CF_OPERATORS as comma-separated numeric user IDs. Never allocate privileges to a future or unknown ID. Verify the account first. The evaluation demo assigns its seeded review account both roles. Public reports accept spam, misleading, privacy or other. Duplicate reports for the same campaign within a rolling day produce a single flag. The owner sees an audit event. A verified independent moderator can review, dismiss, suspend or restore from Moderation. Membership in the reported organization excludes that moderator even if allow-listed. Suspension blocks the public page, media and enquiries. Restoration returns the previously published snapshot. Use concise non-personal notes. Report references restrict permanent campaign deletion. Do not grant a tenant owner access to system metrics just to view analytics.

## API reference

Open /docs on the local instance for generated request and response schemas. The base is /api/v1. For bearer mode use the Authorization header with the Bearer scheme. No URL credentials. Cookie writes require the exact Origin and X-CF-CSRF header set to 1. A missing session returns 401, missing authority 403, missing or hidden rows 404, stale state 409, invalid data 422, limited requests 429 and disabled providers 503.

| Method and path relative to the base | Access and result |
|---|---|
| POST /auth/register, /auth/login, /auth/logout, /auth/revoke-all | Account creation, authentication and session controls |
| POST /auth/verification/request or /confirm and /auth/recovery/request or /confirm | Supply email to request. Supply token to confirm, plus a new password for recovery. |
| GET /organizations | Membership-filtered organizations |
| GET /organizations/{org}/campaigns | Query parameters query, status, sort, offset and limit |
| PUT /organizations/{org}/campaigns/{id}/content | Version and validated structured blocks |
| POST /organizations/{org}/campaigns/{id}/transition | Status subject to role, quality and lifecycle checks |
| POST /organizations/{org}/campaigns/{id}/assist | Editors only. Supply task, tone and draft text. |
| GET /organizations/{org}/campaigns/{id}/eds and /eds/manifest | Published HTML and private handoff metadata |
| GET or DELETE /organizations/{org}/leads/{id}/privacy | Owner. DELETE requires reason=withdraw or reason=erase. |
| GET or POST /organizations/{org}/jobs | Manager list or create. Supply kind, due and campaign_id or days. |
| PUT or DELETE /organizations/{org}/jobs/{id} | Edit or cancel a queued job |
| GET /organizations/{org}/jobs/preview?days=365 | Owner dry run |
| GET or PUT /notifications and POST /notifications/read | Own inbox and preferences |
| GET /moderation and POST /moderation/{id} | Independent review, action and note |
| GET /ready and GET /operations | Database probe and private operational dashboard |

Public paths use /p/{organization}/{campaign} with POST suffixes /enquiry and /report. These are separate from the authenticated API.
