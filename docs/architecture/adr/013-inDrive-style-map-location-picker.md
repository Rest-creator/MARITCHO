# ADR 013: inDrive-Style Map Location Picker on Free OpenStreetMap Tiles

## Status
Accepted and implemented on both platforms: web
(`frontend/src/features/jobs/LocationMap.tsx`) and mobile
(`mobile/lib/features/suburbs/presentation/widgets/location_map.dart`,
`APP-004`, added in a same-day follow-up session).

## Context
User request: an inDrive-style "Where is the job?" experience — type a
location, see suggestions appear below as you type, tap one and see it
placed on a map, with the ability to drag the pin for precision. The
obvious literal reading ("like inDrive") is Google Maps Platform (Maps SDK +
Places Autocomplete), which is what inDrive itself uses.

This repeats the exact trade-off already decided in ADR-012 (nationwide
suburb data sourced from GeoNames instead of a live geocoding API): Google
Maps needs a Google Cloud project, billing enabled, and a secured API key
per platform, with cost scaling per map load and per autocomplete request —
in direct tension with this project's offline-first / small-data-bundle
mandate (`AGENTS.md`). The user was asked explicitly (free OpenStreetMap
tiles vs. Google Maps) and chose free OpenStreetMap tiles.

## Decision
1. Build the map on `leaflet` + `react-leaflet` (MIT-licensed, no API key)
   rendering OpenStreetMap's standard tile server
   (`https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png`, with the required
   `© OpenStreetMap contributors` attribution). No billing account, no
   usage cap to manage.
2. The suggestion list below the search box is **not** a new feature — it
   reuses the suburb combobox (`LocationSheet`'s existing dropdown,
   `matchSuburbs`/`suburbMatchScore` client-side fuzzy matching over the
   ~2,100-row nationwide suburb list from ADR-012). What's new is that
   tapping a suggestion now also recenters the map toward that suburb's
   centroid (`previewCenter` prop on `LocationMap`) — a view hint, not a
   confirmed location.
3. Kept a hard distinction between "preview center" (where the map is
   looking) and "confirmed pin" (`JobLocation.latitude`/`longitude`,
   `hasGpsPin`): only an explicit GPS fix, map tap, or marker drag sets a
   confirmed pin. Picking a suburb from the list alone does not — it only
   recenters the view. This preserves the existing, already-tested
   semantics from ADR-004 (GPS pin is a distinct, more-precise concept than
   a suburb centroid) rather than quietly making every suburb pick claim
   false precision.
4. Tapping the map or dragging the marker calls the same `findNearestSuburb`
   reverse-lookup already used by "Use my current location," keeping one
   code path for "a coordinate became a confirmed pin" regardless of
   source (GPS, tap, or drag).
5. The map is lazy-loaded client-side only (`next/dynamic(..., { ssr: false
   })`) since Leaflet touches `window` at import time and would break
   server-side rendering otherwise.

## Consequences
- **Positive:** No new cost center, no API key/secret to manage per
  environment, consistent with ADR-012's reasoning. Reuses the existing
  nationwide suburb dataset and matching logic rather than introducing a
  second "search" implementation.
- **Negative:** OpenStreetMap's standard tile server is a shared, rate-
  limited public resource (its usage policy expects light/moderate traffic,
  not heavy commercial load) — if MARITCHO's map usage grows significantly,
  this should move to a paid-but-still-OSM-based tile provider
  (e.g. MapTiler, Stadia Maps, or self-hosted tiles) rather than silently
  overloading the public server. Not done preemptively, matching this
  project's general "don't build for a stage you're not at yet" pattern
  (see `BACK-007`, `BACK-008`).
- **Negative — scope boundary, now narrowed:** the mobile (Flutter)
  equivalent (`APP-004`) uses `flutter_map` + `latlong2` (the Flutter
  analogue of Leaflet, same "free OSM tiles" reasoning), with `geolocator`
  for real GPS. One deliberate gap remains: web supports dragging the
  placed pin to refine it, mobile doesn't (`flutter_map`'s `Marker` has no
  built-in drag) — tap again to move it instead. Tracked in `FEATURES.md`,
  not silently left to look like full parity.
- **Bugs found and fixed along the way (mobile):** both `PostJobPage`'s
  "Use current" and `WorkerSkillsPage`'s "Use my location" buttons were
  non-functional — they just selected `suburbs.first.name` regardless of
  actual device location, never touching GPS at all. Replaced with real
  `geolocator` calls. Also: `createJob`/`PostJobCubit.submit` never passed
  `latitude`/`longitude` to the backend at all on mobile (web already did,
  per ADR-004) — added, so the new map pin is actually persisted.
- **Environment note:** development sandbox hit a pre-existing root-owned
  `node_modules/@img` and `node_modules/@types` from an earlier `npm
  install` run as root, blocking a normal `npm install` for the new
  dependencies (`leaflet`, `react-leaflet`, `@react-leaflet/core`,
  `@types/leaflet`) in this session. Worked around by manually extracting
  the published tarballs (`npm pack` + `tar`) directly into `node_modules`
  to validate the feature (build, typecheck, lint, and test suite all
  passed), with `package.json` updated normally. `package-lock.json` was
  **not** regenerated by this workaround — a real `npm install` is still
  needed once `node_modules` ownership is fixed, to reconcile the lockfile
  properly.

## Related
- `docs/architecture/adr/012-nationwide-suburbs-from-geonames.md`
- `docs/architecture/adr/004-compound-geo-grounding.md`
- `frontend/src/features/jobs/LocationMap.tsx`,
  `frontend/src/features/jobs/LocationSheet.tsx`
- `mobile/lib/features/suburbs/domain/suburb_matching.dart`,
  `mobile/lib/features/suburbs/presentation/widgets/{location_map,location_picker,suburb_search_field}.dart`
- `FEATURES.md` (remaining drag-to-refine gap on mobile flagged)
