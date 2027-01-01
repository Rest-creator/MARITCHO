"use client";

import { useState } from "react";

import type { CrewMembership } from "@/core/api/schemas";
import { useAcceptInvitation, useLeaveCrew } from "@/features/crews/hooks";
import { ConfirmSheet } from "@/features/crews/shared/ConfirmSheet";

type Props = { membership: CrewMembership };

/** An invitation to answer, or a crew this worker has joined. */
export function MembershipCard({ membership }: Props) {
  const accept = useAcceptInvitation();
  const leave = useLeaveCrew();
  const [isLeaving, setIsLeaving] = useState(false);
  const { crew_id: crewId, is_accepted: isAccepted } = membership;
  const name = membership.crew_name ?? "A crew";
  const lead = membership.lead_name ?? "a Maritcho worker";

  return (
    <section className="card stack" style={{ gap: 10 }}>
      <div>
        <div className="label">{isAccepted ? "You're in" : "Invitation"}</div>
        <h2 style={{ fontSize: 16, fontWeight: 700 }}>{name}</h2>
        <div className="meta">Led by {lead}</div>
      </div>
      {!isAccepted && (
        <p className="meta" style={{ lineHeight: 1.5 }}>
          If you join, clients can book you as part of this crew. The leader agrees the price and
          pays you, so agree your share with them first. You can leave at any time.
        </p>
      )}
      {accept.error && (
        <p className="field-error" role="alert">
          {accept.error.message}
        </p>
      )}
      <div className="row" style={{ gap: 8 }}>
        {!isAccepted && (
          <button
            type="button"
            className="btn btn--primary grow"
            disabled={accept.isPending}
            onClick={() => accept.mutate(crewId)}
          >
            {accept.isPending ? "Joining…" : "Join"}
          </button>
        )}
        <button type="button" className="btn grow" onClick={() => setIsLeaving(true)}>
          {isAccepted ? "Leave crew" : "No thanks"}
        </button>
      </div>
      {isLeaving && (
        <ConfirmSheet
          title={isAccepted ? `Leave ${name}?` : "Say no to this invitation?"}
          confirmLabel={isAccepted ? "Leave crew" : "Say no"}
          isPending={leave.isPending}
          error={leave.error}
          onClose={() => setIsLeaving(false)}
          onConfirm={() => leave.mutate(crewId, { onSuccess: () => setIsLeaving(false) })}
        >
          <p>
            {isAccepted
              ? "If the crew is on a job now, tell the leader yourself."
              : "The leader can invite you again later."}
          </p>
        </ConfirmSheet>
      )}
    </section>
  );
}
