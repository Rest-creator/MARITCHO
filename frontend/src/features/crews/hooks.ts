import {
  useMutation,
  useQuery,
  useQueryClient,
  type QueryKey,
  type UseQueryResult,
} from "@tanstack/react-query";

import {
  acceptCrewInvitation,
  bookCrew,
  cancelCrewOrder,
  declineCrewOrder,
  fetchAssignedCrewOrders,
  fetchCrewMatches,
  fetchCrewMemberships,
  fetchCrewOrder,
  fetchMyCrewOrders,
  fetchOwnCrew,
  inviteToCrew,
  leaveCrew,
  removeFromCrew,
  requestCrew,
  sendCrewPrice,
  signOffCrewOrder,
  startCrew,
  type BookCrewInput,
  type CrewPriceInput,
  type RequestCrewInput,
} from "@/core/api/endpoints";
import type {
  Crew,
  CrewMatch,
  CrewMembership,
  CrewOrder,
  CrewOrderDetail,
} from "@/core/api/schemas";
import { queryKeys } from "@/core/query/keys";
import { SEND_NOW, sendNow } from "@/core/query/send-now";

/* Reads. Other people change all of these, so they're re-checked on every visit. */

const CHANGED_BY_OTHERS = { staleTime: 0 } as const;

/** People join crews slowly, so a client waiting for one is checked for once a minute. */
const MATCH_POLL_MS = 60_000;

export function useOwnCrew(): UseQueryResult<Crew | null> {
  return useQuery({ queryKey: queryKeys.ownCrew, queryFn: fetchOwnCrew, ...CHANGED_BY_OTHERS });
}

export function useCrewMemberships(): UseQueryResult<CrewMembership[]> {
  return useQuery({
    queryKey: queryKeys.crewMemberships,
    queryFn: fetchCrewMemberships,
    ...CHANGED_BY_OTHERS,
  });
}

export function useMyCrewOrders(): UseQueryResult<CrewOrder[]> {
  return useQuery({
    queryKey: queryKeys.myCrewOrders,
    queryFn: fetchMyCrewOrders,
    ...CHANGED_BY_OTHERS,
  });
}

export function useAssignedCrewOrders(): UseQueryResult<CrewOrder[]> {
  return useQuery({
    queryKey: queryKeys.assignedCrewOrders,
    queryFn: fetchAssignedCrewOrders,
    ...CHANGED_BY_OTHERS,
  });
}

export function useCrewOrder(orderId: string): UseQueryResult<CrewOrderDetail> {
  return useQuery({
    queryKey: queryKeys.crewOrder(orderId),
    queryFn: () => fetchCrewOrder(orderId),
    ...CHANGED_BY_OTHERS,
  });
}

export function useCrewMatches(orderId: string): UseQueryResult<CrewMatch[]> {
  return useQuery({
    queryKey: queryKeys.crewMatches(orderId),
    queryFn: () => fetchCrewMatches(orderId),
    refetchInterval: MATCH_POLL_MS,
    ...CHANGED_BY_OTHERS,
  });
}

/* Actions. Sent now or not at all: a booking replayed days later would surprise everyone. */

function useCrewAction<TVariables, TData>(
  refreshes: QueryKey,
  action: (variables: TVariables) => Promise<TData>,
  refreshesIfRefused?: QueryKey,
) {
  const queryClient = useQueryClient();
  return useMutation({
    ...SEND_NOW,
    mutationFn: (variables: TVariables) => sendNow(() => action(variables)),
    // Also after a refusal: it usually means the other side changed something first.
    onSettled: () => queryClient.invalidateQueries({ queryKey: refreshes }),
    onError: () =>
      refreshesIfRefused && queryClient.invalidateQueries({ queryKey: refreshesIfRefused }),
  });
}

export const useStartCrew = () => useCrewAction(queryKeys.crews, startCrew);
export const useInviteToCrew = () => useCrewAction(queryKeys.crews, inviteToCrew);
export const useRemoveFromCrew = () => useCrewAction(queryKeys.crews, removeFromCrew);
export const useAcceptInvitation = () => useCrewAction(queryKeys.crews, acceptCrewInvitation);
export const useLeaveCrew = () => useCrewAction(queryKeys.crews, leaveCrew);

export const useRequestCrew = () =>
  useCrewAction(queryKeys.crewOrders, (input: RequestCrewInput) => requestCrew(input));
export const useBookCrew = (orderId: string) =>
  useCrewAction(
    queryKeys.crewOrders,
    (input: BookCrewInput) => bookCrew(orderId, input),
    queryKeys.crewMatches(orderId),
  );
export const useCancelCrewOrder = (orderId: string) =>
  useCrewAction(queryKeys.crewOrders, () => cancelCrewOrder(orderId));
export const useDeclineCrewOrder = (orderId: string) =>
  useCrewAction(queryKeys.crewOrders, () => declineCrewOrder(orderId));
export const useSendCrewPrice = (orderId: string) =>
  useCrewAction(queryKeys.crewOrders, (input: CrewPriceInput) => sendCrewPrice(orderId, input));
export const useSignOffCrewOrder = (orderId: string) =>
  useCrewAction(queryKeys.crewOrders, (whatWasDone: string) =>
    signOffCrewOrder(orderId, whatWasDone),
  );
