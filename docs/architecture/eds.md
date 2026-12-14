# Optional Edge Delivery Services adapter

The Apache-2.0 Adobe boilerplate remains intact; scripts/aem.js is unchanged. CampaignFlow remains an independent FastAPI application. Authenticated members can GET /api/v1/organizations/{org_id}/campaigns/{item_id}/eds to download published snapshot HTML. Drafts and other tenants are rejected. Exported text is escaped and CTA URLs validated.

Document authoring mapping: use ordinary headings and paragraphs for heading/text; create a table whose first row is Campaign Banner, Campaign Action, Campaign Image or Campaign Enquiry, with content in subsequent cells. Copy the exported content manually into a supported authoring source. Image placeholders require uploading the actual image and setting alt text in that source. Enquiry placeholders are intentionally nonfunctional until an approved endpoint is configured. No automatic content upload, asset transfer, or live Adobe publishing is implemented.

Local fixture: from repository root run python3 -m http.server 8000 --bind 127.0.0.1 and open http://127.0.0.1:8000/demo/eds/. This exercises custom block decorators against EDS-shaped HTML, not the Adobe hosted content pipeline. For genuine Adobe CLI preview, configure an authorized EDS site and content source, author the tables, preview the document, then run npx -y @adobe/aem-cli up. No site has been provisioned or verified. See https://experienceleague.adobe.com/en/docs/experience-manager-cloud-service/content/edge-delivery/build/tutorial .

Traditional AEM Java/Sling/OSGi, Universal Editor and Sidekick integration are not implemented.

## V2 local handoff

Publish the approved fictional campaign in the workspace. Download **Export EDS HTML** and **Asset manifest** from the same revision. The manifest lists block order, the publication revision, image positions, authenticated download paths, author-provided alternative text and whether enquiry integration is needed. Download image bytes while signed in using the appropriate authorized client. Do not paste bearer credentials, private URLs or the manifest into published content. Upload copies to the authorized authoring source and set alt text there.

Use one table per block with the corresponding campaign-banner, campaign-action, campaign-image or campaign-enquiry name. Keep the hero first, preserve heading order and use descriptive HTTPS links without credentials. Retain the enquiry placeholder until a consent-aware endpoint, origin handling, retention policy and spam limits are configured. Export contains no active form or mail integration. Check links containing /fragments/ before authoring because the upstream autoblocker can interpret them as fragments.

The Chrome suite downloads the real HTML and manifest, parses the export, applies all four decorators, checks missing cells and validates an inert placeholder. It separately checks the fixture at /demo/eds/. This does not execute a hosted authoring round trip. No local AEM preview was listening on port 3000. No authorized Adobe site or content source was supplied.
