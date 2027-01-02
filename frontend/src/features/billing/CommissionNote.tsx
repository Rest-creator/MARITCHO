import { formatMoney } from "@/core/format/format";

type Props = {
  /** Null when this work isn't charged. */
  percent: number | null | undefined;
  price: number | null;
};

/** What a worker will owe Maritcho on a price, said before they agree to it. */
export function CommissionNote({ percent, price }: Props) {
  if (percent === null || percent === undefined || percent === 0) return null;
  if (price === null || price <= 0) {
    return (
      <p className="meta">
        If you do this job, you pay Maritcho {percent}% of the full price, including materials.
      </p>
    );
  }
  const commission = Math.round(price * percent) / 100;
  return (
    <p className="meta">
      Maritcho&apos;s commission: {formatMoney(commission)} ({percent}% of {formatMoney(price)},
      including materials). You pay it after the job is finished.
    </p>
  );
}
