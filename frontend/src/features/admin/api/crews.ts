import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import { crewOrderStatusSchema, currencySchema, tradeSchema } from "@/core/api/schemas";
import { adminKeys } from "@/features/admin/api/keys";

export const staffCrewOrderSchema = z.object({
  id: z.string(),
  status: crewOrderStatusSchema,
  trade: tradeSchema,
  suburb: z.string(),
  workers_needed: z.number().int(),
  quote_amount: z.coerce.number().nullable(),
  currency: currencySchema.nullable(),
  created_at: z.string().nullable(),
  crew_name: z.string().nullable(),
  buyer_id: z.string(),
  buyer_name: z.string().nullable(),
  buyer_phone: z.string(),
  lead_name: z.string().nullable(),
  lead_phone: z.string().nullable(),
  declined_crews: z.array(
    z.object({
      lead_id: z.string(),
      crew_name: z.string().nullable(),
      lead_name: z.string().nullable(),
      lead_phone: z.string(),
    }),
  ),
});

export type StaffCrewOrder = z.output<typeof staffCrewOrderSchema>;

export const CREW_ORDERS_PER_PAGE = 50;

export function useStaffCrewOrders(offset: number) {
  return useQuery({
    queryKey: [...adminKeys.crewOrders, offset],
    queryFn: ({ signal }) =>
      apiRequest(`/ops/crew-orders?limit=${CREW_ORDERS_PER_PAGE}&offset=${offset}`, {
        schema: z.array(staffCrewOrderSchema),
        signal,
      }),
    placeholderData: keepPreviousData,
  });
}
