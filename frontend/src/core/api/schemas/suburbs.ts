import { z } from "zod";

import { decimal } from "@/core/api/schemas/primitives";

export const suburbSchema = z.object({
  name: z.string(),
  latitude: decimal,
  longitude: decimal,
  city: z.string().nullable().optional(),
  province: z.string().nullable().optional(),
});

export type Suburb = z.infer<typeof suburbSchema>;
