"use client";

import { useState, type FormEvent } from "react";

import { Icon } from "@/components/ui/Icon";
import { useSession } from "@/core/session/SessionProvider";
import type { VettingReport } from "@/features/accounts/account/worker/vetting-report";
import { useVouchForWorker, useWorkerVetting } from "@/features/workers/hooks";

type Props = { canVouchForPeers: boolean; report: VettingReport };

/** Vouches from senior workers, and vouching for others once senior. */
export function VouchStep({ canVouchForPeers, report }: Props) {
  const { user } = useSession();
  const vetting = useWorkerVetting();
  const vouchForWorker = useVouchForWorker();
  const [vouchWorkerId, setVouchWorkerId] = useState("");
  const [copiedWorkerId, setCopiedWorkerId] = useState(false);
  const vouchCount = vetting.data?.vouch_count ?? 0;

  async function handleVouchSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const cleanId = vouchWorkerId.trim();
    if (cleanId === "") return;
    report.clear();
    try {
      await vouchForWorker.mutateAsync({ worker_id: cleanId });
      setVouchWorkerId("");
      report.done("Your peer vouch has been recorded.");
    } catch (failure: unknown) {
      report.failed(failure, "Could not record peer vouch.");
    }
  }

  function handleCopyWorkerId(): void {
    if (!user?.id) return;
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      void navigator.clipboard.writeText(user.id);
    }
    setCopiedWorkerId(true);
    setTimeout(() => setCopiedWorkerId(false), 2500);
  }

  return (
    <div className="card card--compact stack" style={{ gap: 8, background: "var(--bg-subtle)" }}>
      <div className="row row--between">
        <div className="row row--tight">
          <Icon
            name={vouchCount > 0 ? "shieldCheck" : "star"}
            size={16}
            className={vouchCount > 0 ? "text-emerald" : "text-muted"}
          />
          <span style={{ fontSize: 14, fontWeight: 700 }}>
            3. Peer vouches (Journeyman &amp; Expert)
          </span>
        </div>
        <span className="meta">{vouchCount} / 3 vouches</span>
      </div>
      <p className="meta meta--secondary" style={{ lineHeight: 1.45 }}>
        1 vouch from a Journeyman or Expert promotes you to Journeyman; 3 vouches promote you to
        Expert. Share your Worker ID with a senior tradesperson to get vouched.
      </p>
      {user?.id && (
        <div className="row row--between" style={{ gap: 8 }}>
          <code
            className="meta"
            style={{
              padding: "6px 10px",
              borderRadius: 8,
              background: "var(--bg-elevated)",
              fontSize: 12,
              overflow: "hidden",
              textOverflow: "ellipsis",
            }}
          >
            {user.id}
          </code>
          <button type="button" className="btn btn--sm" onClick={handleCopyWorkerId}>
            {copiedWorkerId ? "Copied" : "Copy ID"}
          </button>
        </div>
      )}

      {canVouchForPeers && (
        <form
          className="row"
          style={{ gap: 8, marginTop: 4 }}
          onSubmit={(e) => void handleVouchSubmit(e)}
        >
          <input
            className="input grow"
            placeholder="Enter fellow worker's ID to vouch for them"
            aria-label="Fellow worker ID"
            value={vouchWorkerId}
            onChange={(event) => setVouchWorkerId(event.target.value)}
          />
          <button
            type="submit"
            className="btn btn--sm btn--soft"
            disabled={vouchWorkerId.trim() === "" || vouchForWorker.isPending}
          >
            Vouch
          </button>
        </form>
      )}
    </div>
  );
}
