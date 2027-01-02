import type { MyBilling } from "@/core/api/schemas";
import { formatLocalPhone } from "@/core/format/format";
import { useSession } from "@/core/session/SessionProvider";

/** Where to send money for Maritcho, and how staff can tell who sent it. */
export function PayTo({ billing }: { billing: MyBilling }) {
  const { user } = useSession();
  if (billing.pay_to_phone === null) return null;
  return (
    <div className="banner banner--quiet" style={{ display: "block", lineHeight: 1.5 }}>
      <div>
        Send it by EcoCash to{" "}
        <strong style={{ color: "var(--text)", whiteSpace: "nowrap" }}>
          0{formatLocalPhone(billing.pay_to_phone)}
        </strong>
        {billing.pay_to_name === null ? "" : ` (${billing.pay_to_name})`}.
      </div>
      <div style={{ marginTop: 4 }}>
        {user?.phone
          ? `Pay from 0${formatLocalPhone(user.phone)}, the number you use on Maritcho, so we can see it's from you. `
          : ""}
        This page changes once our team has checked the payment.
      </div>
    </div>
  );
}
