import { z } from "zod";

/** How a client can pay a worker directly. Maritcho never takes the money (ADR-016). */
export const paymentMethodSchema = z.enum(["USD", "ECOCASH"]);

export type PaymentMethod = z.infer<typeof paymentMethodSchema>;
