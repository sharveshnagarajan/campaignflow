# Optional Edge Delivery Services adapter

The Apache-2.0 Adobe boilerplate remains intact; scripts/aem.js is unchanged. CampaignFlow remains an independent FastAPI application. Authenticated members can GET /api/v1/organizations/{org_id}/campaigns/{item_id}/eds to download published snapshot HTML. Drafts and other tenants are rejected. Exported text is escaped and CTA URLs validated.

Document authoring mapping: use ordinary headings and paragraphs for heading/text; create a table whose first row is Campaign Banner, Campaign Action, Campaign Image or Campaign Enquiry, with content in subsequent cells. Copy the exported content manually into a supported authoring source. Image placeholders require uploading the actual image and setting alt text in that source. Enquiry placeholders are intentionally nonfunctional until an approved endpoint is configured. No automatic content upload, asset transfer, or live Adobe publishing is implemented.

Local fixture: from repository root run python3 -m http.server 8000 --bind 127.0.0.1 and open http://127.0.0.1:8000/demo/eds/. This exercises custom block decorators against EDS-shaped HTML, not the Adobe hosted content pipeline. For genuine Adobe CLI preview, configure an authorized EDS site and content source, author the tables, preview the document, then run npx -y @adobe/aem-cli up. No site has been provisioned or verified. See https://experienceleague.adobe.com/en/docs/experience-manager-cloud-service/content/edge-delivery/build/tutorial .

Traditional AEM Java/Sling/OSGi, Universal Editor and Sidekick integration are not implemented.
