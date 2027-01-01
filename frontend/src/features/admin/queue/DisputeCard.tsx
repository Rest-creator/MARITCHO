"use client";

import { useState, type FormEvent } from "react";

import { formatMoney } from "@/core/format/format";
import { tradeLabel } from "@/core/format/trades";
import { formatFullDate } from "@/features/admin/shared/admin-format";
import { useDecision } from "@/features/admin/api/queue";
import type { OpenDispute } from "@/features/admin/api/schemas";
import { PersonLine } from "@/features/admin/shared/PersonLine";

type Props = { item: OpenDispute };

/** One dispute the worker hasn't answered: phone both people, then record what was agreed. */
export function DisputeCard({ item }: Props) {
  const decision = useDecision(`/ops/disputes/${encodeURIComponent(item.id)}/close`);
  const [note, setNote] = useState("");
  const canSend = note.trim().length >= 3 && !decision.isPending;

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (canSend) decision.mutate({ note: note.trim() });
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <div className="row row--between">
        <h2 className="section-title">
          {tradeLabel(item.trade)} in {item.suburb}
        </h2>
        {item.created_at && <span className="meta">Raised {formatFullDate(item.created_at)}</span>}
      </div>
      <p>{item.reason}</p>
      {item.quote_amount !== null && item.currency !== null && (
        <p className="meta">Agreed price {formatMoney(item.quote_amount, item.currency)}</p>
      )}
      <PersonLine
        role="Client"
        id={item.client_id}
        name={item.client_name}
        phone={item.client_phone}
      />
      <PersonLine
        role="Worker"
        id={item.worker_id}
        name={item.worker_name}
        phone={item.worker_phone}
      />
      <p className="meta">
        Call both people first. Closing this puts the job back in progress so the worker can return
        and fix it. The client still signs off at the end.
      </p>
      <label className="field">
        <span className="field__label">What was agreed? Only staff see this.</span>
        <textarea
          className="textarea"
          rows={2}
          maxLength={500}
          value={note}
          onChange={(event) => setNote(event.target.value)}
        />
      </label>
      {decision.isError && (
        <p className="field-error" role="alert">
          {decision.error.message}
        </p>
      )}
      <button type="submit" className="btn btn--primary" disabled={!canSend}>
        {decision.isPending ? "Saving…" : "Close dispute, worker returns"}
      </button>
    </form>
  );
}
