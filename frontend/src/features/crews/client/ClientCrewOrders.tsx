"use client";

import type { CrewOrder } from "@/core/api/schemas";
import { CrewOrderCard } from "@/features/crews/shared/CrewOrderCard";

type Props = { orders: readonly CrewOrder[] };

/** The client's crew jobs, each opening its own page. */
export function ClientCrewOrders({ orders }: Props) {
  return orders.map((order) => (
    <CrewOrderCard key={order.id} order={order} href={`/employer/crews/${order.id}`} />
  ));
}
