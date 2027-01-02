import { z } from "zod";

import { tradeSchema } from "@/core/api/schemas/enums";
import { isoDate, uuid } from "@/core/api/schemas/primitives";

/** Someone the signed-in person blocked (ADR-019). */
export const blockedPersonSchema = z.object({
  person_id: uuid,
  /** Null for clients, whose names aren't public; the job says who it was. */
  name: z.string().nullable(),
  job_trade: tradeSchema.nullable(),
  job_suburb: z.string().nullable(),
  created_at: isoDate,
});

export type BlockedPerson = z.infer<typeof blockedPersonSchema>;
