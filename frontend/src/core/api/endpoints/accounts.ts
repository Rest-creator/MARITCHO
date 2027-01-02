import { apiRequest } from "@/core/api/http";
import { type User, userSchema } from "@/core/api/schemas";

export interface UpdateUserProfileInput {
  display_name?: string;
  is_available?: boolean;
  travel_km?: number;
  home_suburb?: string;
  next_of_kin_phone?: string;
  role?: "BUYER" | "WORKER";
}

export function updateUserProfile(input: UpdateUserProfileInput): Promise<User> {
  return apiRequest("/users/me", {
    method: "PATCH",
    body: input,
    schema: userSchema,
  });
}

/** Erases the signed-in person's account for good (ADR-018). */
export function deleteMyAccount(password: string): Promise<void> {
  return apiRequest("/users/me/delete", { method: "POST", body: { password } });
}
