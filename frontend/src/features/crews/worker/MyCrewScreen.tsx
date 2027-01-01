"use client";

import { BackButton } from "@/components/ui/BackButton";
import { Screen } from "@/components/ui/Screen";
import { ErrorState, Skeleton } from "@/components/ui/States";
import { crewOrderStage } from "@/features/crews/crew-helpers";
import { useAssignedCrewOrders, useCrewMemberships, useOwnCrew } from "@/features/crews/hooks";
import { CrewOrderCard } from "@/features/crews/shared/CrewOrderCard";
import { MembershipCard } from "@/features/crews/worker/MembershipCard";
import { OwnCrewCard } from "@/features/crews/worker/OwnCrewCard";
import { StartCrewCard } from "@/features/crews/worker/StartCrewCard";

/** Everything about crews for a worker: bookings, invitations, and their own crew. */
export function MyCrewScreen() {
  const ownCrew = useOwnCrew();
  const memberships = useCrewMemberships();
  const orders = useAssignedCrewOrders();
  const queries = [ownCrew, memberships, orders];
  const failed = queries.find((query) => query.isError && query.data === undefined);
  const active = (orders.data ?? []).filter((order) => crewOrderStage(order) === "active");
  const done = (orders.data ?? []).filter((order) => crewOrderStage(order) === "done");

  function retry(): void {
    for (const query of queries) void query.refetch();
  }

  return (
    <Screen glow="worker">
      <div className="topbar">
        <BackButton fallbackHref="/worker/work" />
        <h1 className="title">My crew</h1>
      </div>
      {failed?.error && <ErrorState message={failed.error.message} onRetry={retry} />}
      {!failed && queries.some((query) => query.isPending) && <Skeleton height={140} count={2} />}

      {active.length > 0 && (
        <section className="stack">
          <h2 className="section-title">Jobs for your crew</h2>
          {active.map((order) => (
            <CrewOrderCard key={order.id} order={order} href={`/worker/crew/${order.id}`} />
          ))}
        </section>
      )}
      {(memberships.data ?? []).map((membership) => (
        <MembershipCard key={membership.crew_id} membership={membership} />
      ))}
      {ownCrew.data && <OwnCrewCard crew={ownCrew.data} />}
      {ownCrew.data === null && <StartCrewCard />}
      {done.length > 0 && (
        <section className="stack">
          <h2 className="section-title">Finished crew jobs</h2>
          {done.map((order) => (
            <CrewOrderCard key={order.id} order={order} href={`/worker/crew/${order.id}`} />
          ))}
        </section>
      )}
    </Screen>
  );
}
