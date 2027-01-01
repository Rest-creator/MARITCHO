import { ApiError } from "@/core/api/http";

/**
 * Mutation options for actions that must happen now or not at all: staff
 * decisions and crew bookings. They are never queued and sent later, so a
 * failed connection is reported as "not sent" and the person tries again.
 */
export const SEND_NOW = { networkMode: "always", retry: false } as const;

export async function sendNow<T>(request: () => Promise<T>): Promise<T> {
  try {
    return await request();
  } catch (error: unknown) {
    if (error instanceof ApiError && error.isNetwork) {
      throw new ApiError("That didn't send. Check your connection and try again.", error.status);
    }
    throw error;
  }
}
