# ADR-019: Report what someone wrote, and block people

## Status
Accepted and implemented (`TRUST-006`, `APP-005`, migration `a7d2e9c41b60`). Adds to ADR-016, which
is unchanged.

## Context
People write job posts, chat messages and profiles, and show photos. Google Play requires an app
with content like that to let anyone report it and block the person, inside the app. ADR-016
reports start only once someone is hired, and there was no way to keep a person away.

## Decision: blocking
1. **A block works both ways.** Neither can message, offer to, book or invite the other, and
   neither sees the other in open jobs, job search, matches, crews or the workers list.
2. **Nobody is told.** Refusals say the same to both, and never the word "blocked". The list of
   blocked people shows only your own blocks.
3. **Work already booked carries on.** It can still be priced, signed off, disputed and reported;
   only messages stop. Otherwise a block would be a way out of a job or a payment.
4. **A client is blocked through their job.** An open job never shows who posted it, so
   `POST /blocks` takes `job_id`, and the list shows the trade and suburb instead of a name.
   Otherwise blocking would be a way to learn names.
5. **Staff can't be blocked.** Trying answers 404, like an unknown person.
6. **A blocked worker's own page still opens by its link**, as not available. This is what a
   frozen account does too.

## Decision: reports about content
1. **Same table, same staff queue.** `person_reports.kind` is `WORK` (ADR-016) or `CONTENT`. For
   `CONTENT` the job is optional. A second table would give staff two queues to watch.
2. **Anyone signed in can send one**, with a reason: offensive, scam, unsafe or something else.
3. **One open content report per reporter and person.** It doesn't stop a report about the work.

## How it is built
`app/apps/blocks` owns the table and answers `BlockPort.blocked_with(person)`. Every place that
hides a frozen account from someone asks it as well. A new list of people or jobs must ask too.

## Consequences
- Deleting an account removes its blocks, in both directions (ADR-018).
- While a job is open its bidders share one chat with the client. Someone the client blocks leaves
  that chat. Two bidders who block each other still see each other's messages there.
- On a client's open job, sending is refused only when everyone who could read it is blocked.
- An offer sent before the block stays in the worker's own list, but the client no longer sees it.
- Crews already formed stay together; a blocked member is not counted for that client's order.
- Going back to the earlier migration deletes content reports, which the old table can't hold.
