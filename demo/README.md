# CampaignFlow frontend
Run from the repository root: `python3 -m http.server 8000`, then visit http://localhost:8000/demo/.
The demo uses the same block decorators as Edge Delivery Services, but is a standalone fixture, not a connected AEM site.
## Authoring contract
Campaign Banner: one row containing heading, copy and link.
Campaign Catalog: one row per campaign, first cell brand name, second cell heading, copy and link.
Brand filtering runs client-side; content remains in the document. All brands and offers are fictional.
## Verification
Run npm run lint. In a browser, select Northline (2 cards), Terra Studio (1 card), All brands (3 cards); check keyboard navigation and mobile layout.
Enquiry API, live document authoring and deployment are pending.
