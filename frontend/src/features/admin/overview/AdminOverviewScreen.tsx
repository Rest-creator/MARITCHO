"use client";

import { useState } from "react";
import Link from "next/link";

import { Icon } from "@/components/ui/Icon";
import { Screen } from "@/components/ui/Screen";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/States";
import { formatMoney } from "@/core/format/format";
import { tradeLabel } from "@/core/format/trades";
import { useSession } from "@/core/session/SessionProvider";
import {
  changeLabel,
  formatCount,
  formatFullDate,
  plural,
} from "@/features/admin/shared/admin-format";
import { AdminTabBar } from "@/features/admin/shared/AdminTabBar";
import { useAnalytics } from "@/features/admin/api/analytics";
import type { Analytics } from "@/features/admin/api/schemas";
import { BarList } from "@/features/admin/overview/BarList";
import { DailyChart } from "@/features/admin/overview/DailyChart";

const PERIODS: readonly number[] = [7, 30, 90];

type StatProps = { label: string; value: string; note?: string };

function Stat({ label, value, note }: StatProps) {
  return (
    <div className="card card--compact">
      <div className="stat__label">{label}</div>
      <div className="stat__value">{value}</div>
      {note !== undefined && <div className="meta">{note}</div>}
    </div>
  );
}

function Report({ data }: { data: Analytics }) {
  const { users, jobs, waiting, visits, days } = data;
  // Visits weren't recorded before this shipped, so say when a period is only part counted.
  const isPartlyCounted = visits.by_day.length < days;
  const since =
    isPartlyCounted && visits.since !== null
      ? `, counted since ${formatFullDate(visits.since)}`
      : "";
  const value = data.completed_value
    .map((item) => formatMoney(item.amount, item.currency))
    .join(" + ");
  return (
    <>
      <div className="admin-stats">
        <Stat
          label="People"
          value={formatCount(users.total)}
          note={`${formatCount(users.hiring)} hire, ${formatCount(users.working)} work (${formatCount(users.both)} do both), ${formatCount(users.frozen)} frozen`}
        />
        <Stat
          label="New sign-ups"
          value={formatCount(data.signups)}
          note={changeLabel(data.signups, data.signups_previous, days)}
        />
        <Stat
          label="Visitors"
          value={formatCount(visits.people)}
          note={`Opened Maritcho signed in. ${plural(visits.logins, "log-in")}${since}`}
        />
        <Stat
          label="Active people"
          value={formatCount(data.active_people)}
          note="Posted a job, sent an offer or a message"
        />
        <Stat
          label="Jobs posted"
          value={formatCount(jobs.posted)}
          note={changeLabel(jobs.posted, data.jobs_posted_previous, days)}
        />
        <Stat
          label="Agreed price of finished jobs"
          value={value === "" ? "None yet" : value}
          note={plural(jobs.completed, "job")}
        />
      </div>

      <section className="card">
        <h2 className="section-title">Waiting for a decision</h2>
        <div className="admin-stats">
          <Link href="/admin/queue">
            <Stat label="ID and police papers" value={formatCount(waiting.identity_documents)} />
          </Link>
          <Link href="/admin/queue?show=reports">
            <Stat label="Reported people" value={formatCount(waiting.open_reports)} />
          </Link>
          <Link href="/admin/queue?show=reviews">
            <Stat label="Reported reviews" value={formatCount(waiting.reported_reviews)} />
          </Link>
          <Link href="/admin/queue?show=disputes">
            <Stat label="Open disputes" value={formatCount(waiting.open_disputes)} />
          </Link>
        </div>
      </section>

      <div className="admin-columns">
        <section className="card">
          <h2 className="section-title">Sign-ups per day</h2>
          <DailyChart days={data.signups_by_day} label="Sign-ups" unit={["sign-up", "sign-ups"]} />
        </section>
        <section className="card">
          <h2 className="section-title">Visitors per day</h2>
          {visits.by_day.length === 0 ? (
            <p className="meta">No visits recorded yet.</p>
          ) : (
            <DailyChart days={visits.by_day} label="Visitors" unit={["visitor", "visitors"]} />
          )}
        </section>
      </div>

      <div className="admin-columns">
        <section className="card">
          <h2 className="section-title">What happened to the jobs posted</h2>
          <BarList
            label="Jobs posted in this period"
            items={[
              { key: "posted", label: "Posted", value: jobs.posted },
              { key: "offer", label: "Got an offer", value: jobs.got_offer },
              { key: "hired", label: "Hired someone", value: jobs.hired },
              { key: "completed", label: "Finished", value: jobs.completed },
              { key: "cancelled", label: "Cancelled", value: jobs.cancelled },
            ]}
          />
        </section>
        <section className="card">
          <h2 className="section-title">How workers got the job</h2>
          <BarList
            label="How workers got hired"
            items={[
              { key: "offer", label: "Sent an offer first", value: jobs.hired_through_offer },
              {
                key: "picked",
                label: "Picked by the client without an offer",
                value: jobs.hired_picked_by_client,
              },
            ]}
          />
        </section>
        <section className="card">
          <h2 className="section-title">Who is getting work</h2>
          {data.top_workers.length === 0 ? (
            <p className="meta">Nobody has been hired in this period yet.</p>
          ) : (
            <ol className="admin-list">
              {data.top_workers.map((worker) => (
                <li key={worker.worker_id}>
                  <Link href={`/admin/users/${worker.worker_id}`} className="row row--between">
                    <span className="grow">
                      <span className="strong">{worker.display_name ?? "No name yet"}</span>
                      <span className="meta" style={{ display: "block" }}>
                        {formatCount(worker.jobs_completed)} finished,{" "}
                        {formatCount(worker.through_offer)} from their own offers
                      </span>
                    </span>
                    <span className="strong">{plural(worker.jobs_won, "job")}</span>
                  </Link>
                </li>
              ))}
            </ol>
          )}
        </section>
        <section className="card">
          <h2 className="section-title">Work people ask for</h2>
          {data.trades.length === 0 ? (
            <p className="meta">No jobs posted in this period yet.</p>
          ) : (
            <BarList
              label="Jobs posted by type of work"
              items={data.trades.map((item) => ({
                key: item.trade,
                label: tradeLabel(item.trade),
                value: item.posted,
                note: `${formatCount(item.hired)} hired`,
              }))}
            />
          )}
        </section>
      </div>
    </>
  );
}

/** Admin home: how Maritcho is doing over the chosen period. */
export function AdminOverviewScreen() {
  const [days, setDays] = useState(30);
  const analytics = useAnalytics(days);
  const { signOut } = useSession();

  return (
    <Screen hasTabBar glow="plain">
      <div className="topbar topbar--split">
        <div className="topbar__text">
          <div className="eyebrow">Admin</div>
          <h1 className="title title--page">Overview</h1>
        </div>
        <button
          type="button"
          className="icon-btn"
          aria-label="Log out"
          onClick={() => void signOut()}
        >
          <Icon name="logout" size={18} />
        </button>
      </div>

      <div className="chip-list" role="group" aria-label="Period">
        {PERIODS.map((period) => (
          <button
            key={period}
            type="button"
            className="filter-chip"
            aria-pressed={period === days}
            onClick={() => setDays(period)}
          >
            Last {period} days
          </button>
        ))}
      </div>

      {analytics.isPending && <Skeleton height={120} count={4} />}
      {analytics.isError && (
        <ErrorState message={analytics.error.message} onRetry={() => void analytics.refetch()} />
      )}
      {analytics.data &&
        (analytics.data.users.total === 0 ? (
          <EmptyState title="Nobody has signed up yet" icon="users" />
        ) : (
          <div
            className="stack admin-report"
            aria-busy={analytics.isPlaceholderData}
            style={{ opacity: analytics.isPlaceholderData ? 0.6 : 1 }}
          >
            <Report data={analytics.data} />
          </div>
        ))}
      <AdminTabBar />
    </Screen>
  );
}
