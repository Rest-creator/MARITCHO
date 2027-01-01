import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { fetchMyReport, reportPerson, type ReportPersonInput } from "@/core/api/endpoints";
import { type WorkRef, workPath } from "@/core/api/work";
import { queryKeys } from "@/core/query/keys";
import { SEND_NOW, sendNow } from "@/core/query/send-now";

export function useMyReport(work: WorkRef) {
  return useQuery({
    queryKey: queryKeys.myReport(workPath(work)),
    queryFn: () => fetchMyReport(work),
    // Staff may have closed it since.
    staleTime: 0,
  });
}

export function useReportPerson(work: WorkRef) {
  const queryClient = useQueryClient();
  return useMutation({
    ...SEND_NOW,
    mutationFn: (input: ReportPersonInput) => sendNow(() => reportPerson(work, input)),
    onSuccess: (report) => queryClient.setQueryData(queryKeys.myReport(workPath(work)), report),
  });
}
