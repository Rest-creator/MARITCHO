import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import { type Suburb, suburbSchema } from "@/core/api/schemas";

/** Reference data is nationwide (~2.1k rows); fetch the whole set in one call
 * so client-side matching/offline caching has it all, not just a page. */
export function fetchSuburbs(): Promise<Suburb[]> {
  return apiRequest("/suburbs?limit=3000", { schema: z.array(suburbSchema) });
}
