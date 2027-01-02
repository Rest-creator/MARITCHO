"use client";

import { useCallback, useState } from "react";

import { BackButton } from "@/components/ui/BackButton";
import { Screen } from "@/components/ui/Screen";
import { ErrorState, Skeleton } from "@/components/ui/States";
import { gradeLabel, jobStatusLabel } from "@/core/format/format";
import { tradeLabel } from "@/core/format/trades";
import { formatCount, formatFullDate, userTypeLabel } from "@/features/admin/shared/admin-format";
import { AdminTabBar } from "@/features/admin/shared/AdminTabBar";
import { EndWork } from "@/features/admin/shared/EndWork";
import type { AdminUserDetail } from "@/features/admin/api/schemas";
import { useAdminUser } from "@/features/admin/api/users";
import { ReportsAboutCard } from "@/features/admin/users/ReportsAboutCard";
import { PersonBillingCard } from "@/features/admin/users/PersonBillingCard";
import { FreezeSheet } from "@/features/admin/users/FreezeSheet";

const REVIEW_LABELS = {
  PENDING: "Waiting for review",
  VERIFIED: "Approved",
  REJECTED: "Rejected",
} as const;

const UNDER_WAY: ReadonlySet<string> = new Set(["BOOKED", "IN_PROGRESS", "DISPUTED"]);

function reviewLabel(status: AdminUserDetail["id_status"]): string {
  return status === null ? "Not sent" : REVIEW_LABELS[status];
}

function hiredLabel(job: AdminUserDetail["recent_jobs"][number]): string {
  if (job.hired_through === null) return "Nobody hired yet";
  if (job.hired_through === "OFFER") {
    return job.is_worker ? "Got it by sending an offer" : "Hired a worker who sent an offer";
  }
  return job.is_worker ? "Picked by the client" : "Picked a worker without an offer";
}

function UserDetails({ user }: { user: AdminUserDetail }) {
  const { summary } = user;
  const isWorker = summary.roles.includes("WORKER");
  const facts: [string, string][] = [
    ["Phone", summary.phone],
    ["Suburb", summary.home_suburb ?? "Not set"],
    ["Joined", summary.created_at ? formatFullDate(summary.created_at) : "Unknown"],
    ["Last opened", user.last_visit_on ? formatFullDate(user.last_visit_on) : "Not recorded yet"],
    ["Log-ins", formatCount(user.logins)],
    ["Jobs posted", formatCount(summary.jobs_posted)],
    ["Posted jobs finished", formatCount(user.jobs_completed_as_client)],
    ...(isWorker
      ? ([
          ["Skills", user.trades.map(tradeLabel).join(", ") || "None yet"],
          ["Level", user.grade === null ? "New on Maritcho" : gradeLabel(user.grade)],
          ["ID", reviewLabel(user.id_status)],
          ["Police clearance", reviewLabel(user.police_clearance_status)],
          ["Offers sent", formatCount(user.offers_sent)],
          ["Jobs won", formatCount(summary.jobs_won)],
          ["Jobs finished", formatCount(user.jobs_completed_as_worker)],
          [
            "Rating",
            user.rating_average === null
              ? "No reviews yet"
              : `${user.rating_average.toFixed(1)} out of 5 (${formatCount(user.rating_count)})`,
          ],
        ] satisfies [string, string][])
      : []),
    ["Jobs under way", formatCount(user.active_jobs)],
    ["Jobs with a dispute", formatCount(user.disputes)],
  ];

  return (
    <>
      <section className="card">
        <dl className="admin-facts">
          {facts.map(([label, value]) => (
            <div key={label}>
              <dt className="meta">{label}</dt>
              <dd className="strong">{value}</dd>
            </div>
          ))}
        </dl>
      </section>

      {user.actions.length > 0 && (
        <section className="card admin-section">
          <h2 className="section-title">Account history</h2>
          <ul className="admin-list">
            {user.actions.map((action) => (
              <li key={action.created_at}>
                <div className="strong">
                  {action.action === "FREEZE" ? "Frozen" : "Unfrozen"} by{" "}
                  {action.actor_name ?? "staff"}
                </div>
                <div className="meta">{formatFullDate(action.created_at)}</div>
                <div>{action.reason}</div>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="card admin-section">
        <h2 className="section-title">Latest jobs</h2>
        {user.recent_jobs.length === 0 ? (
          <p className="meta">No jobs yet.</p>
        ) : (
          <ul className="admin-list">
            {user.recent_jobs.map((job) => (
              <li key={job.job_id} className="row row--between">
                <div className="grow">
                  <div className="strong">
                    {tradeLabel(job.trade)} in {job.suburb}
                  </div>
                  <div className="meta">
                    {job.is_worker ? "As the worker" : "As the client"}
                    {job.created_at ? ` · posted ${formatFullDate(job.created_at)}` : ""}
                  </div>
                  <div className="meta">{hiredLabel(job)}</div>
                  {UNDER_WAY.has(job.status) && (
                    <EndWork path={`/ops/jobs/${encodeURIComponent(job.job_id)}`} />
                  )}
                </div>
                <span className="badge">{jobStatusLabel(job.status)}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}

type Props = { userId: string };

/** One person: who they are, how they get work, and the freeze control. */
export function AdminUserScreen({ userId }: Props) {
  const user = useAdminUser(userId);
  const [isFreezeOpen, setIsFreezeOpen] = useState(false);
  const closeSheet = useCallback(() => setIsFreezeOpen(false), []);
  const summary = user.data?.summary;
  const isFrozen = summary !== undefined && summary.frozen_at !== null;

  return (
    <Screen hasTabBar glow="plain">
      <div className="topbar">
        <BackButton fallbackHref="/admin/users" />
        <div className="topbar__text">
          <h1 className="title title--page">
            {summary ? (summary.display_name ?? "No name yet") : "Person"}
          </h1>
          {summary && (
            <div className="row row--tight">
              <span className="meta">{userTypeLabel(summary.roles)}</span>
              {isFrozen && <span className="badge badge--danger">Frozen</span>}
            </div>
          )}
        </div>
      </div>

      {user.isPending && <Skeleton height={140} count={3} />}
      {user.isError && !user.data && (
        <ErrorState message={user.error.message} onRetry={() => void user.refetch()} />
      )}
      {user.data && (
        <>
          {!user.data.summary.roles.includes("OPS") && (
            <button
              type="button"
              className={isFrozen ? "btn btn--soft" : "btn"}
              onClick={() => setIsFreezeOpen(true)}
            >
              {isFrozen ? "Unfreeze account" : "Freeze account"}
            </button>
          )}
          <ReportsAboutCard userId={userId} />
          <PersonBillingCard userId={userId} roles={user.data.summary.roles} />
          <UserDetails user={user.data} />
          {isFreezeOpen && <FreezeSheet user={user.data} onClose={closeSheet} />}
        </>
      )}
      <AdminTabBar />
    </Screen>
  );
}
