"use client";

import { useState } from "react";

import type { CrewOrderDetail } from "@/core/api/schemas";
import { formatMoney } from "@/core/format/format";
import { useSignOffCrewOrder } from "@/features/crews/hooks";
import { ConfirmSheet } from "@/features/crews/shared/ConfirmSheet";

type Props = { order: CrewOrderDetail; onClose: () => void };

/** The client is happy with the work; they pay the leader themselves. */
export function SignOffCrewSheet({ order, onClose }: Props) {
  const signOff = useSignOffCrewOrder(order.id);
  const [note, setNote] = useState("");
  return (
    <ConfirmSheet
      title="Is the work done?"
      confirmLabel="Work is done"
      isPending={signOff.isPending}
      error={signOff.error}
      onClose={onClose}
      onConfirm={() =>
        signOff.mutate(note.trim() === "" ? "Work finished" : note.trim(), { onSuccess: onClose })
      }
    >
      <p>
        Pay {order.contact_name ?? "the crew leader"} {formatMoney(order.quote_amount)} directly,{" "}
        {order.currency === "ECOCASH" ? "by EcoCash" : "in cash"}.
      </p>
      <p className="meta" style={{ lineHeight: 1.5 }}>
        Only sign off once you&apos;ve checked the work. You can&apos;t undo this. If something
        isn&apos;t right, call the crew leader first.
      </p>
      <label className="field">
        <span className="field__label">What was done? (optional)</span>
        <textarea
          className="textarea"
          rows={2}
          maxLength={500}
          value={note}
          onChange={(event) => setNote(event.target.value)}
        />
      </label>
    </ConfirmSheet>
  );
}
