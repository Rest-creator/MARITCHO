import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import {
  currencySchema,
  gradeSchema,
  jobStatusSchema,
  normalizeIsoDate,
  roleSchema,
  tradeSchema,
} from "@/core/api/schemas";
import { queryKeys } from "@/core/query/keys";

/* The admin side's contract (ADR-014): backend/app/apps/admin/interface_adapters/schemas.py. */

const count = z.number().int();
const isoDate = z.string().transform(normalizeIsoDate);
const reviewStatus = z.enum(["PENDING", "VERIFIED", "REJECTED"]).nullable();

export const analyticsSchema = z.object({
  days: count,
  users: z.object({
    total: count,
    hiring: count,
    working: count,
    both: count,
    staff: count,
    frozen: count,
  }),
  signups: count,
  signups_previous: count,
  signups_by_day: z.array(z.object({ day: z.string(), count })),
  active_people: count,
  jobs: z.object({
    posted: count,
    got_offer: count,
    hired: count,
    completed: count,
    cancelled: count,
    hired_through_offer: count,
    hired_picked_by_client: count,
  }),
  jobs_posted_previous: count,
  completed_value: z.array(z.object({ currency: currencySchema, amount: z.coerce.number() })),
  trades: z.array(z.object({ trade: tradeSchema, posted: count, hired: count })),
  top_workers: z.array(
    z.object({
      worker_id: z.string(),
      display_name: z.string().nullable(),
      jobs_won: count,
      jobs_completed: count,
      through_offer: count,
    }),
  ),
  waiting: z.object({
    identity_documents: count,
    reported_reviews: count,
    open_disputes: count,
  }),
});

const adminUserSchema = z.object({
  id: z.string(),
  phone: z.string(),
  display_name: z.string().nullable(),
  roles: z.array(roleSchema),
  home_suburb: z.string().nullable(),
  created_at: isoDate.nullable(),
  frozen_at: isoDate.nullable(),
  jobs_posted: count,
  jobs_won: count,
});

export const adminUserPageSchema = z.object({ total: count, users: z.array(adminUserSchema) });

export const adminUserDetailSchema = z.object({
  summary: adminUserSchema,
  trades: z.array(tradeSchema),
  grade: gradeSchema.nullable(),
  id_status: reviewStatus,
  police_clearance_status: reviewStatus,
  rating_average: z.number().nullable(),
  rating_count: count,
  offers_sent: count,
  jobs_completed_as_worker: count,
  jobs_completed_as_client: count,
  disputes: count,
  active_jobs: count,
  recent_jobs: z.array(
    z.object({
      job_id: z.string(),
      trade: tradeSchema,
      suburb: z.string(),
      status: jobStatusSchema,
      created_at: isoDate.nullable(),
      is_worker: z.boolean(),
      hired_through: z.enum(["OFFER", "PICKED_BY_CLIENT"]).nullable(),
    }),
  ),
  actions: z.array(
    z.object({
      action: z.enum(["FREEZE", "UNFREEZE"]),
      reason: z.string(),
      actor_name: z.string().nullable(),
      created_at: isoDate,
    }),
  ),
});

export type Analytics = z.output<typeof analyticsSchema>;
export type AdminUser = z.output<typeof adminUserSchema>;
export type AdminUserDetail = z.output<typeof adminUserDetailSchema>;

export type UserTypeFilter = "" | "HIRING" | "WORKING" | "STAFF";
export type UserStatusFilter = "" | "ACTIVE" | "FROZEN";

export interface UserFilters {
  q: string;
  type: UserTypeFilter;
  status: UserStatusFilter;
  offset: number;
}

export const USERS_PER_PAGE = 50;

export function usersQueryString({ q, type, status, offset }: UserFilters): string {
  const params = new URLSearchParams({ limit: String(USERS_PER_PAGE), offset: String(offset) });
  if (q.trim() !== "") params.set("q", q.trim());
  if (type !== "") params.set("type", type);
  if (status !== "") params.set("status", status);
  return params.toString();
}

export function useAnalytics(days: number) {
  return useQuery({
    queryKey: queryKeys.adminAnalytics(days),
    queryFn: ({ signal }) =>
      apiRequest(`/ops/analytics?days=${days}`, { schema: analyticsSchema, signal }),
    placeholderData: keepPreviousData,
  });
}

export function useAdminUsers(filters: UserFilters) {
  return useQuery({
    queryKey: queryKeys.adminUsers({ ...filters }),
    queryFn: ({ signal }) =>
      apiRequest(`/ops/users?${usersQueryString(filters)}`, {
        schema: adminUserPageSchema,
        signal,
      }),
    placeholderData: keepPreviousData,
  });
}

export function useAdminUser(userId: string) {
  return useQuery({
    queryKey: queryKeys.adminUser(userId),
    queryFn: ({ signal }) =>
      apiRequest(`/ops/users/${encodeURIComponent(userId)}`, {
        schema: adminUserDetailSchema,
        signal,
      }),
  });
}

interface SetFrozenInput {
  freeze: boolean;
  reason: string;
}

export function useSetFrozen(userId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    // Fail straight away when offline: a freeze must never be queued and sent later unnoticed.
    networkMode: "always",
    retry: false,
    mutationFn: ({ freeze, reason }: SetFrozenInput) =>
      apiRequest(`/ops/users/${encodeURIComponent(userId)}/${freeze ? "freeze" : "unfreeze"}`, {
        method: "POST",
        body: { reason },
        schema: adminUserDetailSchema,
      }),
    onSuccess: async (user) => {
      queryClient.setQueryData(queryKeys.adminUser(userId), user);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["admin", "users"] }),
        queryClient.invalidateQueries({ queryKey: ["admin", "analytics"] }),
      ]);
    },
  });
}
