---
name: blast-radius
description: Find what a Maritcho change could break elsewhere, and prove the fact its safety depends on. Use before merging changes to money, bookings, accounts, permissions, migrations or the API, or when asked what a change could break.
---

# Blast radius

Shortened for Maritcho from `blast-radius` in pstack, https://github.com/cursor/plugins (MIT, see LICENSE).

Listing callers isn't the job. Look for the breakage a search won't show, then run code to prove the
one or two facts the change depends on. "I read it and it looks fine" is not proof.

## Look here first

- **Mobile.** It can't be updated at the same moment as the server. Does an older app still work with
  the new answer, a new enum value or a newly required field?
- **Two requests at once.** Can both pass the same check before either saves?
- **People who changed.** Frozen, no longer a worker, left the crew, owes commission, Premium ended.
- **Work already under way.** Jobs hired under the old rules keep the old rate and price.
- **Offline web.** A cached page or a queued action can arrive late, or twice.
- **Migrations.** Existing rows, the way back down, and old code running during the deploy.
- **Privacy.** Addresses, phone numbers and ID photos: who can see them now who couldn't before?

## Hand back

- What the change does, including the part that isn't obvious.
- The fact it's safe because of, and the command and output that prove it, or the word "unproven".
- Risks: how it breaks, `file:line`, how likely, how bad.
- What you checked and cleared.
