"use client";

import { useState } from "react";

import { BackButton } from "@/components/ui/BackButton";
import { Icon } from "@/components/ui/Icon";
import { Screen } from "@/components/ui/Screen";
import { ErrorState, Skeleton } from "@/components/ui/States";
import type { CrewOrderDetail } from "@/core/api/schemas";
import { CrewMatches } from "@/features/crews/client/CrewMatches";
import { SignOffCrewSheet } from "@/features/crews/client/SignOffCrewSheet";
import { crewOrderStage } from "@/features/crews/crew-helpers";
import { useCancelCrewOrder, useCrewOrder } from "@/features/crews/hooks";
import { ConfirmSheet } from "@/features/crews/shared/ConfirmSheet";
import { CrewAfterwards } from "@/features/crews/shared/CrewAfterwards";
import { CrewOrderSummary } from "@/features/crews/shared/CrewOrderSummary";
import { ReportButton } from "@/features/reports/ReportButton";

type Props = { orderId: string };

function firstName(name: string | null): string | undefined {
  return name?.trim().split(/\s+/)[0] || undefined;
}

function Progress({ order }: { order: CrewOrderDetail }) {
  const [openSheet, setOpenSheet] = useState<"cancel" | "sign-off" | null>(null);
  const cancel = useCancelCrewOrder(order.id);

  return (
    <>
      {crewOrderStage(order) === "open" && (
        <>
          {order.was_declined && (
            <p className="banner banner--amber">
              The crew you chose turned this job down. Choose another crew below.
            </p>
          )}
          <CrewMatches order={order} />
          <button type="button" className="btn btn--ghost" onClick={() => setOpenSheet("cancel")}>
            Cancel this request
          </button>
        </>
      )}
      {order.status === "BOOKED" && (
        <p className="banner banner--quiet">
          <Icon name="clock" size={18} />
          <span>
            Call {order.crew_name ?? "the crew"}&apos;s leader to plan a visit. They send the full
            price after seeing the work.
          </span>
        </p>
      )}
      {order.status === "IN_PROGRESS" && (
        <button
          type="button"
          className="btn btn--primary btn--cta"
          onClick={() => setOpenSheet("sign-off")}
        >
          The work is done
        </button>
      )}
      {openSheet === "cancel" && (
        <ConfirmSheet
          title="Cancel this request?"
          confirmLabel="Cancel request"
          isPending={cancel.isPending}
          error={cancel.error}
          onClose={() => setOpenSheet(null)}
          onConfirm={() => cancel.mutate(undefined, { onSuccess: () => setOpenSheet(null) })}
        >
          <p>No crew is booked yet, so this costs you nothing.</p>
        </ConfirmSheet>
      )}
      {openSheet === "sign-off" && (
        <SignOffCrewSheet order={order} onClose={() => setOpenSheet(null)} />
      )}
    </>
  );
}

/** One crew job for the client: choose a crew, follow the work, sign it off. */
export function ClientCrewOrderScreen({ orderId }: Props) {
  const order = useCrewOrder(orderId);
  return (
    <Screen>
      <div className="topbar">
        <BackButton fallbackHref="/employer/jobs" />
        <h1 className="title">Your crew</h1>
      </div>
      {order.isPending && <Skeleton height={180} count={2} />}
      {order.isError && !order.data && (
        <ErrorState message={order.error.message} onRetry={() => void order.refetch()} />
      )}
      {order.data && (
        <>
          <CrewOrderSummary order={order.data} contactRole="Crew leader" />
          <Progress order={order.data} />
          <CrewAfterwards order={order.data} about="worker" />
          {(order.data.declined_crews ?? []).map((crew) => (
            <ReportButton
              key={crew.lead_id}
              work={{ crewOrderId: orderId }}
              about="worker"
              personId={crew.lead_id}
              otherName={`${firstName(crew.lead_name) ?? "the leader"}, who turned it down`}
            />
          ))}
        </>
      )}
    </Screen>
  );
}
