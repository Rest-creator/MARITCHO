import { z } from "zod";

import { roleSchema } from "@/core/api/schemas/enums";
import { isoDate, uuid } from "@/core/api/schemas/primitives";

export const tokenSchema = z.object({
  access_token: z.string().min(1),
  token_type: z.string(),
});

/** Every side the account can use; `role` is the one it's in right now. */
export const userSchema = z.object({
  roles: z.array(roleSchema).optional(),
  id: uuid,
  phone: z.string(),
  role: roleSchema,
  display_name: z.string().nullable().optional(),
  is_available: z.boolean().optional(),
  travel_km: z.number().int().optional(),
  home_suburb: z.string().nullable().optional(),
  next_of_kin_phone: z.string().nullable().optional(),
  created_at: isoDate.nullable().optional(),
});

export type User = z.infer<typeof userSchema>;
