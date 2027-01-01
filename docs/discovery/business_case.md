# Maritcho Business Case

## Financial Modeling & Revenue Streams
Revised on 2027-01-01 (ADR-016, ADR-017). People pay each other directly and Maritcho earns in two ways:

- **Worker commission:** 10% of the full price of each finished job, paid to Maritcho afterwards. Joining and sending offers are free, and a worker is never asked to pay before earning. Owing US$20 or more stops new jobs until it is paid.
- **Employer Premium:** US$10 a month for booking crews, jobs shown first, checked workers only, and a monthly spending report. Posting jobs and hiring one worker stay free.

Staff can change all of these amounts.

**What this replaces:** the first plan charged only the buyer and kept Maritcho "entirely free for the supply side", because charging workers "selects for desperation, not skill". That needed money to pass through Maritcho, which it no longer does. The risk still stands, so watch whether good workers leave or take jobs off the app.

## Cost & Resource Constraints (Self-Hosted/Environmental)
- **User Devices:** Must support older Androids with low storage. App must be a Progressive Web App (PWA) requiring no install, accessible via a single thumb.
- **Data Usage:** Light mode by default (text first, images on request). Photos compressed on-device before sending.
- **Connectivity:** Offline-first architecture. Check-ins, photos, and quotes queue locally and send when signal returns.
- **Primary Channel:** Deep integration with WhatsApp. The full working cycle can run on WhatsApp for those who never open the PWA.
- **Languages:** isiNdebele, chiShona, and English throughout. High reliance on voice inputs and iconography for mixed reading confidence.

## Build Sequence & ROI Timelines (Phased Rollout)
Stages end when proven, not by the calendar.

### Stage One: Make one trade work in a few suburbs
- **Scope:** Web app and WhatsApp channel. Plumbing and electrical only. 2-3 suburbs. Hand-filled crew orders.
- **Move on when:** Fill rate is above 85% and buyers return at above 35%, held for eight straight weeks.

### Stage Two: Widen the city, build the crew product
- **Scope:** Remaining 4 trades (Solar, Welding, Building, Appliance repair). All of Bulawayo. Crew Hire console for organizations. Crew lead team accounts. Grades and rate bands live. Domestic and care work as recurring placements.
- **Move on when:** Three organizations order crews repeatedly, and each Quick Hire job pays for itself.

### Stage Three: Make the record valuable elsewhere
- **Scope:** A second city. Shareable verified records for outside employers. Tool finance and insurance written against worker standing. Native apps once reliable alerts justify them.
- **Proven when:** An outside party (lender, insurer, employer) acts on a Maritcho record.
