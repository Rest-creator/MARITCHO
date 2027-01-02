# ADR-014: Admin side and account freeze

## Status
Accepted and implemented (`WEB-027`, migration `c81f4b6d2e09`; `WEB-028`, migration `e5a92d7c4b18`; `WEB-029`, migration
`f1c7d3a85e40`).

## Context
The company could not see who signs up, who gets work or how, and had no way to
stop a bad account. Staff tools existed only as API endpoints that the web proxy
blocked (ADR-010, ADR-011).

## Decision
1. **Same web app, `/admin`.** An `OPS` account that logs in lands there. The
   page gate is only for navigation; every endpoint requires the `OPS` role.
2. **New backend app `admin`**, under `/ops`: `GET /analytics`, `GET /users`,
   `GET /users/{id}`, `POST /users/{id}/freeze`, `POST /users/{id}/unfreeze`.
   The proxy passes only `ops/analytics`, `users`, `vetting`, `reviews`,
   `disputes`, `reports`, `billing`, `jobs` and `crew-orders`; other `/ops` paths and `/admin/payment-gateways` stay blocked.
3. **A freeze is reversible and deletes nothing.** `persons.frozen_at` is set, and
   `account_actions` keeps who did it, when and why (a reason is required).
   While frozen, a person:
   - gets 401 on every request, so the apps log them out, and can't log in (403
     with an explanation, only after the right password);
   - is left out of matching and the worker directory, and can't be booked;
   - has their open jobs hidden from workers.
4. **Staff can't be frozen from the admin side**, so nobody can lock every admin out.
5. **Staff accounts are made only on the server**: `python -m app.cli.create_admin`.
   `/auth/signup` used to accept any role, including `OPS`; it now takes only
   `BUYER` and `WORKER`.
6. **Admin data is never saved on the device**, and staff decisions are never queued
   offline. ID and police photos are sent `no-store` to anyone but their owner.
7. **To do list** (`/admin/queue`): ID papers and reported reviews use the endpoints
   from ADR-010 and ADR-011. For disputes, `GET /ops/disputes` lists the ones the
   worker hasn't answered and `POST /ops/disputes/{id}/close` records what was agreed
   by phone. The outcome is always the PRD's default, a return visit: the job goes
   back to `IN_PROGRESS` and no money moves. The note is for staff only.
8. **Visits**: `activity_days` keeps one row per person per day, with that day's
   log-ins. It is written on the first signed-in request of the day. If the write
   fails, the request still succeeds.
9. **Staff can end work nobody can finish**, for example when the client is frozen and can't
   sign off: `POST /ops/jobs/{id}/close` and `POST /ops/crew-orders/{id}/close`, with a note
   only staff see. It works only while the work is under way (409 otherwise), and it is final.
   The work becomes `CANCELLED`, the worker or crew is free for new work, no commission is
   charged, and an open dispute on the job is closed with it. An ended job counts neither for
   nor against the worker's standing. Both sides can still report each other. Maritcho holds
   no money, so there is nothing to refund (ADR-016).

## How the numbers are counted
- Days are Zimbabwean days (UTC+2). Staff are left out of sign-ups.
- Job numbers follow the jobs *posted* in the period, whatever happened to them since.
- "Sent an offer first" means the hired worker had an offer on that job; otherwise
  the client picked them from the suggestions.
- "Active" means posted a job, sent an offer or wrote a message.
- "Visitors" means people who opened Maritcho signed in. Counting starts when this is
  deployed, so earlier days are left out rather than shown as zero. Staff and people
  browsing signed out are not counted.

## Consequences
- An open chat socket keeps receiving messages until it reconnects; a frozen
  person can't send any.
- Jobs already under way are not changed and the other person is not told. The
  freeze dialog warns staff about them, and staff can end them (decision 9).
- The analytics run live queries. Fine at pilot size; summarise daily if they slow down.

## Not built
- Notifying the client and worker that staff closed a dispute or ended their job; staff
  phone them. An ended job does say so when they open it.
- Two-step login and separate permission levels for staff.
- An admin side in the mobile app.
