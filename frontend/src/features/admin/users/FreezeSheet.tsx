"use client";

import { useState, type FormEvent } from "react";

import { Sheet } from "@/components/ui/Sheet";
import { plural } from "@/features/admin/shared/admin-format";
import type { AdminUserDetail } from "@/features/admin/api/schemas";
import { useSetFrozen } from "@/features/admin/api/users";

type Props = { user: AdminUserDetail; onClose: () => void };

/** Confirms a freeze or unfreeze and asks why; the reason stays on the account's history. */
export function FreezeSheet({ user, onClose }: Props) {
  const isFrozen = user.summary.frozen_at !== null;
  const setFrozen = useSetFrozen(user.summary.id);
  const [reason, setReason] = useState("");
  const canSend = reason.trim().length >= 3 && !setFrozen.isPending;

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (!canSend) return;
    setFrozen.mutate({ freeze: !isFrozen, reason: reason.trim() }, { onSuccess: onClose });
  }

  return (
    <Sheet
      title={isFrozen ? "Unfreeze this account?" : "Freeze this account?"}
      isOpen
      isFitContent
      onClose={onClose}
    >
      <form className="stack" style={{ gap: 14 }} onSubmit={handleSubmit}>
        <p>
          {isFrozen
            ? "They can log in again, and clients and workers can find them again."
            : "They are logged out and can't log back in. Workers stop seeing their open jobs, and clients can't find or hire them. Nothing is deleted, and you can undo it."}
        </p>
        {!isFrozen && user.active_jobs > 0 && (
          <p className="banner banner--danger">
            They have {plural(user.active_jobs, "job")} under way. The other person won&apos;t be
            told, so contact them yourself. If a job can&apos;t be finished, end it under Latest
            jobs or on the Crews page, so the worker can take new work.
          </p>
        )}
        <label className="field">
          <span className="field__label">Why? Only staff see this.</span>
          <textarea
            className="textarea"
            rows={3}
            maxLength={500}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
          />
        </label>
        {setFrozen.isError && (
          <p className="field-error" role="alert">
            {setFrozen.error.message}
          </p>
        )}
        <button type="submit" className="btn btn--primary btn--block" disabled={!canSend}>
          {setFrozen.isPending ? "Saving…" : isFrozen ? "Unfreeze account" : "Freeze account"}
        </button>
      </form>
    </Sheet>
  );
}
