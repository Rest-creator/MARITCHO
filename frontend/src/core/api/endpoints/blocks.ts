import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import { type BlockedPerson, blockedPersonSchema } from "@/core/api/schemas/blocks";

/** A person, or the client behind an open job. */
export type BlockInput = { person_id: string } | { job_id: string };

export function fetchBlockedPeople(): Promise<BlockedPerson[]> {
  return apiRequest("/blocks", { schema: z.array(blockedPersonSchema) });
}

export function blockPerson(input: BlockInput): Promise<void> {
  return apiRequest("/blocks", { method: "POST", body: input });
}

export function unblockPerson(personId: string): Promise<void> {
  return apiRequest(`/blocks/${encodeURIComponent(personId)}`, { method: "DELETE" });
}
