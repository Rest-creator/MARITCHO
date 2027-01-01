import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import {
  type ConversationUnread,
  conversationUnreadSchema,
  type Message,
  messageSchema,
  type MessageType,
} from "@/core/api/schemas";

export interface SendMessageInput {
  jobId: string;
  message_type: MessageType;
  body?: string;
  media_url?: string;
  duration_seconds?: number;
  latitude?: number;
  longitude?: number;
}

export function fetchMessages(jobId: string): Promise<Message[]> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/messages`, {
    schema: z.array(messageSchema),
  });
}

export function sendMessage({ jobId, ...body }: SendMessageInput): Promise<Message> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/messages`, {
    method: "POST",
    body,
    schema: messageSchema,
  });
}

export function markMessagesRead(jobId: string): Promise<void> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/messages/read`, { method: "POST" });
}

/** Unread counts and last message for every conversation, newest first. */
export function fetchUnreadSummary(signal?: AbortSignal): Promise<ConversationUnread[]> {
  return apiRequest("/messages/unread", {
    schema: z.array(conversationUnreadSchema),
    signal,
  });
}
