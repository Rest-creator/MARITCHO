import { useQuery, type UseQueryResult } from "@tanstack/react-query";

import { fetchMyBilling, fetchMyCommission, fetchSpending } from "@/core/api/endpoints";
import type { CommissionEntry, MyBilling, SpendingLine } from "@/core/api/schemas";
import { queryKeys } from "@/core/query/keys";

/** Staff record payments and clients sign jobs off, so this is re-checked on every visit. */
export function useMyBilling(): UseQueryResult<MyBilling> {
  return useQuery({ queryKey: queryKeys.myBilling, queryFn: fetchMyBilling, staleTime: 0 });
}

export function useMyCommission(isEnabled: boolean): UseQueryResult<CommissionEntry[]> {
  return useQuery({
    queryKey: queryKeys.myCommission,
    queryFn: fetchMyCommission,
    enabled: isEnabled,
    staleTime: 0,
  });
}

export function useSpending(month: string): UseQueryResult<SpendingLine[]> {
  return useQuery({ queryKey: queryKeys.spending(month), queryFn: () => fetchSpending(month) });
}

/**
 * Whether Premium features are open to this person. Everyone has them until
 * Maritcho starts selling Premium; if the answer didn't load, the server decides.
 */
export function canUsePremium(billing: MyBilling | undefined): boolean {
  return billing === undefined || !billing.is_live || billing.premium_until !== null;
}
