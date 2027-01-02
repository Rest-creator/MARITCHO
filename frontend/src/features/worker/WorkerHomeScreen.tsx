"use client";

import { useState } from "react";
import Link from "next/link";

import { Avatar } from "@/components/ui/Avatar";
import { Icon } from "@/components/ui/Icon";
import { Screen } from "@/components/ui/Screen";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/States";
import { Switch } from "@/components/ui/Switch";
import { firstName, greeting } from "@/core/format/format";
import { tradeWorkLabel } from "@/core/format/trades";
import { updateProfile, useLocalProfile } from "@/core/session/profile-store";
import { useOpenJobsSearch, useSearchOpenJobs } from "@/features/jobs/hooks";
import { BlockedNotice } from "@/features/billing/BlockedNotice";
import { OpenJobCard } from "@/features/worker/OpenJobCard";
import {
  applyJobFilter,
  filterJobsByQuery,
  premiumFirst,
  rankOpenJobs,
  isSameFilter,
  jobsWithinReach,
  type JobFilter,
} from "@/features/worker/open-job-filters";
import { WorkerTabBar } from "@/features/worker/WorkerTabBar";
import { useWorkerHomeScreen } from "@/features/worker/screen-hooks";
import { useUpdateUserProfile } from "@/features/workers/hooks";

/** Design W2 · Jobs near you. */
export function WorkerHomeScreen() {
  const profile = useLocalProfile();
  const updateServerProfile = useUpdateUserProfile();
  // One request for the whole screen (ADR-009 phase 2).
  const screen = useWorkerHomeScreen();
  const skills = screen.data?.skills;
  const openJobs = screen.data?.open_jobs;
  const [filter, setFilter] = useState<JobFilter>({ kind: "all" });
  const [searchQuery, setSearchQuery] = useState("");
  const vectorSearch = useOpenJobsSearch(searchQuery);
  const directVectorSearch = useSearchOpenJobs(searchQuery);

  const reachable = jobsWithinReach(openJobs ?? [], profile.travelKm);
  const vectorJobs =
    vectorSearch.data && vectorSearch.data.length > 0
      ? jobsWithinReach(vectorSearch.data, profile.travelKm)
      : directVectorSearch.data && directVectorSearch.data.length > 0
        ? directVectorSearch.data.map((hit) => {
            const existing = reachable.find((item) => item.job_id === hit.job_id);
            return (
              existing ?? {
                job_id: hit.job_id,
                trade: hit.trade,
                suburb: hit.suburb,
                budget_amount: hit.budget_amount,
                problem_description: hit.problem_description,
                created_at: hit.created_at,
                distance_band: "NEARBY" as const,
                distance_km: 2,
                needed_by: hit.needed_by,
                similarity_score: hit.similarity_score,
              }
            );
          })
        : undefined;
  const searched = filterJobsByQuery(reachable, searchQuery, vectorJobs);
  const offeredJobIds = new Set((screen.data?.offers ?? []).map((offer) => offer.job_id));
  const ranked = rankOpenJobs(applyJobFilter(searched, filter), offeredJobIds);
  const bestJobId = ranked[0]?.job.job_id;
  // A search is about what fits the words, so Premium doesn't change its order.
  const visible = searchQuery.trim() === "" ? premiumFirst(ranked, offeredJobIds) : ranked;
  const hasNoSkills = skills !== undefined && skills.length === 0;
  const name = firstName(profile.name);

  const filters: { label: string; value: JobFilter }[] = [
    { label: `All (${reachable.length})`, value: { kind: "all" } },
    ...(skills ?? []).map((skill) => ({
      label: tradeWorkLabel(skill.trade),
      value: { kind: "trade", trade: skill.trade } as JobFilter,
    })),
    { label: "Today", value: { kind: "today" } },
  ];

  return (
    <Screen glow="worker" hasTabBar>
      <header className="topbar topbar--split">
        <div>
          <div className="meta" style={{ fontSize: 13 }}>
            {greeting()}
            {name === "" ? "" : `, ${name}`}
          </div>
          <h1 className="title title--page">Jobs near you</h1>
        </div>
        <Link href="/worker/account" aria-label="My profile">
          <Avatar name={profile.name || "Me"} seed={profile.phone} />
        </Link>
      </header>

      <div
        className={profile.isAvailable ? "banner banner--emerald" : "banner banner--quiet"}
        style={{ borderRadius: 16 }}
      >
        <span className={profile.isAvailable ? "status-dot" : "status-dot status-dot--off"} />
        <div className="grow">
          <div style={{ fontSize: 14, fontWeight: 700, color: "var(--text)" }}>
            {profile.isAvailable ? "You're available for work" : "You're taking a break"}
          </div>
          <div
            className="meta"
            style={{ color: profile.isAvailable ? "var(--emerald-pale)" : undefined }}
          >
            {profile.isAvailable
              ? `Showing jobs within ${profile.travelKm} km`
              : "Turn this on when you're ready for new jobs"}
          </div>
        </div>
        <Switch
          isOn={profile.isAvailable}
          label="Available for work"
          onToggle={(next) => {
            updateProfile({ isAvailable: next });
            updateServerProfile.mutate({ is_available: next });
          }}
        />
      </div>

      <BlockedNotice />

      {hasNoSkills && (
        <EmptyState
          title="Tell us what you can do"
          icon="briefcase"
          action={
            <Link href="/worker/skills" className="btn btn--primary btn--sm">
              Add your skills
            </Link>
          }
        >
          Jobs appear here once you&apos;ve picked your skills.
        </EmptyState>
      )}

      {profile.isAvailable && !hasNoSkills && (
        <>
          <label className="search worker-search">
            <Icon name="search" />
            <input
              type="search"
              placeholder="Search jobs by problem, trade or suburb (e.g. leaking geyser, solar)…"
              aria-label="Search open jobs"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
            />
          </label>

          <div className="chip-list chip-list--scroll" role="group" aria-label="Filter jobs">
            {filters.map((option) => (
              <button
                key={option.label}
                type="button"
                className="filter-chip"
                aria-pressed={isSameFilter(filter, option.value)}
                onClick={() => setFilter(option.value)}
              >
                {option.label}
              </button>
            ))}
          </div>

          {screen.isPending && <Skeleton height={150} count={3} />}
          {screen.isError && !screen.data && (
            <ErrorState message={screen.error.message} onRetry={() => void screen.refetch()} />
          )}
          {openJobs && visible.length === 0 && (
            <EmptyState title="No jobs here right now" icon="search">
              {reachable.length === 0
                ? `Nothing within ${profile.travelKm} km yet. Travelling further shows more jobs.`
                : "Try another filter."}
            </EmptyState>
          )}
          <div className="cards-grid">
            {visible.map(({ job, reasons }, index) => (
              <OpenJobCard
                key={job.job_id}
                job={job}
                isFeatured={index === 0}
                hasOffered={offeredJobIds.has(job.job_id)}
                matchReason={
                  job.job_id === bestJobId && !offeredJobIds.has(job.job_id)
                    ? ["Best match", ...reasons.slice(0, 2)].join(" · ")
                    : null
                }
              />
            ))}
          </div>
        </>
      )}

      <WorkerTabBar />
    </Screen>
  );
}
