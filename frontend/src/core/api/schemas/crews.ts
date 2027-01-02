import { z } from "zod";

import { currencySchema, distanceBandSchema, tradeSchema } from "@/core/api/schemas/enums";
import { isoDate, nullableDecimal, uuid } from "@/core/api/schemas/primitives";

export const crewOrderStatusSchema = z.enum([
  "REQUESTED",
  "MATCHED",
  "BOOKED",
  "IN_PROGRESS",
  "COMPLETED",
  "CANCELLED",
]);

export const crewSchema = z.object({
  id: uuid,
  lead_id: uuid,
  name: z.string().nullable(),
  /** Accepted members and open invitations. */
  members: z.array(
    z.object({
      worker_id: uuid,
      display_name: z.string().nullable(),
      is_accepted: z.boolean(),
    }),
  ),
});

/** A crew someone else leads that this worker is in or invited to. */
export const crewMembershipSchema = z.object({
  crew_id: uuid,
  crew_name: z.string().nullable(),
  lead_name: z.string().nullable(),
  is_accepted: z.boolean(),
});

export const crewOrderSchema = z.object({
  id: uuid,
  crew_id: uuid.nullable(),
  status: crewOrderStatusSchema,
  trade: tradeSchema,
  suburb: z.string(),
  address: z.string(),
  landmark_narrative: z.string().nullable(),
  workers_needed: z.number().int(),
  problem_description: z.string().nullable(),
  currency: currencySchema.nullable(),
  labor_amount: nullableDecimal,
  materials_amount: nullableDecimal,
  quote_amount: nullableDecimal,
  completion_note: z.string().nullable(),
  commission_percent: nullableDecimal.optional(),
  created_at: isoDate,
  updated_at: isoDate,
});

export const crewOrderDetailSchema = crewOrderSchema.extend({
  crew_name: z.string().nullable(),
  /** The other side's name and number, only while a crew is booked. */
  contact_name: z.string().nullable(),
  contact_phone: z.string().nullable(),
  was_declined: z.boolean(),
  /** Crews that were booked and turned it down. Missing in copies saved before this existed. */
  declined_crews: z
    .array(
      z.object({
        lead_id: uuid,
        crew_name: z.string().nullable(),
        lead_name: z.string().nullable(),
      }),
    )
    .optional(),
});

export const crewMatchSchema = z.object({
  crew_id: uuid,
  crew_name: z.string().nullable(),
  qualifying_members: z.number().int(),
  total_members: z.number().int(),
  distance_band: distanceBandSchema,
  distance_km: z.number(),
});

export type CrewOrderStatus = z.infer<typeof crewOrderStatusSchema>;
export type Crew = z.infer<typeof crewSchema>;
export type CrewMembership = z.infer<typeof crewMembershipSchema>;
export type CrewOrder = z.infer<typeof crewOrderSchema>;
export type CrewOrderDetail = z.infer<typeof crewOrderDetailSchema>;
export type CrewMatch = z.infer<typeof crewMatchSchema>;
