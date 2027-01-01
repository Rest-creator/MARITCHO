"use client";

import { useState, type FormEvent } from "react";

import { Icon } from "@/components/ui/Icon";
import { formatLocalPhone, toInternationalPhone } from "@/core/format/format";
import type { VettingReport } from "@/features/accounts/account/worker/vetting-report";
import { useAddReference, useReferences, useWorkerVetting } from "@/features/workers/hooks";

type Props = { report: VettingReport };

/** People the worker has worked for, who can confirm it. */
export function ReferencesStep({ report }: Props) {
  const references = useReferences();
  const vetting = useWorkerVetting();
  const addReference = useAddReference();
  const [refName, setRefName] = useState("");
  const [refPhone, setRefPhone] = useState("");
  const referenceList = references.data ?? [];
  const referenceCount = Math.max(referenceList.length, vetting.data?.reference_count ?? 0);

  async function handleAddReference(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const cleanName = refName.trim();
    const cleanPhone = refPhone.trim();
    if (cleanName.length < 2 || cleanPhone.replace(/\D/g, "").length < 7) {
      report.failed(null, "Enter the reference's name and a valid phone number.");
      return;
    }
    report.clear();
    try {
      await addReference.mutateAsync({
        name: cleanName,
        phone: toInternationalPhone(cleanPhone),
      });
      setRefName("");
      setRefPhone("");
      report.done("Reference added. This counts toward your Apprentice & Journeyman vetting.");
    } catch (failure: unknown) {
      report.failed(failure, "Could not add reference.");
    }
  }

  return (
    <div className="card card--compact stack" style={{ gap: 8, background: "var(--bg-subtle)" }}>
      <div className="row row--between">
        <div className="row row--tight">
          <Icon
            name={referenceCount > 0 ? "check" : "users"}
            size={16}
            className={referenceCount > 0 ? "text-emerald" : "text-muted"}
          />
          <span style={{ fontSize: 14, fontWeight: 700 }}>
            2. Client references (Apprentice tier)
          </span>
        </div>
        <span className="meta">{referenceCount} on file</span>
      </div>
      <p className="meta meta--secondary" style={{ lineHeight: 1.45 }}>
        Add someone you&apos;ve worked for who can confirm your work. With your ID checked, 1
        reference promotes you to Apprentice.
      </p>
      {referenceList.length > 0 && (
        <div className="stack" style={{ gap: 4 }}>
          {referenceList.map((ref) => (
            <div key={ref.id} className="row row--between meta" style={{ fontSize: 12 }}>
              <strong style={{ color: "var(--text)" }}>{ref.name}</strong>
              <span>+263 {formatLocalPhone(ref.phone)}</span>
            </div>
          ))}
        </div>
      )}
      <form className="stack" style={{ gap: 8 }} onSubmit={(e) => void handleAddReference(e)}>
        <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
          <input
            className="input grow"
            placeholder="Reference name (e.g. Mai Ncube)"
            aria-label="Reference name"
            value={refName}
            maxLength={100}
            onChange={(event) => setRefName(event.target.value)}
          />
          <input
            className="input grow"
            placeholder="Phone (e.g. 077 123 4567)"
            aria-label="Reference phone"
            value={refPhone}
            maxLength={20}
            onChange={(event) => setRefPhone(event.target.value)}
          />
        </div>
        <button type="submit" className="btn btn--sm btn--soft" disabled={addReference.isPending}>
          {addReference.isPending ? "Adding…" : "Add reference"}
        </button>
      </form>
    </div>
  );
}
