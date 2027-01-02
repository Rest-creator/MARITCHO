"use client";

import { Screen } from "@/components/ui/Screen";
import { ErrorState, Skeleton } from "@/components/ui/States";
import { formatMoney } from "@/core/format/format";
import { useBillingOverview, type BillingOverview } from "@/features/admin/api/billing";
import { BillingSettingsForm } from "@/features/admin/billing/BillingSettingsForm";
import { formatCount } from "@/features/admin/shared/admin-format";
import { AdminTabBar } from "@/features/admin/shared/AdminTabBar";
import { PersonLine } from "@/features/admin/shared/PersonLine";

function Totals({ data }: { data: BillingOverview }) {
  const totals: [string, string][] = [
    ["Workers owe", formatMoney(data.owed_total)],
    ["Commission paid, last 30 days", formatMoney(data.commission_paid)],
    ["Premium paid, last 30 days", formatMoney(data.premium_paid)],
    ["People with Premium now", formatCount(data.premium_people)],
  ];
  return (
    <div className="admin-stats">
      {totals.map(([label, value]) => (
        <div key={label} className="card card--compact">
          <div className="stat__label">{label}</div>
          <div className="stat__value">{value}</div>
        </div>
      ))}
    </div>
  );
}

/** Money coming in to Maritcho: who owes, what was paid, and the rates. */
export function AdminBillingScreen() {
  const overview = useBillingOverview();
  return (
    <Screen hasTabBar glow="plain">
      <div>
        <div className="eyebrow">Admin</div>
        <h1 className="title title--page">Money</h1>
      </div>
      {overview.isPending && <Skeleton height={140} count={3} />}
      {overview.isError && !overview.data && (
        <ErrorState message={overview.error.message} onRetry={() => void overview.refetch()} />
      )}
      {overview.data && (
        <>
          <Totals data={overview.data} />
          <section className="card admin-section">
            <h2 className="section-title">Workers who owe</h2>
            <p className="meta" style={{ marginBottom: 14 }}>
              When an EcoCash payment arrives, find the sender by phone number under People and
              record it on their page.
            </p>
            {overview.data.owing.length === 0 ? (
              <p className="meta">Nobody owes anything.</p>
            ) : (
              <ul className="admin-list">
                {overview.data.owing.map((worker) => (
                  <li key={worker.person_id}>
                    <PersonLine
                      id={worker.person_id}
                      name={worker.name}
                      phone={worker.phone}
                      role={`Owes ${formatMoney(worker.owed)}${
                        worker.is_blocked ? ", can't take new jobs" : ""
                      }`}
                    />
                  </li>
                ))}
              </ul>
            )}
          </section>
          <BillingSettingsForm
            key={JSON.stringify(overview.data.settings)}
            settings={overview.data.settings}
          />
        </>
      )}
      <AdminTabBar />
    </Screen>
  );
}
