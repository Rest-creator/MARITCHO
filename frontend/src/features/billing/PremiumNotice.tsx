"use client";

import Link from "next/link";

import { formatMoney } from "@/core/format/format";
import { canUsePremium, useMyBilling } from "@/features/billing/hooks";

type Props = {
  /** What the person can't do without it, as a full sentence. */
  children: string;
};

/** Says something needs Premium; shows nothing to people who can already use it. */
export function PremiumNotice({ children }: Props) {
  const billing = useMyBilling();
  if (billing.data === undefined || canUsePremium(billing.data)) return null;
  return (
    <div className="banner banner--quiet">
      <span className="grow">
        {children} Premium is {formatMoney(billing.data.premium_price)} a month.
      </span>
      <Link href="/employer/account" className="btn btn--sm">
        Get Premium
      </Link>
    </div>
  );
}
