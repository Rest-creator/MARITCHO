import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { fetchMyReport, reportPerson, type ReportPersonInput } from "@/core/api/endpoints";
import { type WorkRef, workPath } from "@/core/api/work";
import { queryKeys } from "@/core/query/keys";
import { SEND_NOW, sendNow } from "@/core/query/send-now";

/** Reports about a named leader are kept apart from those about the current one. */
function reportKey(work: WorkRef, personId?: string) {
  const path = workPath(work);
  return queryKeys.myReport(personId === undefined ? path : `${path}#${personId}`);
}

export function useMyReport(work: WorkRef, personId?: string) {
  return useQuery({
    queryKey: reportKey(work, personId),
    queryFn: () => fetchMyReport(work, personId),
    // Staff may have closed it since.
    staleTime: 0,
  });
}

export function useReportPerson(work: WorkRef, personId?: string) {
  const queryClient = useQueryClient();
  return useMutation({
    ...SEND_NOW,
    mutationFn: (input: ReportPersonInput) =>
      sendNow(() =>
        reportPerson(work, personId === undefined ? input : { ...input, about: personId }),
      ),
    onSuccess: (report) => queryClient.setQueryData(reportKey(work, personId), report),
  });
}
