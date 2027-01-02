# ADR-017: Worker commission and employer Premium

## Status
Accepted and implemented on web (`PAY-003`, migration `d4b6e1f09a52`). Mobile is `APP-006`.
Replaces "free for the worker" in `business_case.md` and ADR-002 (decision 3), and answers the
open question in ADR-016 about how Maritcho earns.

## Context
People pay each other directly (ADR-016), so a fee taken from the client at booking can't be
collected. The product owner chose the inDrive model for income too: workers pay a commission on
finished work, and employers can pay monthly for Premium.

## Decision: commission
1. **10% of the full agreed price, labour and materials**, owed when the client signs off. For a
   crew order the crew leader owes it. Staff can change the rate.
2. **The rate is fixed on the job when the worker is hired** (`commission_percent`). A later change
   never touches agreed work. Work hired before charging began, and prices agreed in ZWG, have no
   rate and are never charged.
3. **Paid after the work, not before.** There is no wallet to fill. The worker sends EcoCash to
   Maritcho's number and staff record it with its reference; a reference counts once.
4. **Owing the limit (US$20, changeable) stops new work**: offers, being hired, being matched, and
   the leader's crew being matched. Work already booked carries on. The client is told only that
   the worker isn't available, not that they owe money.
5. **If the client never paid, staff take the commission off.** They do this by hand after checking
   the report, because an automatic waiver would reward a false report.
6. **`commission_entries` can't be edited or deleted** (database trigger). A mistake is fixed with
   the opposite line.

## Decision: Premium
1. **US$10 a month**, changeable, paid the same way and switched on by staff. It doesn't renew by
   itself, and paying early adds to the end.
2. It gives four things: booking a crew, jobs first on workers' lists with a "Premium client"
   label, limiting a job to workers with a checked ID or police clearance, and a monthly spending
   report. Posting jobs and hiring one worker stay free.
3. Premium changes the order only when browsing. A search is ordered by what fits the words.

## Decision: starting
**Nothing is charged, and Premium features are open to everyone, until staff save the EcoCash
number to pay** at `/admin/billing`. Nobody can owe money with nowhere to send it. After that the
number can be changed but not removed.

## Consequences
- Collection depends on staff matching EcoCash messages to people by phone number.
- Workers and clients can agree to sign off a lower price to pay less commission. The price the
  client signed is the only one Maritcho knows.
- 10% of materials can be more than a worker earns on a job that is mostly materials.
- The mobile app doesn't show the commission before an offer yet. Workers who only use it would be
  charged without seeing the rate there, so `APP-006` should ship before charging starts.
- The unused EcoCash gateway (ADR-016) could later replace the recording by hand.
