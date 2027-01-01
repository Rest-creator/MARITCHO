"use client";

import { useState } from "react";

import { Icon } from "@/components/ui/Icon";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/States";
import type { CrewMatch, CrewOrderDetail } from "@/core/api/schemas";
import { distanceBandLabel, formatKm } from "@/core/format/format";
import { tradeLabel } from "@/core/format/trades";
import { canUsePremium, useMyBilling } from "@/features/billing/hooks";
import { PremiumNotice } from "@/features/billing/PremiumNotice";
import { BookCrewSheet } from "@/features/crews/client/BookCrewSheet";
import { useCrewMatches } from "@/features/crews/hooks";

type Props = { order: CrewOrderDetail };

/** Up to three crews with enough free workers of the right trade nearby. */
export function CrewMatches({ order }: Props) {
  const matches = useCrewMatches(order.id);
  const billing = useMyBilling();
  const [chosen, setChosen] = useState<CrewMatch | null>(null);

  if (matches.isPending) return <Skeleton height={110} count={2} />;
  if (matches.isError && !matches.data) {
    return <ErrorState message={matches.error.message} onRetry={() => void matches.refetch()} />;
  }
  if (!matches.data || matches.data.length === 0) {
    return (
      <EmptyState title="No crew is free for this yet" icon="users">
        We keep your request and check for crews each time you open this page. You could also ask
        for fewer workers.
      </EmptyState>
    );
  }
  return (
    <section className="stack">
      <h2 className="section-title">Crews that can do this</h2>
      <PremiumNotice>Booking a crew is part of Premium.</PremiumNotice>
      {matches.data.map((crew) => (
        <div key={crew.crew_id} className="card stack" style={{ gap: 10 }}>
          <div className="row">
            <div className="icon-tile icon-tile--sm icon-tile--emerald">
              <Icon name="users" />
            </div>
            <div className="grow">
              <div style={{ fontSize: 15, fontWeight: 700 }}>{crew.crew_name ?? "Crew"}</div>
              <div className="meta">
                {crew.qualifying_members} free for {tradeLabel(order.trade)}, {crew.total_members}{" "}
                in the crew
              </div>
              <div className="meta">
                {distanceBandLabel(crew.distance_band)}
                {crew.distance_band === "SAME_SUBURB" ? "" : ` · ${formatKm(crew.distance_km)}`}
              </div>
            </div>
          </div>
          <button
            type="button"
            className="btn btn--primary"
            disabled={!canUsePremium(billing.data)}
            onClick={() => setChosen(crew)}
          >
            Choose this crew
          </button>
        </div>
      ))}
      {chosen && <BookCrewSheet order={order} crew={chosen} onClose={() => setChosen(null)} />}
    </section>
  );
}
