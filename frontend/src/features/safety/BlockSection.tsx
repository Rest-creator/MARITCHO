"use client";

import { useBlockedPeople, useBlockPerson, useUnblockPerson } from "@/features/safety/hooks";
import { blockInput, type PersonTarget } from "@/features/safety/person-target";

type Props = {
  target: PersonTarget;
  otherName: string;
  onBlocked?: (() => void) | undefined;
};

/** Block, or take the block off again. */
export function BlockSection({ target, otherName, onBlocked }: Props) {
  const blocked = useBlockedPeople();
  const block = useBlockPerson();
  const unblock = useUnblockPerson();
  const { personId } = target;
  const isBlocked =
    personId !== undefined &&
    (blocked.data?.some((person) => person.person_id === personId) ?? false);
  const error = block.error ?? unblock.error;

  return (
    <section className="stack" style={{ gap: 8 }}>
      <p className="meta" style={{ lineHeight: 1.5 }}>
        {isBlocked
          ? `You blocked ${otherName}.`
          : `If you block ${otherName}, you can't message or hire each other, and you won't see each other's jobs or profile. We don't tell them. A job already booked carries on.`}
      </p>
      {error && (
        <p className="field-error" role="alert">
          {error.message}
        </p>
      )}
      {isBlocked ? (
        <button
          type="button"
          className="btn btn--block"
          disabled={unblock.isPending}
          onClick={() => unblock.mutate(personId)}
        >
          Unblock {otherName}
        </button>
      ) : (
        <button
          type="button"
          className="btn btn--block"
          disabled={block.isPending || (block.isSuccess && personId === undefined)}
          onClick={() => block.mutate(blockInput(target), { onSuccess: () => onBlocked?.() })}
        >
          {block.isPending ? "Blocking…" : `Block ${otherName}`}
        </button>
      )}
    </section>
  );
}
