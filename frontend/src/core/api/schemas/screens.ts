import { z } from "zod";

import { jobSchema, myOfferSchema, openJobSchema } from "@/core/api/schemas/jobs";
import { skillSchema, standingSchema } from "@/core/api/schemas/workers";

/* Screen bundles from the BFF (`/api/screens/*`, ADR-009 phase 2). */

export const workerWorkScreenSchema = z.object({
  standing: standingSchema,
  offers: z.array(myOfferSchema),
  assigned: z.array(jobSchema),
});

export const workerHomeScreenSchema = z.object({
  skills: z.array(skillSchema),
  open_jobs: z.array(openJobSchema),
  offers: z.array(myOfferSchema),
});

export type WorkerWorkScreen = z.infer<typeof workerWorkScreenSchema>;

export type WorkerHomeScreen = z.infer<typeof workerHomeScreenSchema>;
