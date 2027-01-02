"use client";

import { useState, type FormEvent } from "react";

import { toInternationalPhone } from "@/core/format/format";
import { useInviteToCrew } from "@/features/crews/hooks";

/** Invite someone the leader already knows, by phone number. */
export function InviteWorkerForm() {
  const invite = useInviteToCrew();
  const [phone, setPhone] = useState("");
  const canInvite = phone.replace(/\D/g, "").length >= 9 && !invite.isPending;

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (canInvite) {
      invite.mutate(toInternationalPhone(phone), { onSuccess: () => setPhone("") });
    }
  }

  return (
    <form className="stack" style={{ gap: 10 }} onSubmit={handleSubmit}>
      <label className="field">
        <span className="field__label">Invite a worker by phone number</span>
        <input
          className="input"
          type="tel"
          inputMode="tel"
          maxLength={20}
          placeholder="077 123 4567"
          value={phone}
          onChange={(event) => setPhone(event.target.value)}
        />
      </label>
      <p className="meta">
        They need a Maritcho worker account. They see your invitation under My work, then My crew.
      </p>
      {invite.error && (
        <p className="field-error" role="alert">
          {invite.error.message}
        </p>
      )}
      {invite.isSuccess && phone === "" && (
        <p className="meta text-emerald" role="status">
          Invitation sent. They join once they accept.
        </p>
      )}
      <button type="submit" className="btn btn--soft" disabled={!canInvite}>
        {invite.isPending ? "Inviting…" : "Invite"}
      </button>
    </form>
  );
}
