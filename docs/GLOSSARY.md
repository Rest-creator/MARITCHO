# Maritcho glossary

One word for each idea, for code, docs and screens. Definitions only: how things work is in the
[docs index](index.md).

## People

**Client**: A person who posts a **Job** or **Crew order** and pays for it. In code: `BUYER`, `buyer_id`.
_Avoid_: customer. "Employer" is used only for **Premium**.

**Worker**: A person who does the work. In code: `WORKER`. One person can be both client and worker.
_Avoid_: provider, tradesperson, artisan.

**Staff**: A person who runs Maritcho at `/admin`. In code: `OPS`.
_Avoid_: admin user, operator.

**Crew**: Workers who take work together, with one **Crew leader** who speaks and is charged for it.
_Avoid_: team, gang.

## Work

**Job**: Work for one **Worker**.
_Avoid_: task, gig, request.

**Crew order**: Work for a **Crew**.
_Avoid_: crew job, in code.

**Offer**: A **Worker**'s price and availability for a **Job** that's still open.
_Avoid_: bid, application.

**Hire**: The **Client** chooses a **Worker** or **Crew**. In code: `book`, `BOOKED`.

**Quote**: The full price, labour and materials, given by the hired **Worker**.
_Avoid_: estimate, invoice.

**Sign-off**: The **Client** confirms the work is finished. In code: `complete`, `COMPLETED`.

## Trust

**Problem**: A disagreement about the work on one **Job**. In code: `dispute`.

**Report**: One person telling **Staff** about the other's conduct, such as not paying.
_Avoid_: complaint, dispute.

**Review**: What each side says about the other after **Sign-off**, hidden until both are in or time is up.

**Check**: An ID or police clearance that **Staff** have approved.
_Avoid_: verification, badge, when you mean the approval itself.

**Freeze**: **Staff** stop an account from being used. It can be undone.
_Avoid_: ban, delete, suspend.

## Money

**Commission**: The share of a **Quote** that a **Worker** owes Maritcho after **Sign-off**.
_Avoid_: fee, deduction. Nothing is taken from what the client pays.

**Premium**: The monthly plan an employer pays Maritcho for.
_Avoid_: subscription, pro.

**Deposit**, **held**, **released**, **escrow**: Not used. Clients and workers pay each other directly.
