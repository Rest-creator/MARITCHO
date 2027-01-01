"use client";

import { Icon } from "@/components/ui/Icon";
import { formatMoney } from "@/core/format/format";
import { canUsePremium, useMyBilling } from "@/features/billing/hooks";
import { PayTo } from "@/features/billing/PayTo";
import { SpendingReportCard } from "@/features/billing/SpendingReportCard";

const INCLUDED: readonly string[] = [
  "Book a whole crew for big jobs",
  "Your jobs come first on workers' lists",
  "Limit a job to workers whose ID or police clearance we've checked",
  "Download what you spent each month",
];

function endDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

/** Premium for employers: what it gives, what it costs, and how long it still runs. */
export function PremiumCard() {
  const billing = useMyBilling();
  if (billing.isError && !billing.data) {
    return (
      <p className="field-error" role="alert">
        Your Premium details didn&apos;t load. {billing.error.message}
      </p>
    );
  }
  if (!billing.data) return null;
  const { is_live, premium_price, premium_until } = billing.data;

  return (
    <>
      {is_live && (
        <section className="card stack" style={{ gap: 12 }} aria-labelledby="acc-premium">
          <div className="row row--between">
            <h2 id="acc-premium" style={{ fontSize: 15, fontWeight: 700 }}>
              Maritcho Premium
            </h2>
            <strong>{formatMoney(premium_price)} a month</strong>
          </div>
          {premium_until !== null && (
            <p className="banner banner--emerald">
              <Icon name="check" size={18} />
              You have Premium until {endDate(premium_until)}.
            </p>
          )}
          <ul className="stack" style={{ gap: 8, margin: 0, padding: 0, listStyle: "none" }}>
            {INCLUDED.map((item) => (
              <li key={item} className="row row--start" style={{ gap: 8 }}>
                <span className="text-emerald" style={{ display: "flex", paddingTop: 2 }}>
                  <Icon name="check" size={16} />
                </span>
                <span className="grow" style={{ fontSize: 14 }}>
                  {item}
                </span>
              </li>
            ))}
          </ul>
          <p className="meta" style={{ lineHeight: 1.5 }}>
            {premium_until === null
              ? "Posting jobs and hiring a worker stay free without it. To start, pay for one or more months."
              : "To keep it, pay for more months. They're added to the end, and nothing is taken from you automatically."}
          </p>
          <PayTo billing={billing.data} />
        </section>
      )}
      {canUsePremium(billing.data) && <SpendingReportCard />}
    </>
  );
}
