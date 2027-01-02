"use client";

import { useCallback, useState } from "react";

import { formatMoney } from "@/core/format/format";
import { usePersonBilling, type PersonBilling } from "@/features/admin/api/billing";
import { useDecision } from "@/features/admin/api/queue";
import type { AdminUser } from "@/features/admin/api/schemas";
import { formatFullDate } from "@/features/admin/shared/admin-format";
import { AddPremiumSheet } from "@/features/admin/users/AddPremiumSheet";
import { RecordCommissionSheet } from "@/features/admin/users/RecordCommissionSheet";

function entryLabel(entry: PersonBilling["entries"][number]): string {
  switch (entry.kind) {
    case "CHARGE":
      return `Finished job: ${entry.percent ?? 0}% of ${formatMoney(entry.price)}`;
    case "PAYMENT":
      return "Paid";
    case "WAIVER":
      return "Taken off";
    case "CORRECTION":
      return "Added back";
  }
}

function PremiumPeriod({ period }: { period: PersonBilling["premium"][number] }) {
  const cancel = useDecision(`/ops/billing/premium/${encodeURIComponent(period.id)}/cancel`);
  const [isAsking, setIsAsking] = useState(false);
  return (
    <li>
      <div className="row row--between">
        <div className="grow">
          <div className="strong">
            {formatFullDate(period.starts_at)} to {formatFullDate(period.ends_at)}
          </div>
          <div className="meta">
            {formatMoney(period.amount)}, reference {period.reference}
          </div>
        </div>
        {period.cancelled_at !== null ? (
          <span className="badge">Cancelled</span>
        ) : (
          !isAsking && (
            <button type="button" className="btn btn--sm" onClick={() => setIsAsking(true)}>
              Cancel
            </button>
          )
        )}
      </div>
      {isAsking && period.cancelled_at === null && (
        <div className="stack" style={{ gap: 8, marginTop: 8 }}>
          <p className="meta">These days stop counting. Any money back is for you to send.</p>
          <div className="btn-grid">
            <button type="button" className="btn btn--sm" onClick={() => setIsAsking(false)}>
              Keep it
            </button>
            <button
              type="button"
              className="btn btn--sm btn--primary"
              disabled={cancel.isPending}
              onClick={() => cancel.mutate({})}
            >
              Yes, cancel
            </button>
          </div>
        </div>
      )}
      {cancel.isError && (
        <p className="field-error" role="alert">
          {cancel.error.message}
        </p>
      )}
    </li>
  );
}

type Props = { userId: string; roles: AdminUser["roles"] };

/** What one person owes or has paid Maritcho (ADR-017), and where staff record it. */
export function PersonBillingCard({ userId, roles }: Props) {
  const billing = usePersonBilling(userId);
  const [sheet, setSheet] = useState<"commission" | "premium" | null>(null);
  const close = useCallback(() => setSheet(null), []);
  if (billing.isError && !billing.data) {
    return (
      <p className="field-error" role="alert">
        What they owe didn&apos;t load. {billing.error.message}
      </p>
    );
  }
  if (!billing.data) return null;
  const { owed, is_blocked, premium_until, entries, premium } = billing.data;
  const isWorking = roles.includes("WORKER") || roles.includes("AGGREGATOR");

  return (
    <>
      {isWorking && (
        <section className="card admin-section">
          <h2 className="section-title">Commission</h2>
          <div className="row row--between">
            <div className="grow">
              <div className="strong">
                {owed > 0
                  ? `Owes ${formatMoney(owed)}`
                  : owed < 0
                    ? `${formatMoney(-owed)} paid ahead`
                    : "Owes nothing"}
              </div>
              {is_blocked && <div className="meta">Can&apos;t take new jobs until they pay</div>}
            </div>
            <button type="button" className="btn btn--sm" onClick={() => setSheet("commission")}>
              Record a payment
            </button>
          </div>
          {entries.length > 0 && (
            <ul className="admin-list" style={{ marginTop: 14 }}>
              {entries.map((entry) => (
                <li key={entry.id} className="row row--between">
                  <div className="grow">
                    <div>{entryLabel(entry)}</div>
                    <div className="meta">
                      {formatFullDate(entry.created_at)}
                      {entry.note === null ? "" : ` · ${entry.note}`}
                    </div>
                  </div>
                  <span className="strong">
                    {entry.amount < 0 ? "−" : "+"}
                    {formatMoney(Math.abs(entry.amount))}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
      {roles.includes("BUYER") && (
        <section className="card admin-section">
          <h2 className="section-title">Premium</h2>
          <div className="row row--between">
            <span className="strong grow">
              {premium_until === null ? "No Premium" : `Until ${formatFullDate(premium_until)}`}
            </span>
            <button type="button" className="btn btn--sm" onClick={() => setSheet("premium")}>
              Add Premium
            </button>
          </div>
          {premium.length > 0 && (
            <ul className="admin-list" style={{ marginTop: 14 }}>
              {premium.map((period) => (
                <PremiumPeriod key={period.id} period={period} />
              ))}
            </ul>
          )}
        </section>
      )}
      {sheet === "commission" && (
        <RecordCommissionSheet userId={userId} owed={owed} onClose={close} />
      )}
      {sheet === "premium" && <AddPremiumSheet userId={userId} onClose={close} />}
    </>
  );
}
