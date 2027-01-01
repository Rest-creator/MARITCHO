"use client";

import Link from "next/link";

import { Icon } from "@/components/ui/Icon";
import { useAssignedCrewOrders, useCrewMemberships } from "@/features/crews/hooks";

/** The way in to crews for workers, saying what is waiting there. */
export function CrewLink() {
  const invitations = (useCrewMemberships().data ?? []).filter((crew) => !crew.is_accepted).length;
  const toPrice = (useAssignedCrewOrders().data ?? []).filter(
    (order) => order.status === "BOOKED",
  ).length;
  const waiting = invitations + toPrice;
  const note =
    toPrice > 0
      ? "Your crew has been booked"
      : invitations > 0
        ? "You're invited to join a crew"
        : "Team up with other workers for bigger jobs";

  return (
    <Link href="/worker/crew" className="list-row">
      <div className="icon-tile icon-tile--sm icon-tile--emerald">
        <Icon name="users" />
      </div>
      <div className="grow">
        <div style={{ fontSize: 15, fontWeight: 700 }}>My crew</div>
        <div className="meta">{note}</div>
      </div>
      {waiting > 0 && <span className="badge badge--amber">{waiting} new</span>}
      <Icon name="chevronRight" size={18} />
    </Link>
  );
}
