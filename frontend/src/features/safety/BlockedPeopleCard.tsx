"use client";

import type { BlockedPerson } from "@/core/api/schemas";
import { tradeLabel } from "@/core/format/trades";
import { useBlockedPeople, useUnblockPerson } from "@/features/safety/hooks";

function personLabel(person: BlockedPerson): string {
  if (person.name !== null) return person.name;
  return person.job_trade !== null && person.job_suburb !== null
    ? `Client, ${tradeLabel(person.job_trade).toLowerCase()} job in ${person.job_suburb}`
    : "Someone without a public name";
}

/** Whom you blocked, and the way to undo it. */
export function BlockedPeopleCard() {
  const blocked = useBlockedPeople();
  const unblock = useUnblockPerson();
  const people = blocked.data ?? [];
  return (
    <section className="card stack" style={{ gap: 10 }} aria-labelledby="acc-blocked-title">
      <h2 id="acc-blocked-title" style={{ fontSize: 15, fontWeight: 700 }}>
        Blocked people
      </h2>
      {blocked.isError && blocked.data === undefined ? (
        <p className="field-error" role="alert">
          {blocked.error.message}
        </p>
      ) : (
        blocked.isSuccess &&
        people.length === 0 && (
          <p className="meta meta--secondary">You haven&apos;t blocked anyone.</p>
        )
      )}
      {people.map((person) => (
        <div key={person.person_id} className="row row--between">
          <span className="truncate">{personLabel(person)}</span>
          <button
            type="button"
            className="btn btn--sm"
            aria-label={`Unblock ${personLabel(person)}`}
            disabled={unblock.isPending}
            onClick={() => unblock.mutate(person.person_id)}
          >
            Unblock
          </button>
        </div>
      ))}
      {unblock.error && (
        <p className="field-error" role="alert">
          {unblock.error.message}
        </p>
      )}
    </section>
  );
}
