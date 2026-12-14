# CampaignFlow product requirements
Status: initial proposal, 2026-12-14
## Problem and audience
Small businesses and agencies need to create branded landing pages, validate content, publish campaigns and capture enquiries without developer intervention.
Personas: business owner (configure brand, publish), author (edit drafts), reviewer (approve), visitor (view and enquire).
## MVP journey
Sign in -> create organization -> create brand -> create campaign -> edit structured blocks -> validate -> approve -> publish immutable revision -> visitor submits enquiry -> authorized owner views lead.
## Acceptance criteria
- Two organizations cannot read or mutate one another's resources, including guessed identifiers.
- An author cannot publish without permission; critical validation failures block publication.
- Published content remains unchanged when a draft is edited.
- Public forms accept validated, rate-limited submissions for published campaigns only.
- A lead is visible only to authorized members of its organization.
- A clean installation can run documented tests and reproduce the demo.
- Public beta requires HTTPS, verified authentication, abuse reporting, quotas, backup restoration and operational monitoring.
## Scope
MVP: accounts, organizations, brands, campaign editor, approval, publishing, enquiries, basic quality checks. Later: media uploads, scheduling, analytics, notifications, AI, advanced editor, additional roles and integrations.
Success measures: completion of MVP journey, zero failing tenant-isolation tests, measured accessibility and performance, genuine user feedback. No fabricated usage metrics.
