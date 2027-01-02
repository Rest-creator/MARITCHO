import type { AdminUser } from "@/features/admin/api/schemas";

const NUMBER = new Intl.NumberFormat("en-GB");

export function formatCount(value: number): string {
  return NUMBER.format(value);
}

const DATE = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });

/** With the year: accounts and jobs here can be old. */
export function formatFullDate(iso: string): string {
  return DATE.format(new Date(iso));
}

/** Today in Zimbabwe (UTC+2 all year) as YYYY-MM-DD, for date inputs. */
export function localToday(now: Date = new Date()): string {
  return new Date(now.getTime() + 2 * 60 * 60 * 1000).toISOString().slice(0, 10);
}

export function plural(value: number, one: string, many: string = `${one}s`): string {
  return `${formatCount(value)} ${value === 1 ? one : many}`;
}

/** "12 more than the 30 days before". */
export function changeLabel(current: number, previous: number, days: number): string {
  const before = days === 1 ? "the day before" : `the ${days} days before`;
  if (current === previous) return `Same as ${before}`;
  const difference = formatCount(Math.abs(current - previous));
  return `${difference} ${current > previous ? "more" : "fewer"} than ${before}`;
}

/** What someone uses Maritcho for, in words. */
export function userTypeLabel(roles: AdminUser["roles"]): string {
  if (roles.includes("OPS")) return "Staff";
  const isHiring = roles.includes("BUYER");
  const isWorking = roles.includes("WORKER");
  if (isHiring && isWorking) return "Hires and works";
  if (isWorking) return "Finds work";
  if (isHiring) return "Hires";
  return "Agent";
}

/** A round axis top: 1, 2, 5, 10, 20, 50… at or above `value`, always even so its half is whole. */
export function axisTop(value: number): number {
  if (value <= 2) return 2;
  const magnitude = 10 ** Math.floor(Math.log10(value));
  const step = [1, 2, 4, 6, 8, 10].find((candidate) => candidate * magnitude >= value) ?? 10;
  const top = step * magnitude;
  return top % 2 === 0 ? top : top + 1;
}
