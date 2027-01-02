"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { BackButton } from "@/components/ui/BackButton";
import { Icon } from "@/components/ui/Icon";
import { Screen } from "@/components/ui/Screen";
import { ErrorState, Skeleton } from "@/components/ui/States";
import { useCrewOrder, useDeclineCrewOrder } from "@/features/crews/hooks";
import { ConfirmSheet } from "@/features/crews/shared/ConfirmSheet";
import { CrewAfterwards } from "@/features/crews/shared/CrewAfterwards";
import { CrewOrderSummary } from "@/features/crews/shared/CrewOrderSummary";
import { CrewPriceForm } from "@/features/crews/worker/CrewPriceForm";

type Props = { orderId: string };

/** A job booked with this worker's crew: call the client, price it, or turn it down. */
export function LeadCrewOrderScreen({ orderId }: Props) {
  const router = useRouter();
  const order = useCrewOrder(orderId);
  const decline = useDeclineCrewOrder(orderId);
  const [isDeclining, setIsDeclining] = useState(false);

  return (
    <Screen glow="worker">
      <div className="topbar">
        <BackButton fallbackHref="/worker/crew" />
        <h1 className="title">Crew job</h1>
      </div>
      {order.isPending && <Skeleton height={180} count={2} />}
      {order.isError && !order.data && (
        <ErrorState message={order.error.message} onRetry={() => void order.refetch()} />
      )}
      {order.data && <CrewOrderSummary order={order.data} contactRole="Client" />}
      {order.data?.status === "BOOKED" && (
        <>
          <CrewPriceForm orderId={orderId} commissionPercent={order.data.commission_percent} />
          <button type="button" className="btn btn--ghost" onClick={() => setIsDeclining(true)}>
            We can&apos;t do this job
          </button>
        </>
      )}
      {order.data?.status === "IN_PROGRESS" && (
        <p className="banner banner--quiet">
          <Icon name="clock" size={18} />
          The client pays you directly. Once you&apos;re finished, ask them to pay and to sign the
          work off here.
        </p>
      )}
      {order.data && <CrewAfterwards order={order.data} about="client" />}
      {isDeclining && (
        <ConfirmSheet
          title="Turn this job down?"
          confirmLabel="Turn it down"
          isPending={decline.isPending}
          error={decline.error}
          onClose={() => setIsDeclining(false)}
          onConfirm={() =>
            decline.mutate(undefined, { onSuccess: () => router.replace("/worker/crew") })
          }
        >
          <p>The client is told and chooses another crew. It doesn&apos;t count against you.</p>
        </ConfirmSheet>
      )}
    </Screen>
  );
}
