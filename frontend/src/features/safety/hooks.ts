import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  blockPerson,
  fetchBlockedPeople,
  reportContent,
  unblockPerson,
  type BlockInput,
  type ReportContentInput,
} from "@/core/api/endpoints";
import { queryKeys } from "@/core/query/keys";
import { SEND_NOW, sendNow } from "@/core/query/send-now";

export function useBlockedPeople() {
  return useQuery({ queryKey: queryKeys.blockedPeople, queryFn: fetchBlockedPeople });
}

/** Jobs, offers, workers, crews and chats can all change, so everything is read again. */
function useRefreshEverything() {
  const queryClient = useQueryClient();
  return () => void queryClient.invalidateQueries();
}

export function useBlockPerson() {
  return useMutation({
    ...SEND_NOW,
    mutationFn: (input: BlockInput) => sendNow(() => blockPerson(input)),
    onSuccess: useRefreshEverything(),
  });
}

export function useUnblockPerson() {
  return useMutation({
    ...SEND_NOW,
    mutationFn: (personId: string) => sendNow(() => unblockPerson(personId)),
    onSuccess: useRefreshEverything(),
  });
}

export function useReportContent() {
  return useMutation({
    ...SEND_NOW,
    mutationFn: (input: ReportContentInput) => sendNow(() => reportContent(input)),
  });
}
