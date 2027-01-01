"use client";

import { useState } from "react";

import { formatMoney } from "@/core/format/format";
import { useSpending } from "@/features/billing/hooks";
import {
  monthName,
  recentMonths,
  spendingCsv,
  spendingTotals,
} from "@/features/billing/spending-csv";

const MONTHS_BACK = 12;

/** The marker at the front makes Excel read names with accents correctly. */
function download(csv: string, month: string): void {
  const url = URL.createObjectURL(new Blob([`\uFEFF${csv}`], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `maritcho-spending-${month}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

/** What the employer agreed to pay in a month, to hand to whoever does the books. */
export function SpendingReportCard() {
  const [months] = useState(() => recentMonths(MONTHS_BACK));
  const [month, setMonth] = useState(months[0] ?? "");
  const spending = useSpending(month);
  const lines = spending.data;

  return (
    <section className="card stack" style={{ gap: 12 }} aria-labelledby="acc-spending">
      <h2 id="acc-spending" style={{ fontSize: 15, fontWeight: 700 }}>
        Monthly spending report
      </h2>
      <label className="field">
        <span className="field__label">Month</span>
        <select className="input" value={month} onChange={(event) => setMonth(event.target.value)}>
          {months.map((option) => (
            <option key={option} value={option}>
              {monthName(option)}
            </option>
          ))}
        </select>
      </label>
      {spending.isPending && <p className="meta">Loading…</p>}
      {spending.isError && !lines && (
        <p className="field-error" role="alert">
          {spending.error.message}
        </p>
      )}
      {lines && (
        <p className="meta" role="status">
          {lines.length === 0
            ? "No jobs were finished in this month."
            : `${lines.length} finished ${lines.length === 1 ? "job" : "jobs"}, ${spendingTotals(
                lines,
              )
                .map((item) => formatMoney(item.total, item.currency))
                .join(" + ")} at the prices you agreed.`}
        </p>
      )}
      <button
        type="button"
        className="btn btn--soft"
        disabled={!lines || lines.length === 0}
        onClick={() => lines && download(spendingCsv(lines), month)}
      >
        Download for Excel
      </button>
    </section>
  );
}
