# Maritcho docs index

Start here, then open only what you need. The layout follows Andrej Karpathy's
[LLM wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) idea: pages that link to
each other and are corrected as part of the work, so nobody has to rediscover a decision.

## Product

- [Vision](discovery/vision_document.md): who Maritcho is for and why
- [Business case](discovery/business_case.md): how it earns money
- [Product requirements](requirements/prd.md) and [system requirements](requirements/srs.md)
- [Glossary](GLOSSARY.md): one word for each idea

## State of the work

- [Backlog](backlog.md): what's done and what's next
- [Features](../FEATURES.md): what web and mobile each have
- [Project plan](project_plan.md)

## How it's built

- [System design](architecture/system_design.md), [database](architecture/database_schema_design.md),
  [schema.sql](architecture/schema.sql), [API](architecture/openapi.yaml)
- [Engineering standards](engineering_standards.md)
- [Releasing the app on Google Play](release/google-play.md)

## Decisions by topic

| Topic | Decisions |
| --- | --- |
| Money | [016 pay outside the app](architecture/adr/016-payments-outside-the-app-reports-and-reviews.md), [017 commission and Premium](architecture/adr/017-worker-commission-and-employer-premium.md), [003 quotes](architecture/adr/003-two-tier-quote-breakdown.md), [002 currencies](architecture/adr/002-cash-settlement-and-multi-currency-ledger.md) (deposits replaced by 016) |
| Trust | [011 reviews](architecture/adr/011-two-way-double-blind-reviews.md), [010 ID checks](architecture/adr/010-private-identity-documents-and-reviewed-badges.md), [005 vetting tiers](architecture/adr/005-progressive-vetting-tiers.md), [014 staff side and freezing](architecture/adr/014-admin-side-and-account-freeze.md), [018 deleting your own account](architecture/adr/018-deleting-your-own-account.md), [019 report content, block people](architecture/adr/019-report-content-and-block-people.md) |
| Code layout | [007 domain apps](architecture/adr/007-clean-architecture-with-domain-apps.md), [015 module boundaries and crews](architecture/adr/015-module-boundaries-and-crews-switched-on.md), [009 one web and mobile gateway](architecture/adr/009-single-bff-for-web-and-mobile.md), [001 technology](architecture/adr/001-core-tech-stack.md) |
| Places | [012 suburbs](architecture/adr/012-nationwide-suburbs-from-geonames.md), [013 map picker](architecture/adr/013-inDrive-style-map-location-picker.md), [004 pin and landmark](architecture/adr/004-compound-geo-grounding.md) |
| Messages | [008 chat](architecture/adr/008-realtime-chat-via-websockets-and-redis-pubsub.md), [006 WhatsApp, not started](architecture/adr/006-whatsapp-business-api-intake.md) |

## Keeping it true

- **A new decision**: write an ADR if it's hard to undo, would surprise a newcomer and had a real
  alternative. Add it to the table, and add a pointer in any ADR it replaces.
- **A new word**: add it to the glossary.
- **A finished change**: update the backlog and `FEATURES.md` in the same piece of work.
- **Now and then**: look for pages that contradict each other or the code. The code says what the app
  does; fix the page.
