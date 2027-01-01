import { z } from "zod";

import { ApiError, apiRequest } from "@/core/api/http";
import {
  crewMatchSchema,
  crewMembershipSchema,
  crewOrderDetailSchema,
  crewOrderSchema,
  crewSchema,
  type Crew,
  type CrewMatch,
  type CrewMembership,
  type CrewOrder,
  type CrewOrderDetail,
} from "@/core/api/schemas/crews";
import type { Trade } from "@/core/api/schemas/enums";
import type { PaymentMethod } from "@/core/api/schemas/payments";

export interface RequestCrewInput {
  trade: Trade;
  workers_needed: number;
  suburb: string;
  address: string;
  problem_description: string;
  landmark_narrative?: string;
  latitude?: number;
  longitude?: number;
}

export interface BookCrewInput {
  crew_id: string;
  currency: PaymentMethod;
}

export interface CrewPriceInput {
  labor_amount: number;
  materials_amount: number;
}

function orderPath(orderId: string, action: string = ""): string {
  return `/crew-orders/${encodeURIComponent(orderId)}${action}`;
}

/* The crew this person leads, and crews they belong to. */

/** `null` when they haven't started a crew. */
export async function fetchOwnCrew(): Promise<Crew | null> {
  try {
    return await apiRequest("/crews/me", { schema: crewSchema });
  } catch (error: unknown) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

export function startCrew(name: string): Promise<Crew> {
  return apiRequest("/crews/me", { method: "POST", body: { name }, schema: crewSchema });
}

export function inviteToCrew(phone: string): Promise<Crew> {
  return apiRequest("/crews/me/members", { method: "POST", body: { phone }, schema: crewSchema });
}

export function removeFromCrew(workerId: string): Promise<Crew> {
  return apiRequest(`/crews/me/members/${encodeURIComponent(workerId)}`, {
    method: "DELETE",
    schema: crewSchema,
  });
}

export function fetchCrewMemberships(): Promise<CrewMembership[]> {
  return apiRequest("/crews/memberships", { schema: z.array(crewMembershipSchema) });
}

export function acceptCrewInvitation(crewId: string): Promise<void> {
  return apiRequest(`/crews/memberships/${encodeURIComponent(crewId)}/accept`, { method: "POST" });
}

/** Says no to an invitation, or leaves the crew. */
export function leaveCrew(crewId: string): Promise<void> {
  return apiRequest(`/crews/memberships/${encodeURIComponent(crewId)}`, { method: "DELETE" });
}

/* Work done by a crew. */

export function fetchMyCrewOrders(): Promise<CrewOrder[]> {
  return apiRequest("/crew-orders/mine", { schema: z.array(crewOrderSchema) });
}

export function fetchAssignedCrewOrders(): Promise<CrewOrder[]> {
  return apiRequest("/crew-orders/assigned", { schema: z.array(crewOrderSchema) });
}

export function fetchCrewOrder(orderId: string): Promise<CrewOrderDetail> {
  return apiRequest(orderPath(orderId), { schema: crewOrderDetailSchema });
}

export function fetchCrewMatches(orderId: string): Promise<CrewMatch[]> {
  return apiRequest(orderPath(orderId, "/matches"), { schema: z.array(crewMatchSchema) });
}

export function requestCrew(input: RequestCrewInput): Promise<CrewOrder> {
  return apiRequest("/crew-orders/request", {
    method: "POST",
    body: input,
    schema: crewOrderSchema,
  });
}

export function bookCrew(orderId: string, input: BookCrewInput): Promise<CrewOrder> {
  return apiRequest(orderPath(orderId, "/book"), {
    method: "POST",
    body: input,
    schema: crewOrderSchema,
  });
}

export function cancelCrewOrder(orderId: string): Promise<CrewOrder> {
  return apiRequest(orderPath(orderId, "/cancel"), { method: "POST", schema: crewOrderSchema });
}

export function declineCrewOrder(orderId: string): Promise<void> {
  return apiRequest(orderPath(orderId, "/decline"), { method: "POST" });
}

export function sendCrewPrice(orderId: string, input: CrewPriceInput): Promise<CrewOrder> {
  return apiRequest(orderPath(orderId, "/quote"), {
    method: "POST",
    body: input,
    schema: crewOrderSchema,
  });
}

export function signOffCrewOrder(orderId: string, whatWasDone: string): Promise<CrewOrder> {
  return apiRequest(orderPath(orderId, "/complete"), {
    method: "POST",
    body: { what_was_done: whatWasDone },
    schema: crewOrderSchema,
  });
}
