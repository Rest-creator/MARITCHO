"use client";

import { useState, type FormEvent } from "react";

import { TapToLoadPhoto } from "@/components/ui/TapToLoadPhoto";
import { mediaSrc } from "@/core/media/upload";
import { formatFullDate, localToday } from "@/features/admin/shared/admin-format";
import { useDecision } from "@/features/admin/api/queue";
import type { PendingDocument } from "@/features/admin/api/schemas";
import { PersonLine } from "@/features/admin/shared/PersonLine";

type Props = { item: PendingDocument };

/** One ID or police clearance to check against the photo, then approve or send back. */
export function DocumentCard({ item }: Props) {
  const isId = item.document === "ID";
  const decision = useDecision(
    `/ops/vetting/${encodeURIComponent(item.worker_id)}/${isId ? "id" : "police-clearance"}`,
  );
  const [isRejecting, setIsRejecting] = useState(false);
  const [name, setName] = useState("");
  const [idNumber, setIdNumber] = useState("");
  const [issuedOn, setIssuedOn] = useState("");
  const [reason, setReason] = useState("");
  const src = mediaSrc(item.photo_url);

  const needsIdFirst = !isId && item.id_status !== "VERIFIED";
  const isComplete = isRejecting
    ? reason.trim().length >= 3
    : isId
      ? name.trim() !== "" && idNumber.trim() !== ""
      : issuedOn !== "" && !needsIdFirst;

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (!isComplete || decision.isPending) return;
    if (isRejecting) {
      decision.mutate({ decision: "REJECT", rejection_reason: reason.trim() });
    } else if (isId) {
      decision.mutate({
        decision: "APPROVE",
        verified_name: name.trim(),
        id_number: idNumber.trim(),
      });
    } else {
      decision.mutate({ decision: "APPROVE", issued_on: issuedOn });
    }
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <div className="row row--between">
        <h2 className="section-title">{isId ? "National ID" : "Police clearance"}</h2>
        {item.submitted_at && (
          <span className="meta">Sent {formatFullDate(item.submitted_at)}</span>
        )}
      </div>
      <PersonLine id={item.worker_id} name={item.worker_name} phone={item.worker_phone} />
      <TapToLoadPhoto url={item.photo_url} label={isId ? "ID photo" : "Certificate photo"} />
      {src !== null && (
        <a href={src} target="_blank" rel="noreferrer" className="text-link">
          Open full size
        </a>
      )}

      {isRejecting ? (
        <label className="field">
          <span className="field__label">What should they fix? They will read this.</span>
          <textarea
            className="textarea"
            rows={2}
            maxLength={255}
            placeholder="e.g. The photo is blurry. Please take it again in good light."
            value={reason}
            onChange={(event) => setReason(event.target.value)}
          />
        </label>
      ) : isId ? (
        <div className="admin-columns">
          <label className="field">
            <span className="field__label">Name exactly as on the ID</span>
            <input
              className="input"
              autoComplete="off"
              maxLength={120}
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </label>
          <label className="field">
            <span className="field__label">ID number (not kept, only checked)</span>
            <input
              className="input"
              autoComplete="off"
              maxLength={20}
              placeholder="08-2047823 Q 29"
              value={idNumber}
              onChange={(event) => setIdNumber(event.target.value)}
            />
          </label>
        </div>
      ) : needsIdFirst ? (
        <p className="meta">Approve this person&apos;s ID first, so you can match the names.</p>
      ) : (
        <>
          <p>
            The name must match their ID: <strong>{item.id_verified_name}</strong>
          </p>
          <label className="field">
            <span className="field__label">Date it was issued</span>
            <input
              className="input"
              type="date"
              max={localToday()}
              value={issuedOn}
              onChange={(event) => setIssuedOn(event.target.value)}
            />
          </label>
        </>
      )}

      {decision.isError && (
        <p className="field-error" role="alert">
          {decision.error.message}
        </p>
      )}
      <div className="btn-grid">
        <button type="button" className="btn" onClick={() => setIsRejecting(!isRejecting)}>
          {isRejecting ? "Back" : "Reject"}
        </button>
        <button
          type="submit"
          className="btn btn--primary"
          disabled={!isComplete || decision.isPending}
        >
          {decision.isPending ? "Saving…" : isRejecting ? "Send back" : "Approve"}
        </button>
      </div>
    </form>
  );
}
