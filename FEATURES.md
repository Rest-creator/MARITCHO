# Web / Mobile Feature Parity Ledger

Source of truth for feature parity between `frontend/` (Next.js web) and
`mobile/` (Flutter) — check this before touching a feature, and update it in
the same session as the change, per the global "paired web/mobile" rule.
This is a status ledger, not a design doc — implementation detail lives in
`docs/` and the project's `SOFTWARE-ENGINEER` memory, not here.

**First-pass note (2026-12-01):** this file didn't exist before this
session. Every row below except "Suburb / location selection" is a
first-pass seed from folder structure and `git log`, not a verified
feature-by-feature audit — treat those as a starting point to confirm, not
settled fact, until a session actually exercises each feature on both
platforms.

| Feature | Web | Mobile | Note |
| :--- | :--- | :--- | :--- |
| Suburb / location selection | `done` | `done` | Nationwide coverage (ADR-012, `CORE-009`): both fetch the full ~2.1k-row `/suburbs` set (`limit=3000`) and match/pick client-side with the same fuzzy matcher (ported to Dart as `suburb_matching.dart`). GPS "use my location" is real (geolocator) on both platforms as of `APP-004` — previously mobile's button just selected `suburbs.first` and was a no-op bug, not a real GPS lookup. |
| Map-based location picker (ADR-013, `WEB-025`/`APP-004`) | `done` | `done` | Web: `LocationMap` (Leaflet + free OpenStreetMap tiles). Mobile: `LocationMap`/`LocationPicker` (`flutter_map` + free OpenStreetMap tiles, same reasoning). Both: picking a suggestion recenters the map (preview only); tapping the map sets the confirmed GPS pin via the nearest-suburb reverse lookup. **Gap:** web also supports dragging the placed pin to refine it; mobile doesn't (tap again to move it) — `flutter_map`'s `Marker` has no built-in drag, and a custom drag handler wasn't built this session. |
| Post a job (trade, suburb, pricing mode, photos) | `done` | `done` | Web: `PostJobScreen`/`WEB-023`. Mobile: `post_job_page.dart`/`post_job_cubit.dart`. Depth of parity (e.g. AFTER_VISIT pricing mode, photo upload) not individually re-verified this session. |
| Worker directory / browse workers | `done` | `done` | Web: `WorkersScreen`. Mobile: `workers_directory_page.dart`. |
| Worker public profile | `done` | `done` | Web: `WorkerPublicProfileScreen`. Mobile: `worker_public_profile_page.dart`. |
| Two-way double-blind reviews (ADR-011, `TRUST-002`) | `done` | `partial` | Mobile has `worker_review_client_page.dart` and a `review_panel.dart` widget under `jobs/`, not a dedicated `reviews` feature folder like web — functional parity not reverified this session; flagged rather than assumed. |
| Reviewed identity badges / vetting (ADR-010, `TRUST-001`) | `done` | `done` | Recent mobile commit ("TRUST-001/TRUST-002 review updates") suggests this landed; not independently reverified this session. |
| Evidence of works completed (`WEB-026`) | `done` | `missing` | Web: `WorkPhotosCard` (add/remove, max 10, under 1 MB) and `WorkPhotoGallery` on worker profiles. Mobile has no reference/vetting upload screen to add it to yet, and its worker profile does not show the photos. |
| Trades (all listed skills hireable, `WEB-026`) | `done` | `done` | New trades added to mobile's post-a-job and skills lists; its invalid `LANDSCAPING` value (rejected by the API) replaced by `GARDENING`. Mobile change not compiled locally (no Flutter SDK). |
| Admin side (ADR-014, `WEB-027`, `WEB-028`) | `done` | `n/a` | Staff tool for the web only. Mobile users are affected by a freeze: the API answers 401, and login shows the reason. |
| Hire a crew, lead or join a crew (ADR-015, `CREW-003`) | `done` | `missing` | Web: `features/crews` (client and worker sides). Mobile has no crew screens; the API is ready. |
| Pay each other directly, no deposit (ADR-016, `PAY-002`) | `done` | `partial` | Web asks at hiring how they will pay, Cash (USD) or EcoCash. Mobile no longer asks for a deposit but always records cash. Mobile change not compiled locally (no Flutter SDK). |
| Report a person you hired or worked for (ADR-016, `TRUST-003`) | `done` | `partial` | Web: `features/reports`, and "Reported people" for staff. Mobile (`APP-005`): on the client's job page and the worker's active job card. Not on mobile: crew jobs (no crew screens), and it doesn't show an earlier report until you send again. |
| Report a post, message or profile, and block people (ADR-019, `TRUST-006`) | `done` | `done` | Both: `features/safety`, in the chat, on a worker's profile, on an open job, and "Blocked people" on the account screen. Web also has it on an applicant's profile, a screen mobile doesn't have. |
| Client follows and signs off a job | `done` | `done` | Mobile: `job_tracking_page.dart`, opened from home for every job with a worker; it loads the job again on opening and on pull-down. |
| Job ended by staff (ADR-014, `WEB-029`) | `done` | `partial` | Web says Maritcho ended the job, to client and worker. On mobile the client is told too, but the worker's job leaves the active list with no explanation. Ending a job is staff-only, on the web. |
| Reviews for crew jobs (`CREW-004`) | `done` | `missing` | Mobile has no crew screens. |
| Worker commission and what is owed (ADR-017, `PAY-003`) | `done` | `missing` | Web: `features/billing`. Mobile shows no rate, no amount owed and no way to pay (`APP-006`); an offer that is refused shows the server's message. Finish this before charging starts. |
| Employer Premium (ADR-017, `PAY-003`) | `done` | `missing` | Web: crews, jobs first, checked workers only, spending report. Mobile jobs from Premium employers are still listed first by the API, without the label. |
| Shareable job links (`WEB-024`) | `done` | `n/a` | Public web teaser page (`/j/{id}`) with OG/Twitter cards — a web-only share surface by design; mobile shares via the system share sheet to the same public URL. |
| Onboarding flow | `done` | `missing` | Web has a dedicated `onboarding/` feature folder; mobile has none — not reverified whether mobile needs its own or reuses sign-up directly. |
| Messaging / chat (ADR-008, WebSocket + Redis pub/sub) | `done` | `done` | Both have a `messaging/` feature folder. |
| Accounts (sign up / sign in / account screen) | `done` | `done` | Both have an `accounts/` feature folder. |
| Stay signed in, sign out | `done` | `done` | Mobile opens on the saved side without a connection, warns before dropping unsent work, and goes to log in when the server refuses the session. |
| Delete your own account (ADR-018, `TRUST-005`) | `done` | `done` | Web: `/delete-account`, open to everyone (Google Play links to it). Mobile: Account, "Delete my account". |
| Terms and Privacy Policy | `done` | `done` | One text, on the website. Mobile opens it in the browser from Welcome, sign-up and Account. |

## How to update this
- Change a row's status the same session you change that feature on either
  platform. Never leave a `done`/`done` row stale once one side drifts.
- A `partial`/`missing` row needs a one-line note on what's missing — don't
  leave it blank.
- `n/a` only for something genuinely platform-exclusive (a web-only share
  surface, a capability one platform can't support), with a reason.
