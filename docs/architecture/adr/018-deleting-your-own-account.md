# ADR-018: Deleting your own account

## Status
Accepted and implemented (`TRUST-005`, migration `a6e2c94b7d13`).

## Context
Google Play requires that people can delete their account in the app and on a public web page.
Jobs, reviews and commission belong to two sides, so removing one person's rows would take work
history and ratings from the other. Work records and money lines can't be changed in the database.

## Decision
1. **`POST /users/me/delete` with the password.** It happens at once and can't be undone. The app
   has it under Account; the website at `/delete-account`, which anyone can read without logging in.
2. **The person is erased, the row stays.** Name becomes "Former member"; phone, password,
   emergency contact, suburb, ID and police clearance, uploaded files, messages, skills, service
   areas, references, crew memberships, visits, and the address and description of their jobs are
   erased. Finished jobs, reviews, work records, reports and commission lines stay.
3. **Not while work is under way** (409), on either side, crews included. Jobs they posted that
   nobody was hired for are cancelled, and their offers on open jobs are removed.
4. **A deleted account is also frozen** (`frozen_at` and `deleted_at`), so every rule that hides a
   frozen account hides this one. Staff can't unfreeze it, and it isn't counted or listed.
5. **Leaving doesn't escape a report.** If a report about them is open, their name and number are
   kept on that report until staff close it. The privacy policy says so.
6. **The number is free again.** A session from before the new account existed is refused, so the
   old phone can't open the new account.
7. Staff accounts can't be deleted this way.

## Considered
- **Deleting the rows:** loses the other person's history, and the database refuses it for work
  records and commission.
- **Only freezing:** the personal data would stay, which isn't deletion.
- **Refusing while commission is owed:** not done. Nothing is charged yet. Someone could delete and
  sign up again to drop a debt, so decide this before charging starts (ADR-017).

## Consequences
- A new column or table that holds something personal must be added to
  `accounts/infrastructure/eraser.py`. `test_nothing_personal_is_left_and_shared_work_stays` reads
  every table, but only finds what its example person has filled in.
- A work record can still hold a link to a photo that is gone; it opens nothing.
- Database backups made earlier still contain the person until they are replaced.
