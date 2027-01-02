# ADR-016: Payments outside the app, conduct enforced by reports and reviews

## Status
Accepted and implemented (`PAY-002`, `TRUST-003`, `CREW-004`, migration `c8e4a2b97d31`).
Replaces the collected deposit and fee in ADR-002 (decisions 2 and 4) and the crew deposit and
"EcoCash stays hidden" decisions in ADR-015.

## Context
The app showed deposits being held, returned and released, but no money ever moved: the EcoCash
gateway was written from a guess at its API and never connected. People were told their money was
protected when it was not. The product owner chose the inDrive model: people pay each other
directly, and the app keeps them honest with reports and reviews.

## Decision: money
1. **Client and worker (or crew leader) pay each other directly.** Maritcho holds, collects and
   releases nothing, and every screen and the terms say so.
2. **Booking asks for no deposit.** `deposit_amount` is still accepted, because older phones send
   it, and ignored. `currency` records how they agreed to pay (`USD` cash or `ECOCASH`).
3. **The ledger tables stay as a record of the agreed price.** The price writes
   `BALANCE_COMMITTED` in full and sign-off writes `RELEASED`. Nothing writes `DEPOSIT_HELD` or
   `REFUNDED` any more; old rows stay, because the table is immutable.
4. **The EcoCash gateway code stays but nothing calls it.**

## Decision: reports
1. **Either party can report the other** from the moment of hire, on a job or a crew order. Anyone
   else gets a 404. The reasons are a short list to tap; words are needed only for "something else".
2. **One open report per person reported, per piece of work.** A second one answers 409. An
   order can have had several leaders: `about` names one, otherwise it is the latest. A leader
   who turned the order down can still be reported, and can still report the client.
3. **The reported person is not told**, and the reporter learns only whether staff are finished.
   Telling people would put the weaker party, usually the worker, at risk.
4. **A report does nothing by itself.** Staff phone both people, then mark it true or not
   confirmed, with a note. Freezing an account stays a separate, deliberate step (ADR-014).
   Automatic penalties would let one person ruin another with a tap.
5. Staff see open reports oldest first, and every report about a person on that person's page.

## Decision: reviews
Crew orders get the same double-blind, two-way reviews as jobs (ADR-011). A review belongs to
exactly one job or crew order. The client's review of a crew counts towards its leader's rating.

## Consequences
- **Maritcho has no way to collect a fee at booking.** ADR-017 answers this: workers pay a
  commission after finished jobs, and employers can pay for Premium.
- Nothing protects a client who pays upfront or a worker who is not paid, beyond the other
  person's reputation and account. The app advises paying when the work is done.
- Reports are only as good as how quickly staff answer them.
- Crew members cannot report their own leader yet. Mobile has no report screen and no crew screens.
