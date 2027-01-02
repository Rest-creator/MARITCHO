"use client";

import { useState } from "react";

import { Avatar } from "@/components/ui/Avatar";
import type { Crew } from "@/core/api/schemas";
import { useSession } from "@/core/session/SessionProvider";
import { useRemoveFromCrew } from "@/features/crews/hooks";
import { ConfirmSheet } from "@/features/crews/shared/ConfirmSheet";
import { InviteWorkerForm } from "@/features/crews/worker/InviteWorkerForm";

type Props = { crew: Crew };

/** The crew this worker leads: who is in it, who is invited, and inviting more. */
export function OwnCrewCard({ crew }: Props) {
  const { user } = useSession();
  const remove = useRemoveFromCrew();
  const [leaving, setLeaving] = useState<Crew["members"][number] | null>(null);
  const joined = crew.members.filter((member) => member.is_accepted).length;

  function closeSheet(): void {
    remove.reset();
    setLeaving(null);
  }

  return (
    <section className="card stack">
      <div>
        <div className="label">You lead</div>
        <h2 style={{ fontSize: 18, fontWeight: 700 }}>{crew.name ?? "Your crew"}</h2>
        <div className="meta">{joined === 1 ? "1 worker" : `${joined} workers`} in the crew</div>
      </div>
      <ul className="stack" style={{ gap: 8, listStyle: "none", margin: 0, padding: 0 }}>
        {crew.members.map((member) => {
          const isMe = member.worker_id === user?.id;
          const name = member.display_name ?? "No name yet";
          return (
            <li key={member.worker_id} className="list-row">
              <Avatar name={name} seed={member.worker_id} />
              <div className="grow">
                <div className="strong">{isMe ? `${name} (you)` : name}</div>
                {!member.is_accepted && <div className="meta">Invited, not joined yet</div>}
              </div>
              {!isMe && (
                <button
                  type="button"
                  className="text-link"
                  aria-label={`Remove ${name}`}
                  onClick={() => setLeaving(member)}
                >
                  Remove
                </button>
              )}
            </li>
          );
        })}
      </ul>
      <InviteWorkerForm />
      <p className="meta" style={{ lineHeight: 1.5 }}>
        Clients are shown your crew when enough of you have the skill they need, cover their area
        and aren&apos;t on another job. Each worker keeps their own skills and areas up to date in
        My profile.
      </p>
      {leaving && (
        <ConfirmSheet
          title={`Remove ${leaving.display_name ?? "this worker"}?`}
          confirmLabel="Remove from crew"
          isPending={remove.isPending}
          error={remove.error}
          onClose={closeSheet}
          onConfirm={() => remove.mutate(leaving.worker_id, { onSuccess: closeSheet })}
        >
          <p>They stop counting as part of your crew. You can invite them again.</p>
        </ConfirmSheet>
      )}
    </section>
  );
}
