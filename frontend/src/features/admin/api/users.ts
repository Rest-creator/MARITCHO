import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import { SEND_NOW, sendNow } from "@/core/query/send-now";
import { adminKeys } from "@/features/admin/api/keys";
import {
  adminUserDetailSchema,
  adminUserPageSchema,
  staffReportSchema,
} from "@/features/admin/api/schemas";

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

export function useAdminUsers(filters: UserFilters) {
  return useQuery({
    queryKey: adminKeys.users({ ...filters }),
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
    queryKey: adminKeys.user(userId),
    queryFn: ({ signal }) =>
      apiRequest(`/ops/users/${encodeURIComponent(userId)}`, {
        schema: adminUserDetailSchema,
        signal,
      }),
  });
}

/** Every report about one person, newest first, including the ones already dealt with. */
export function useReportsAbout(userId: string) {
  return useQuery({
    queryKey: adminKeys.reportsAbout(userId),
    queryFn: ({ signal }) =>
      apiRequest(`/ops/reports?subject_id=${encodeURIComponent(userId)}`, {
        schema: z.array(staffReportSchema),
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
    ...SEND_NOW,
    mutationFn: ({ freeze, reason }: SetFrozenInput) =>
      sendNow(() =>
        apiRequest(`/ops/users/${encodeURIComponent(userId)}/${freeze ? "freeze" : "unfreeze"}`, {
          method: "POST",
          body: { reason },
          schema: adminUserDetailSchema,
        }),
      ),
    onSuccess: async (user) => {
      queryClient.setQueryData(adminKeys.user(userId), user);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: adminKeys.allUsers }),
        queryClient.invalidateQueries({ queryKey: adminKeys.allAnalytics }),
      ]);
    },
  });
}
