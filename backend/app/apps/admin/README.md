# Admin

## Overview
The company's side of Maritcho (ADR-014): analytics, people, and freezing accounts.
Deciding on ID papers, reported reviews and disputes lives in the `workers`, `reviews`
and `jobs` apps (`/ops/vetting`, `/ops/reviews`, `/ops/disputes`).
`OPS` only. It reads other apps' tables for reporting and writes only
`persons.frozen_at` and `account_actions`.

## Create the first admin
On the server, from `deploy/production` (use a number with no ordinary account):

```bash
docker compose --env-file ~/apps/maricho/.env exec api \
  python -m app.cli.create_admin --phone +263771234567 --name "Your Name"
```

It asks for a password (12 characters or more). Then log in on the website. Run it
again with the same number to change the password.
