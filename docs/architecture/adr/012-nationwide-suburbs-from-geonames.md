# ADR 012: Nationwide Suburb Reference Data from GeoNames, Not a Live Geocoding API

## Status
Accepted and implemented (migration `f28b6c913d57`; see `docs/backlog.md` `CORE-002a`).

## Context
The `suburbs` reference table (ADR scope: `e17014832001`, CORE-002a) was seeded
with only 6 Bulawayo suburbs for the Stage One pilot. Widening coverage to the
rest of Zimbabwe was already anticipated and deliberately deferred in
`docs/backlog.md` `BACK-008` ("once Stage Two... or Stage Three... actually
lands"). That stage has now arrived.

The obvious off-the-shelf option was Google Maps Platform (Places
Autocomplete / Geocoding) for live suburb lookup. This was rejected:
- It bills per request and needs an API key/billing account, an ongoing cost
  with no equivalent today.
- It requires a network call on every keystroke, which directly conflicts
  with this project's offline-first / small-data-bundle / cheap-Android
  mandate (`AGENTS.md`, "General Architectural Rules").
- The existing suburb picker (web `LocationSheet`/`core/format/suburbs.ts`,
  mobile `SuburbsRepository`) is already built around fetch-once-cache-and
  -match-locally: a 24h `staleTime` React Query cache on web, a Dio call on
  mobile, both doing fuzzy/nearest-match entirely client-side. A live
  autocomplete API would have meant rearchitecting that, not simply widening
  a table.

## Decision
1. Source nationwide suburb/town data as a one-time, offline data-seeding
   exercise from the GeoNames `ZW.zip` populated-places dump
   (`download.geonames.org/export/dump/ZW.zip`, CC-BY 4.0), rather than a
   live geocoding dependency. ~2,100 feature-class-`P` places (`PPL`,
   `PPLX`/suburb-of-a-town, `PPLA`/provincial capital, `PPLC`/national
   capital, `PPLL`, `PPLF`) were imported.
2. Add `city` and `province` columns to `suburbs`. `province` comes directly
   from GeoNames' admin1 division; `city` is derived by nearest-neighbour
   haversine distance to the ten provincial-capital/national-capital anchors
   in the same dataset (GeoNames doesn't encode suburb→city parentage
   directly). This lets the picker group/filter ("suburbs in Harare")
   without a second data source.
3. `name` stays the table's primary key (unchanged from `e17014832001`) to
   avoid a much larger, riskier migration touching every FK reference to
   `suburbs.name` across `jobs`, `service_areas`, etc. Of ~2,100 places, 68
   names collided nationally (mostly generic rural names); each was
   disambiguated by appending `(Province)`, then `- City`, then an ordinal
   suffix only if still colliding. The 6 existing pilot rows
   (Nkulumane, Njube, Entumbane, Luveve, Hillside, Kumalo) kept their
   original hand-picked centroid coordinates untouched — only `city`/
   `province` were backfilled onto them — so distance-band matching for
   already-seeded data does not change.
4. `GET /suburbs` gets its own query-param bounds (`limit` up to 3000,
   default 3000) instead of the shared `pagination_params` (`le=200`) used
   by per-user list endpoints, so clients can still fetch the whole
   reference set in one call, as the offline-first design expects. `search`
   (name contains) and `city` (exact) filters were added for API consumers
   that do want to filter server-side.

## Consequences
- **Positive:** Nationwide coverage at zero marginal cost, no new external
  dependency, no network-per-keystroke, and no change to existing
  Bulawayo-pilot matching behaviour. Existing client code (web and mobile)
  needed only a higher fetch limit and two new nullable fields on the
  `Suburb` model — no rearchitecture.
- **Negative:** GeoNames data quality for Zimbabwe is uneven outside major
  cities — a handful of place names are duplicated with only `(Province)`
  or `- City` to distinguish them, and `province` (raw GeoNames admin1) is
  occasionally inconsistent with `city` (nearest-anchor-derived) for places
  that sit near a provincial boundary (e.g. a Bulawayo-proximate place whose
  GeoNames admin1 reads "Matabeleland South"). This is acceptable for a
  worker-matching picker (reference/display data, not a legal boundary
  record) but should not be treated as authoritative for anything that
  needs exact administrative boundaries.
- **Negative:** `name` remaining the FK target (not a surrogate id) means a
  future rename/merge of a suburb still requires updating every referencing
  row by hand; this was already true before this change and is not made
  worse by it, but widening the table makes a future surrogate-key migration
  more attractive if `BACK-008`'s PostGIS move ever happens.

## Related
- `docs/architecture/adr/004-compound-geo-grounding.md`
- `docs/backlog.md` `CORE-002a`, `BACK-008`
- `backend/migrations/versions/e17014832001_add_suburbs_reference_table_and_fk_.py`
- `backend/migrations/versions/f28b6c913d57_expand_suburbs_to_nationwide_coverage_.py`
