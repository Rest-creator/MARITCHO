import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import { commissionKindSchema } from "@/core/api/schemas";
import { SEND_NOW, sendNow } from "@/core/query/send-now";
import { adminKeys } from "@/features/admin/api/keys";

/* Commission and Premium (ADR-017): backend/app/apps/billing/interface_adapters/schemas.py. */

const money = z.coerce.number();

const billingSettingsSchema = z.object({
  commission_percent: money,
  owing_limit: money,
  premium_price: money,
  pay_to_phone: z.string().nullable(),
  pay_to_name: z.string().nullable(),
});

const billingOverviewSchema = z.object({
  settings: billingSettingsSchema,
  owed_total: money,
  commission_paid: money,
  premium_paid: money,
  premium_people: z.number().int(),
  owing: z.array(
    z.object({
      person_id: z.string(),
      name: z.string().nullable(),
      phone: z.string(),
      owed: money,
      is_blocked: z.boolean(),
    }),
  ),
});

const personBillingSchema = z.object({
  owed: money,
  is_blocked: z.boolean(),
  premium_until: z.string().nullable(),
  entries: z.array(
    z.object({
      id: z.string(),
      kind: commissionKindSchema,
      amount: money,
      note: z.string().nullable(),
      created_at: z.string(),
      price: money.nullable(),
      percent: money.nullable(),
    }),
  ),
  premium: z.array(
    z.object({
      id: z.string(),
      starts_at: z.string(),
      ends_at: z.string(),
      amount: money,
      reference: z.string(),
      cancelled_at: z.string().nullable(),
    }),
  ),
});

export type BillingSettings = z.output<typeof billingSettingsSchema>;
export type BillingOverview = z.output<typeof billingOverviewSchema>;
export type PersonBilling = z.output<typeof personBillingSchema>;

export function useBillingOverview() {
  return useQuery({
    queryKey: adminKeys.billing,
    queryFn: ({ signal }) => apiRequest("/ops/billing", { schema: billingOverviewSchema, signal }),
    staleTime: 0,
  });
}

export function usePersonBilling(userId: string) {
  return useQuery({
    queryKey: adminKeys.personBilling(userId),
    queryFn: ({ signal }) =>
      apiRequest(`/ops/billing/people/${encodeURIComponent(userId)}`, {
        schema: personBillingSchema,
        signal,
      }),
    staleTime: 0,
  });
}

export function useSaveBillingSettings() {
  const queryClient = useQueryClient();
  return useMutation({
    ...SEND_NOW,
    mutationFn: (settings: BillingSettings) =>
      sendNow(() =>
        apiRequest("/ops/billing/settings", {
          method: "PUT",
          body: settings,
          schema: billingSettingsSchema,
        }),
      ),
    onSettled: () => queryClient.invalidateQueries({ queryKey: adminKeys.all }),
  });
}
