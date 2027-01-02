import type { SpendingLine } from "@/core/api/schemas";
import { tradeLabel } from "@/core/format/trades";

/** Zimbabwe is UTC+2 all year; the server splits months the same way. */
function localIso(time: Date): string {
  return new Date(time.getTime() + 2 * 60 * 60 * 1000).toISOString();
}

/** This month and the ones before it, newest first, as "2027-01". */
export function recentMonths(count: number, now: Date = new Date()): string[] {
  const [year = 0, month = 1] = localIso(now).split("-").map(Number);
  return Array.from({ length: count }, (_, back) =>
    new Date(Date.UTC(year, month - 1 - back, 1)).toISOString().slice(0, 7),
  );
}

export function monthName(month: string): string {
  return new Date(`${month}-01T12:00:00Z`).toLocaleDateString("en-GB", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

/** Totals per way of paying, because ZWG and USD can't be added up. */
export function spendingTotals(
  lines: readonly SpendingLine[],
): { currency: string; total: number }[] {
  const cents = new Map<string, number>();
  for (const line of lines) {
    const currency = line.currency === "ZWG" ? "ZWG" : "USD";
    cents.set(currency, (cents.get(currency) ?? 0) + Math.round(line.total_amount * 100));
  }
  return [...cents].map(([currency, total]) => ({ currency, total: total / 100 }));
}

/**
 * Names are typed by other people. A spreadsheet runs text starting with
 * = + - @ as a formula, so those get a leading apostrophe.
 */
function cell(value: string | number): string {
  const text = typeof value === "string" && /^[\s]*[=+\-@]/.test(value) ? `'${value}` : `${value}`;
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

const PAID_IN = { USD: "Cash (USD)", ECOCASH: "EcoCash (USD)", ZWG: "ZWG" } as const;

export function spendingCsv(lines: readonly SpendingLine[]): string {
  const rows: (string | number)[][] = [
    ["Date", "Work", "Hired", "Name", "Suburb", "Labour", "Materials", "Total", "Paid in"],
    ...lines.map((line) => [
      localIso(new Date(line.finished_at)).slice(0, 10),
      tradeLabel(line.trade),
      line.is_crew ? "Crew" : "Worker",
      line.worker_name ?? "",
      line.suburb,
      line.labor_amount.toFixed(2),
      line.materials_amount.toFixed(2),
      line.total_amount.toFixed(2),
      PAID_IN[line.currency],
    ]),
  ];
  return rows.map((row) => row.map(cell).join(",")).join("\r\n");
}
