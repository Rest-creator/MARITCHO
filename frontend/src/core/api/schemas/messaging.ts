import { z } from "zod";

import { messageTypeSchema } from "@/core/api/schemas/enums";
import { isoDate, nullableDecimal, uuid } from "@/core/api/schemas/primitives";

export const conversationUnreadSchema = z.object({
  job_id: uuid,
  unread_count: z.number().int().nonnegative(),
  last_message_at: isoDate.nullable(),
  last_message_preview: z.string().nullable(),
  last_sender_id: uuid.nullable(),
});

export const messageSchema = z.object({
  id: uuid,
  job_id: uuid,
  sender_id: uuid,
  message_type: messageTypeSchema,
  body: z.string().nullable(),
  media_url: z.string().nullable(),
  duration_seconds: z.number().int().nullable(),
  latitude: nullableDecimal,
  longitude: nullableDecimal,
  created_at: isoDate,
  read_at: isoDate.nullable(),
});

export type Message = z.infer<typeof messageSchema>;

export type ConversationUnread = z.infer<typeof conversationUnreadSchema>;
