# ADR-015: Module boundaries, and crews switched on

## Status
Accepted and implemented (`ARCH-001`, `CREW-003`, migration `b7d3f1a86c20`).

> **Partly replaced by ADR-016:** crew deposits, refunds on declining, `GET /payments/methods`
> and the "no reviews" consequence below no longer apply.

## Context
The layers of ADR-007 existed, but some files had grown to hold a whole app
(`jobs/domain/services.py`, the account screen at 1,461 lines), the `media` app had no
layers, staff and customer code sat side by side, and only habit kept them apart.
Crew hire had a backend and no screens, so nobody could use it.

## Decision: boundaries
1. **Backend: one file per job to be done.** Each app's `services` and, where large,
   `repositories` is a package split by topic (for example `jobs/domain/services/disputes.py`).
   The package re-exports its names, so imports did not change. `media` has the same three
   layers as every other app.
2. **Backend: routes are grouped by audience** in `app/api/`: `health`, `customer`, `staff`.
   Staff routes live in `ops_router.py` files in the app that owns the data, and
   `app/api/staff.py` requires the `OPS` role for all of them, on top of each route's own check.
3. **Web: dependencies point one way**, `app` (routes) to `features` to `core` and
   `components`. Routes are grouped as `(public)`, `(customer)` and `(staff)`; folders in
   brackets do not change addresses. `features/admin` has a folder per screen plus its own
   `api/`. The admin side and customer features never import each other.
4. **The web server's allow-list** is its own file, `src/server/proxy-policy.ts`, with separate
   customer and staff lists.
5. **The rules are checked, not remembered.** `backend/tests/test_architecture.py` covers layers
   and asks every staff route for a 403 as a client and as a worker. `eslint.config.mjs`
   rejects imports across the web boundaries. `proxy-policy.test.ts` fails when a route the
   apps use is not let through.

## Decision: crews
1. **Any worker can lead one crew.** They are its first member. `AGGREGATOR` accounts still can.
2. **Workers are invited and must accept** (`crew_members.accepted_at`). Only accepted members
   count when matching, because a booking commits their time.
3. **The leader can turn a booking down before pricing it.** The whole deposit is written back
   as `REFUNDED` and the client chooses another crew. USD only: no gateway can send money back
   yet, so other currencies answer 409 and staff must help.
4. **The client can cancel until a crew is booked.** After that they phone the leader.
5. **Phone numbers are shared once a crew is booked**, client and leader only, because crews
   have no chat. The booking sheet and privacy policy say so.
6. **The deposit is US$5 per worker asked for**, as nothing is priced before the site visit.
   The leader's price must be higher than the deposit.
7. **Crew actions are never queued offline.** They commit several people, so they are sent now
   or reported as not sent. Lists still open offline.
8. Staff see every crew job, with both phone numbers and any crew that turned it down, at
   `/admin/crews`, and can end one that is stuck (ADR-014).
9. **Every booking is remembered** (`crew_bookings`), also after the leader turns it down, so
   they can still be reported (ADR-016). Only the client and staff see who turned it down.

## Decision: EcoCash stays hidden until it can collect
`GET /payments/methods` lists the ways to pay that work. EcoCash appears only when it is
configured and out of sandbox mode, and the web app offers only what is listed. Before turning
it on: check the gateway against EcoCash's real merchant API (ours is written from a guess at
it) and encrypt the stored API key.

## Consequences
- A new staff screen needs a backend `ops_router`, an entry in the staff allow-list, and a
  folder in `features/admin`.
- Crews have no concern or redo steps after work starts, no reviews, and no split of the pay
  between members: the client pays the leader, who pays the crew.
- Mobile has no crew screens yet (`FEATURES.md`).
