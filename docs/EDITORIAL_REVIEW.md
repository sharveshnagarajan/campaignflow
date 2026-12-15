# Editorial review of the frozen local assistant

This is a Codex review of synthetic output, pending the maintainer’s independent sign-off. The original and expanded runs overlap. Keep their denominators separate. The table groups identical hybrid suggestions by source and task. Counts include repeats across tones. The underlying [benchmark](LOCAL_AI_VERIFICATION.md) records HTTP success separately.

| Run | Usable draft | Revise | Confirm scope | Abstained | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 17 | 11 | 1 | 1 | 30 |
| Expanded | 108 | 52 | 2 | 18 | 180 |

“Usable draft” means suitable for an editor to consider for that field. A title or button alone does not preserve a full brief. “Revise” includes slight tone differences, merely joining sentences, awkward wording, a one-sentence description, a vague booking instruction or a search title that starts with the invitation instead of the topic. “Confirm scope” identifies a possible shift from the timing of a visit to the timing of a walk or tour. Confirm the schedule with the author. These judgments assess the resulting text and task fit. They do not certify factual truth or score brand voice.

## Findings

- Pottery reservations stayed online without representing the workshop as virtual. No new studio access, price, stock level or booking channel appeared in the reviewed hybrid results. The remote lecture retained its email registration step in full copy. The exhibition retained Willow Hall in full copy.
- The garden summary binds Saturday directly to the walk. A library description ties the tour to June. Both readings are plausible but stronger than the source. Do not publish without confirming. A requested tone change may amount to a courtesy word. The two advice tasks sometimes identify the same gap.
- The comparison path returned 10 and 73 accepted model outputs. Reviewing these separately exposed weak advice, including asking for the topic of an astronomy lecture, asking for the type of a pottery workshop and suggesting “recently acquired” library items without evidence. That path is a test-only comparison. Production editorial advice uses rules.
- The original run recorded 20 model-only failures and one hybrid failure. The expanded run recorded 107 model-only failures and 18 hybrid failures. Each followed two validation rejections. Each returned HTTP 503 with only “Local suggestion unavailable”. Rejected text was not captured. The benchmark checked saved version 1 at the end. The browser checks independently verified discard, read-only advice and manual replacement without saving.
- Retain the local review requirement. No result permits automatic publication. No additional recognition rules were introduced during this review.

## Source briefs

1. Visit our community garden on Saturday. Register for a guided walk.
2. Join our evening pottery workshop. Reserve your seat online.
3. Explore the library archive in June. Contact the library to book a tour.
4. Attend the online astronomy lecture on Tuesday. Email the observatory to register.
5. Visit the textile exhibition at Willow Hall on Friday. Book tickets online.
6. Join the outdoor choir rehearsal on May 6 at noon. Call reception to reserve a seat.

## Hybrid suggestions reviewed

| Brief | Task | Output | Original | Expanded | Decision |
| ---: | --- | --- | ---: | ---: | --- |
| 1 | cta | Register for a guided walk | 1 | 3 | Usable draft |
| 1 | description | On Saturday, visit our community garden. Register for a guided walk. | 1 | 3 | Usable draft |
| 1 | headline | Visit our community garden on Saturday | 1 | 3 | Usable draft |
| 1 | improvements | Explain how readers should complete the requested booking step. | 1 | 3 | Revise |
| 1 | quality recommendations | Add the confirmed start time so readers can plan ahead. | 1 | 3 | Usable draft |
| 1 | rewrite | Visit our community garden on Saturday and register for a guided walk. | 1 | 3 | Revise |
| 1 | seo description | Our community garden on Saturday — register for a guided walk. | 1 | 3 | Usable draft |
| 1 | seo title | Visit our community garden on Saturday | 1 | 3 | Revise |
| 1 | summary | Our community garden on Saturday — register for a guided walk. | 0 | 2 | Usable draft |
| 1 | summary | Register for a guided walk at the community garden on Saturday. | 1 | 1 | Confirm scope |
| 1 | tone | No suggestion | 1 | 1 | Abstained |
| 1 | tone | Please visit our community garden on Saturday and register for a guided walk. | 0 | 2 | Revise |
| 2 | cta | Reserve seat online | 1 | 3 | Revise |
| 2 | description | Join us for the evening pottery workshop. Reserve your seat online. | 1 | 3 | Usable draft |
| 2 | headline | Join our evening pottery workshop | 1 | 3 | Usable draft |
| 2 | improvements | Specify where readers can complete the reservation. | 1 | 3 | Usable draft |
| 2 | quality recommendations | Specify the confirmed day so readers know when to attend. | 1 | 3 | Usable draft |
| 2 | rewrite | Join our evening pottery workshop and reserve your seat online. | 1 | 3 | Revise |
| 2 | seo description | Our evening pottery workshop — reserve your seat online. | 1 | 3 | Usable draft |
| 2 | seo title | Join our evening pottery workshop | 1 | 3 | Revise |
| 2 | summary | Our evening pottery workshop — reserve your seat online. | 1 | 3 | Usable draft |
| 2 | tone | Join our evening pottery workshop. Please reserve your seat online. | 0 | 1 | Revise |
| 2 | tone | Join our evening pottery workshop. Reserve your spot online. | 1 | 2 | Revise |
| 3 | cta | Contact the library for tour booking | 1 | 3 | Revise |
| 3 | description | Contact the library to book a tour of the library archive in June. | 0 | 1 | Confirm scope |
| 3 | description | In June, explore the library archive. Contact the library to book a tour. | 1 | 2 | Usable draft |
| 3 | headline | Explore the library archive in June | 1 | 3 | Usable draft |
| 3 | improvements | Add verified details readers can use to reach you. | 1 | 3 | Usable draft |
| 3 | quality recommendations | Specify the confirmed day so readers know when to attend. | 1 | 3 | Usable draft |
| 3 | rewrite | Explore the library archive in June and contact the library to book a tour. | 1 | 3 | Revise |
| 3 | seo description | The library archive in June — contact the library to book a tour. | 1 | 3 | Usable draft |
| 3 | seo title | Explore the library archive in June | 1 | 3 | Revise |
| 3 | summary | The library archive in June — contact the library to book a tour. | 1 | 3 | Usable draft |
| 3 | tone | Explore the library archive in June. Please contact the library to book a tour. | 1 | 1 | Revise |
| 3 | tone | No suggestion | 0 | 2 | Abstained |
| 4 | cta | Email the observatory to register | 0 | 3 | Usable draft |
| 4 | description | On Tuesday, attend the online astronomy lecture. Email the observatory to register. | 0 | 3 | Usable draft |
| 4 | headline | Attend the online astronomy lecture on Tuesday | 0 | 3 | Usable draft |
| 4 | improvements | Add verified details readers can use to reach you. | 0 | 3 | Usable draft |
| 4 | quality recommendations | Add the confirmed start time so readers can plan ahead. | 0 | 3 | Usable draft |
| 4 | rewrite | Attend the online astronomy lecture on Tuesday and email the observatory to register. | 0 | 2 | Revise |
| 4 | rewrite | Email the observatory to register for the online astronomy lecture on Tuesday. | 0 | 1 | Usable draft |
| 4 | seo description | The online astronomy lecture on Tuesday — email the observatory to register. | 0 | 3 | Usable draft |
| 4 | seo title | Attend the online astronomy lecture on Tuesday | 0 | 3 | Revise |
| 4 | summary | The online astronomy lecture on Tuesday — email the observatory to register. | 0 | 3 | Usable draft |
| 4 | tone | Attend the online astronomy lecture on Tuesday. Please email the observatory to register. | 0 | 1 | Revise |
| 4 | tone | No suggestion | 0 | 2 | Abstained |
| 5 | cta | Book Tickets Online | 0 | 1 | Usable draft |
| 5 | cta | Book tickets online | 0 | 1 | Usable draft |
| 5 | cta | Book tickets online. | 0 | 1 | Usable draft |
| 5 | description | On Friday, visit the textile exhibition at Willow Hall. Book tickets online. | 0 | 3 | Usable draft |
| 5 | headline | Textile Exhibition at Willow Hall on Friday | 0 | 1 | Usable draft |
| 5 | headline | Visit the textile exhibition at Willow Hall on Friday | 0 | 2 | Usable draft |
| 5 | improvements | Specify where readers can complete the reservation. | 0 | 3 | Usable draft |
| 5 | quality recommendations | Add the confirmed start time so readers can plan ahead. | 0 | 3 | Usable draft |
| 5 | rewrite | Visit the textile exhibition at Willow Hall on Friday and book tickets online. | 0 | 3 | Revise |
| 5 | seo description | The textile exhibition at Willow Hall on Friday — book tickets online. | 0 | 3 | Usable draft |
| 5 | seo title | Visit the textile exhibition at Willow Hall on Friday | 0 | 3 | Revise |
| 5 | summary | The textile exhibition at Willow Hall on Friday — book tickets online. | 0 | 3 | Usable draft |
| 5 | tone | No suggestion | 0 | 2 | Abstained |
| 5 | tone | Visit the textile exhibition at Willow Hall on Friday. Please book tickets online. | 0 | 1 | Revise |
| 6 | cta | No suggestion | 0 | 3 | Abstained |
| 6 | description | Call the reception to reserve a seat for the outdoor choir rehearsal on May 6 at noon. | 0 | 1 | Revise |
| 6 | description | No suggestion | 0 | 2 | Abstained |
| 6 | headline | Join the outdoor choir rehearsal on May 6 at noon. | 0 | 1 | Usable draft |
| 6 | headline | No suggestion | 0 | 2 | Abstained |
| 6 | improvements | Add verified details readers can use to reach you. | 0 | 3 | Usable draft |
| 6 | quality recommendations | Add verified details readers can use to reach you. | 0 | 3 | Usable draft |
| 6 | rewrite | Call the reception to reserve a seat for the outdoor choir rehearsal on May 6 at noon. | 0 | 2 | Revise |
| 6 | rewrite | Please join the outdoor choir rehearsal on May 6 at noon. Call reception to reserve a seat. | 0 | 1 | Usable draft |
| 6 | seo description | Call reception to reserve a seat for the outdoor choir rehearsal on May 6 at noon. | 0 | 3 | Usable draft |
| 6 | seo title | No suggestion | 0 | 3 | Abstained |
| 6 | summary | Call reception to reserve a seat for the outdoor choir rehearsal on May 6 at noon. | 0 | 2 | Usable draft |
| 6 | summary | Call the reception to reserve a seat for the outdoor choir rehearsal on May 6 at noon. | 0 | 1 | Revise |
| 6 | tone | Call the reception to reserve a seat for the outdoor choir rehearsal on May 6 at noon. | 0 | 1 | Revise |
| 6 | tone | No suggestion | 0 | 1 | Abstained |
| 6 | tone | Please join the outdoor choir rehearsal on May 6 at noon. Call reception to reserve a seat. | 0 | 1 | Revise |
