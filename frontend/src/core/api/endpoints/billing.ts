import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import {
  type CommissionEntry,
  commissionEntrySchema,
  type MyBilling,
  myBillingSchema,
  type SpendingLine,
  spendingLineSchema,
} from "@/core/api/schemas/billing";

export function fetchMyBilling(): Promise<MyBilling> {
  return apiRequest("/billing/me", { schema: myBillingSchema });
}

/** The latest charges and payments, newest first. */
export function fetchMyCommission(): Promise<CommissionEntry[]> {
  return apiRequest("/billing/commission", { schema: z.array(commissionEntrySchema) });
}

/** Finished jobs in one month, written "2027-01". */
export function fetchSpending(month: string): Promise<SpendingLine[]> {
  return apiRequest(`/billing/spending?month=${encodeURIComponent(month)}`, {
    schema: z.array(spendingLineSchema),
  });
}
