"use client";

import { useState } from "react";

import { Screen } from "@/components/ui/Screen";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/States";
import { CREW_ORDERS_PER_PAGE, useStaffCrewOrders } from "@/features/admin/api/crews";
import { CrewOrderRow } from "@/features/admin/crews/CrewOrderRow";
import { AdminTabBar } from "@/features/admin/shared/AdminTabBar";

/** Every crew job, newest first, so staff can phone either side. */
export function AdminCrewsScreen() {
  const [offset, setOffset] = useState(0);
  const orders = useStaffCrewOrders(offset);
  const isLastPage = (orders.data?.length ?? 0) < CREW_ORDERS_PER_PAGE;

  return (
    <Screen hasTabBar glow="plain">
      <div>
        <div className="eyebrow">Admin</div>
        <h1 className="title title--page">Crews</h1>
      </div>
      {orders.isPending && <Skeleton height={160} count={3} />}
      {orders.isError && !orders.data && (
        <ErrorState message={orders.error.message} onRetry={() => void orders.refetch()} />
      )}
      {orders.data?.length === 0 && (
        <EmptyState
          title={offset === 0 ? "Nobody has asked for a crew yet" : "No more crew jobs"}
          icon="users"
        />
      )}
      <div className="stack admin-section">
        {(orders.data ?? []).map((order) => (
          <CrewOrderRow key={order.id} order={order} />
        ))}
      </div>
      {(offset > 0 || !isLastPage) && (
        <div className="btn-grid">
          <button
            type="button"
            className="btn"
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - CREW_ORDERS_PER_PAGE))}
          >
            Newer
          </button>
          <button
            type="button"
            className="btn"
            disabled={isLastPage}
            onClick={() => setOffset(offset + CREW_ORDERS_PER_PAGE)}
          >
            Older
          </button>
        </div>
      )}
      <AdminTabBar />
    </Screen>
  );
}
