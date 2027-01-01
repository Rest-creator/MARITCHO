import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { apiRequest } from "@/core/api/http";
import { adminKeys } from "@/features/admin/api/keys";
import { analyticsSchema } from "@/features/admin/api/schemas";

export function useAnalytics(days: number) {
  return useQuery({
    queryKey: adminKeys.analytics(days),
    queryFn: ({ signal }) =>
      apiRequest(`/ops/analytics?days=${days}`, { schema: analyticsSchema, signal }),
    placeholderData: keepPreviousData,
  });
}
