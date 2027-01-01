import { z } from "zod";

import { currencySchema, tradeSchema } from "@/core/api/schemas/enums";
import { decimal, isoDate, nullableDecimal, uuid } from "@/core/api/schemas/primitives";

/** What this person owes and has paid for (ADR-017). Nothing is charged while `is_live` is false. */
export const myBillingSchema = z.object({
  is_live: z.boolean(),
  commission_percent: decimal,
  owing_limit: decimal,
  owed: decimal,
  is_blocked: z.boolean(),
  premium_price: decimal,
  premium_until: isoDate.nullable(),
  pay_to_phone: z.string().nullable(),
  pay_to_name: z.string().nullable(),
});

export const commissionKindSchema = z.enum(["CHARGE", "PAYMENT", "WAIVER", "CORRECTION"]);

/** `amount` adds to what the worker owes, so payments are negative. */
export const commissionEntrySchema = z.object({
  id: uuid,
  kind: commissionKindSchema,
  amount: decimal,
  created_at: isoDate,
  price: nullableDecimal,
  percent: nullableDecimal,
});

export const spendingLineSchema = z.object({
  finished_at: isoDate,
  trade: tradeSchema,
  suburb: z.string(),
  worker_name: z.string().nullable(),
  is_crew: z.boolean(),
  labor_amount: decimal,
  materials_amount: decimal,
  total_amount: decimal,
  currency: currencySchema,
});

export type MyBilling = z.infer<typeof myBillingSchema>;
export type CommissionEntry = z.infer<typeof commissionEntrySchema>;
export type SpendingLine = z.infer<typeof spendingLineSchema>;
