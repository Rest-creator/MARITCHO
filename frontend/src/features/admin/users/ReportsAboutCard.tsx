"use client";

import { REPORT_REASON_LABEL } from "@/core/format/report-reasons";
import type { StaffReport } from "@/features/admin/api/schemas";
import { useReportsAbout } from "@/features/admin/api/users";
import { formatFullDate } from "@/features/admin/shared/admin-format";

function outcomeLabel(report: StaffReport): string {
  if (report.outcome === null) return "Waiting for a decision";
  return report.outcome === "UPHELD" ? "True" : "Not true";
}

/** What other people have reported about this person; nothing when there is nothing. */
export function ReportsAboutCard({ userId }: { userId: string }) {
  const reports = useReportsAbout(userId);
  if (reports.isError) {
    return (
      <p className="field-error" role="alert">
        Reports about this person didn&apos;t load. {reports.error.message}
      </p>
    );
  }
  if (!reports.data || reports.data.length === 0) return null;
  return (
    <section className="card admin-section">
      <h2 className="section-title">Reports about them</h2>
      <ul className="admin-list">
        {reports.data.map((report) => (
          <li key={report.id}>
            <div className="strong">“{REPORT_REASON_LABEL[report.reason]}”</div>
            <div className="meta">
              {formatFullDate(report.created_at)}, by {report.reporter.name ?? "no name"} ·{" "}
              {outcomeLabel(report)}
            </div>
            {report.details !== null && <div>{report.details}</div>}
            {report.staff_note !== null && (
              <div className="meta">Staff note: {report.staff_note}</div>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
