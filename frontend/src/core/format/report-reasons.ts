import type { ReportReason } from "@/core/api/schemas";

/** Written from the side of the person reporting; staff see the same words. */
export const REPORT_REASON_LABEL: Readonly<Record<ReportReason, string>> = {
  DIDNT_PAY: "They didn't pay me",
  PAID_LESS: "They paid less than we agreed",
  NOT_THERE: "Nobody was there when I came",
  DIDNT_COME: "They didn't come",
  TOOK_MONEY: "They took money and didn't do the work",
  CHANGED_PRICE: "They asked for more than we agreed",
  UNSAFE: "I felt unsafe or was treated badly",
  OTHER: "Something else",
  OFFENSIVE: "Something rude, hateful or indecent",
  SCAM: "It looks like a scam or a fake",
};
