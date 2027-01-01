"use client";

import { useState } from "react";

import type { CommissionEntry } from "@/core/api/schemas";
import { formatMoney, formatShortDate } from "@/core/format/format";
import { useMyBilling, useMyCommission } from "@/features/billing/hooks";
import { PayTo } from "@/features/billing/PayTo";

function entryLabel({ kind, percent, price }: CommissionEntry): string {
  switch (kind) {
    case "CHARGE":
      return `Finished job: ${percent ?? 0}% of ${formatMoney(price)}`;
    case "PAYMENT":
      return "You paid";
    case "WAIVER":
      return "Taken off by Maritcho";
    case "CORRECTION":
      return "Added by Maritcho to fix a mistake";
  }
}

function Entries() {
  const entries = useMyCommission(true);
  if (entries.isError && !entries.data) {
    return (
      <p className="field-error" role="alert">
        {entries.error.message}
      </p>
    );
  }
  if (!entries.data) return <p className="meta">Loading…</p>;
  if (entries.data.length === 0) return <p className="meta">Nothing yet.</p>;
  return (
    <ul className="admin-list">
      {entries.data.map((entry) => (
        <li key={entry.id} className="row row--between">
          <div className="grow">
            <div>{entryLabel(entry)}</div>
            <div className="meta">{formatShortDate(entry.created_at)}</div>
          </div>
          <span className="strong">
            {entry.amount < 0 ? "−" : "+"}
            {formatMoney(Math.abs(entry.amount))}
          </span>
        </li>
      ))}
    </ul>
  );
}

/** What the worker owes Maritcho, how to pay it, and where each amount came from. */
export function CommissionCard() {
  const billing = useMyBilling();
  const [isListOpen, setIsListOpen] = useState(false);
  if (billing.isError && !billing.data) {
    return (
      <p className="field-error" role="alert">
        Your commission didn&apos;t load. {billing.error.message}
      </p>
    );
  }
  if (!billing.data?.is_live) return null;
  const { owed, owing_limit, commission_percent, is_blocked } = billing.data;

  return (
    <section className="card stack" style={{ gap: 12 }} aria-labelledby="acc-commission">
      <div className="row row--between">
        <h2 id="acc-commission" style={{ fontSize: 15, fontWeight: 700 }}>
          Maritcho commission
        </h2>
        <strong>
          {owed > 0
            ? `You owe ${formatMoney(owed)}`
            : owed < 0
              ? `${formatMoney(-owed)} paid ahead`
              : "Nothing to pay"}
        </strong>
      </div>
      {is_blocked && (
        <p className="banner banner--amber">
          Pay what you owe to take new jobs. Jobs you already have carry on as normal.
        </p>
      )}
      <p className="meta" style={{ lineHeight: 1.5 }}>
        You pay Maritcho {commission_percent}% of the full price of each finished job, including
        materials. If you owe {formatMoney(owing_limit)} or more, you can&apos;t take new jobs until
        you pay.
      </p>
      <p className="meta" style={{ lineHeight: 1.5 }}>
        Client didn&apos;t pay you? Report them from the finished job. Once we&apos;ve checked, we
        take the commission for that job off.
      </p>
      {owed > 0 && <PayTo billing={billing.data} />}
      <button
        type="button"
        className="btn btn--soft btn--sm"
        aria-expanded={isListOpen}
        onClick={() => setIsListOpen(!isListOpen)}
      >
        {isListOpen ? "Hide charges and payments" : "See charges and payments"}
      </button>
      {isListOpen && <Entries />}
    </section>
  );
}
