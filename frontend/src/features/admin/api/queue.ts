import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import { SEND_NOW, sendNow } from "@/core/query/send-now";
import { adminKeys } from "@/features/admin/api/keys";
import {
  openDisputeSchema,
  pendingDocumentSchema,
  reportedReviewSchema,
  staffReportSchema,
} from "@/features/admin/api/schemas";

export function usePendingDocuments() {
  return useQuery({
    queryKey: adminKeys.queue("documents"),
    queryFn: ({ signal }) =>
      apiRequest("/ops/vetting/pending", { schema: z.array(pendingDocumentSchema), signal }),
  });
}

export function useOpenReports() {
  return useQuery({
    queryKey: adminKeys.queue("reports"),
    queryFn: ({ signal }) =>
      apiRequest("/ops/reports", { schema: z.array(staffReportSchema), signal }),
  });
}

export function useReportedReviews() {
  return useQuery({
    queryKey: adminKeys.queue("reviews"),
    queryFn: ({ signal }) =>
      apiRequest("/ops/reviews/reported", { schema: z.array(reportedReviewSchema), signal }),
  });
}

export function useOpenDisputes() {
  return useQuery({
    queryKey: adminKeys.queue("disputes"),
    queryFn: ({ signal }) =>
      apiRequest("/ops/disputes", { schema: z.array(openDisputeSchema), signal }),
  });
}

/**
 * Sends one staff decision, then refreshes every admin list and count. It stays
 * pending until they are fresh; `onSaved` runs as soon as the decision is saved.
 */
export function useDecision(path: string, onSaved?: () => void) {
  const queryClient = useQueryClient();
  return useMutation({
    ...SEND_NOW,
    mutationFn: (body: Record<string, string>): Promise<void> =>
      sendNow(() => apiRequest(path, { method: "POST", body })),
    onSuccess: onSaved,
    onSettled: () => queryClient.invalidateQueries({ queryKey: adminKeys.all }),
  });
}
