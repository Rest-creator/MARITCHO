"use client";

import { useMemo } from "react";
import Link from "next/link";

import { Icon } from "@/components/ui/Icon";
import { formatMoney } from "@/core/format/format";
import type { LocalProfile } from "@/core/session/profile-store";
import { useMyJobs } from "@/features/jobs/hooks";
import { activeJobs, finishedJobs } from "@/features/jobs/job-helpers";

type Props = { preferredCurrency: LocalProfile["preferredCurrency"] };

/** The client's jobs, waiting offers and spending at a glance. */
export function HiringOverviewCard({ preferredCurrency }: Props) {
  const employerJobs = useMyJobs();
  const employerActiveList = useMemo(
    () => activeJobs(employerJobs.data ?? []),
    [employerJobs.data],
  );
  const employerDoneList = useMemo(
    () => finishedJobs(employerJobs.data ?? []),
    [employerJobs.data],
  );
  const employerWaitingOffers = useMemo(
    () =>
      employerActiveList.reduce(
        (sum, job) =>
          sum + (job.status === "REQUESTED" || job.status === "MATCHED" ? job.offer_count : 0),
        0,
      ),
    [employerActiveList],
  );
  const employerTotalSpent = useMemo(
    () =>
      employerDoneList.reduce((sum, job) => sum + (job.quote_amount ?? job.budget_amount ?? 0), 0),
    [employerDoneList],
  );

  return (
    <section className="card stack" style={{ gap: 12 }} aria-labelledby="acc-employer-stats">
      <div className="row row--between">
        <div>
          <h2 id="acc-employer-stats" style={{ fontSize: 15, fontWeight: 700 }}>
            Hiring overview
          </h2>
          <div className="meta meta--secondary" style={{ marginTop: 2 }}>
            Summary of your jobs, incoming quotes, and completed work
          </div>
        </div>
        <Link href="/employer/jobs" className="text-link">
          All jobs
        </Link>
      </div>

      <div className="stat-grid">
        <div className="stat-tile">
          <div className="stat__value text-amber">{employerActiveList.length}</div>
          <div className="stat__label">Active jobs</div>
        </div>
        <div className="stat-tile">
          <div className="stat__value">{employerWaitingOffers}</div>
          <div className="stat__label">Offers waiting</div>
        </div>
        <div className="stat-tile">
          <div className="stat__value">{employerDoneList.length}</div>
          <div className="stat__label">Completed</div>
        </div>
        <div className="stat-tile">
          <div className="stat__value">{formatMoney(employerTotalSpent, preferredCurrency)}</div>
          <div className="stat__label">Signed-off total</div>
        </div>
      </div>

      <div className="btn-grid">
        <Link href="/employer/post" className="btn btn--primary">
          <Icon name="plus" size={16} />
          Post a job
        </Link>
        <Link href="/employer/workers" className="btn btn--soft">
          <Icon name="users" size={16} />
          Find workers
        </Link>
      </div>
    </section>
  );
}
