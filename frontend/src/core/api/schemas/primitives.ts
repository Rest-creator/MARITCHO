import { z } from "zod";

/** Pydantic serialises `Decimal` as a JSON string. */
export const decimal = z.union([z.string(), z.number()]).transform((value, ctx) => {
  const parsed = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(parsed)) {
    ctx.addIssue({ code: "custom", message: "Expected a decimal" });
    return z.NEVER;
  }
  return parsed;
});

export const nullableDecimal = decimal.nullable();

export const uuid = z.string().min(1);

const HAS_OFFSET = /(?:[zZ]|[+-]\d{2}(?::?\d{2})?)$/;

const IS_DATE_TIME = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/;

/**
 * The API writes times in UTC, but some responses (a just-sent message, the
 * live chat socket, offline-cached data) arrived without an offset, e.g.
 * "2026-11-17T10:00:00". `new Date()` reads that as *local* time, so messages
 * showed 2 hours early in Zimbabwe. Date-times without an offset are UTC.
 */
export function normalizeIsoDate(value: string): string {
  return IS_DATE_TIME.test(value) && !HAS_OFFSET.test(value) ? `${value}Z` : value;
}

export const isoDate = z.string().min(1).transform(normalizeIsoDate);
