"use client";

import Link from "next/link";

import { formatMoney } from "@/core/format/format";
import { useMyBilling } from "@/features/billing/hooks";

/** Tells a worker why new jobs are closed to them, before they try. */
export function BlockedNotice() {
  const billing = useMyBilling();
  if (!billing.data?.is_blocked) return null;
  return (
    <div className="banner banner--amber" role="status">
      <span className="grow">
        You owe Maritcho {formatMoney(billing.data.owed)} in commission. Pay it to take new jobs.
        Jobs you already have carry on as normal.
      </span>
      <Link href="/worker/account" className="btn btn--sm">
        How to pay
      </Link>
    </div>
  );
}
