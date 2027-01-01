"use client";

import { useState, type ReactNode } from "react";
import { useSearchParams } from "next/navigation";
import type { UseQueryResult } from "@tanstack/react-query";

import { Screen } from "@/components/ui/Screen";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/States";
import { AdminTabBar } from "@/features/admin/shared/AdminTabBar";
import {
  useOpenDisputes,
  useOpenReports,
  usePendingDocuments,
  useReportedReviews,
} from "@/features/admin/api/queue";
import { DisputeCard } from "@/features/admin/queue/DisputeCard";
import { DocumentCard } from "@/features/admin/queue/DocumentCard";
import { ReportCard } from "@/features/admin/queue/ReportCard";
import { ReportedReviewCard } from "@/features/admin/queue/ReportedReviewCard";

type Queue = "documents" | "reports" | "reviews" | "disputes";

const QUEUES: readonly { value: Queue; label: string }[] = [
  { value: "documents", label: "ID papers" },
  { value: "reports", label: "Reported people" },
  { value: "reviews", label: "Reported reviews" },
  { value: "disputes", label: "Disputes" },
];

type ListProps<T> = {
  query: UseQueryResult<T[]>;
  emptyTitle: string;
  renderItem: (item: T) => ReactNode;
};

function QueueList<T>({ query, emptyTitle, renderItem }: ListProps<T>) {
  if (query.isPending) return <Skeleton height={200} count={2} />;
  if (query.isError && query.data === undefined) {
    return <ErrorState message={query.error.message} onRetry={() => void query.refetch()} />;
  }
  const items = query.data ?? [];
  if (items.length === 0) return <EmptyState title={emptyTitle} icon="check" />;
  return <div className="stack admin-section">{items.map(renderItem)}</div>;
}

/** Everything waiting for a staff decision, oldest first. */
export function AdminQueueScreen() {
  const show = useSearchParams().get("show");
  const [queue, setQueue] = useState<Queue>(
    () => QUEUES.find((item) => item.value === show)?.value ?? "documents",
  );
  const documents = usePendingDocuments();
  const reports = useOpenReports();
  const reviews = useReportedReviews();
  const disputes = useOpenDisputes();
  const counts: Record<Queue, number | undefined> = {
    documents: documents.data?.length,
    reports: reports.data?.length,
    reviews: reviews.data?.length,
    disputes: disputes.data?.length,
  };

  function choose(value: Queue): void {
    setQueue(value);
    window.history.replaceState(null, "", `/admin/queue?show=${value}`);
  }

  return (
    <Screen hasTabBar glow="plain">
      <div>
        <div className="eyebrow">Admin</div>
        <h1 className="title title--page">To do</h1>
      </div>
      <div className="chip-list" role="group" aria-label="Show">
        {QUEUES.map(({ value, label }) => (
          <button
            key={value}
            type="button"
            className="filter-chip"
            aria-pressed={queue === value}
            onClick={() => choose(value)}
          >
            {label}
            {counts[value] ? ` (${counts[value]})` : ""}
          </button>
        ))}
      </div>
      {queue === "documents" && (
        <QueueList
          query={documents}
          emptyTitle="No papers to check"
          renderItem={(item) => (
            <DocumentCard
              key={`${item.worker_id}-${item.document}-${item.photo_url}`}
              item={item}
            />
          )}
        />
      )}
      {queue === "reports" && (
        <QueueList
          query={reports}
          emptyTitle="No reports about people"
          renderItem={(item) => <ReportCard key={item.id} item={item} />}
        />
      )}
      {queue === "reviews" && (
        <QueueList
          query={reviews}
          emptyTitle="No reported reviews"
          renderItem={(item) => <ReportedReviewCard key={item.review_id} item={item} />}
        />
      )}
      {queue === "disputes" && (
        <QueueList
          query={disputes}
          emptyTitle="No open disputes"
          renderItem={(item) => <DisputeCard key={item.id} item={item} />}
        />
      )}
      <AdminTabBar />
    </Screen>
  );
}
