"use client";

import { useMemo } from "react";
import Link from "next/link";

import { Icon } from "@/components/ui/Icon";
import { formatMoney, formatPercent } from "@/core/format/format";
import { useAssignedJobs, useMyOffers } from "@/features/jobs/hooks";
import { monthLabel, summariseMonth } from "@/features/worker/earnings";
import { useStanding } from "@/features/workers/hooks";

/** What the worker has earned, and how clients see their record. */
export function StandingCard() {
  const standing = useStanding();
  const assignedJobs = useAssignedJobs();
  const myOffers = useMyOffers();
  const hasWorkerHistory = (standing.data?.jobs_completed ?? 0) > 0;
  const workerMonthSummary = useMemo(
    () => summariseMonth(assignedJobs.data ?? []),
    [assignedJobs.data],
  );
  const workerTotalEarned = useMemo(
    () =>
      (assignedJobs.data ?? [])
        .filter((job) => job.status === "COMPLETED")
        .reduce((sum, job) => sum + (job.quote_amount ?? 0), 0),
    [assignedJobs.data],
  );
  const workerActiveAssignedCount = useMemo(
    () =>
      (assignedJobs.data ?? []).filter(
        (job) =>
          job.status === "BOOKED" || job.status === "IN_PROGRESS" || job.status === "DISPUTED",
      ).length,
    [assignedJobs.data],
  );

  return (
    <section className="card stack" style={{ gap: 12 }} aria-labelledby="acc-standing-title">
      <div className="row row--between">
        <div>
          <h2 id="acc-standing-title" style={{ fontSize: 15, fontWeight: 700 }}>
            Standing &amp; earnings
          </h2>
          <div className="meta meta--secondary" style={{ marginTop: 2 }}>
            {monthLabel()} · Total earned {formatMoney(workerTotalEarned)}
          </div>
        </div>
        <Link href="/worker/work" className="text-link">
          My work
        </Link>
      </div>

      <div className="stat-grid">
        <div className="stat-tile">
          <div className="stat__value text-amber">{formatMoney(workerMonthSummary.earned)}</div>
          <div className="stat__label">This month ({workerMonthSummary.jobsDone})</div>
        </div>
        <div className="stat-tile">
          <div className="stat__value">
            {hasWorkerHistory ? formatPercent(standing.data?.on_time_rate ?? 100) : "100%"}
          </div>
          <div className="stat__label">On time</div>
        </div>
        <div className="stat-tile">
          <div className="stat__value">{standing.data?.jobs_completed ?? 0}</div>
          <div className="stat__label">Jobs done ({workerActiveAssignedCount} active)</div>
        </div>
        <div className="stat-tile">
          <div className="stat__value">
            {standing.data?.rating_average !== null && standing.data?.rating_average !== undefined
              ? `★ ${standing.data.rating_average.toFixed(1)}`
              : hasWorkerHistory
                ? formatPercent(standing.data?.fill_rate ?? 100)
                : "New"}
          </div>
          <div className="stat__label">
            {standing.data?.rating_average !== null && standing.data?.rating_average !== undefined
              ? `Rating (${standing.data.rating_count ?? 0})`
              : `${(myOffers.data ?? []).length} open offers`}
          </div>
        </div>
      </div>

      {standing.data?.is_frozen ? (
        <div className="banner banner--quiet" role="alert" style={{ borderRadius: 12 }}>
          <Icon name="shield" size={18} />
          <div className="grow">
            <div style={{ fontWeight: 700, fontSize: 13 }}>
              New matches paused while a job dispute is open
            </div>
            <div className="meta">
              Respond on the disputed job in My Work to unfreeze your standing.
            </div>
          </div>
          <Link href="/worker/work" className="btn btn--sm">
            Resolve
          </Link>
        </div>
      ) : (
        <div className="row row--between meta meta--secondary" style={{ fontSize: 12 }}>
          <span>
            Standing health:{" "}
            <strong style={{ color: "var(--text)" }}>
              {formatPercent(standing.data?.dispute_rate ?? 0)} disputed
            </strong>
          </span>
          <span>
            Fill rate:{" "}
            <strong style={{ color: "var(--text)" }}>
              {hasWorkerHistory ? formatPercent(standing.data?.fill_rate ?? 100) : "Ready"}
            </strong>
          </span>
        </div>
      )}
    </section>
  );
}
