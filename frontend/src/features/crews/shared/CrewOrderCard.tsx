import Link from "next/link";

import { Icon } from "@/components/ui/Icon";
import type { CrewOrder } from "@/core/api/schemas";
import { formatMoney, formatRelativeTime } from "@/core/format/format";
import { tradeIcon } from "@/core/format/trades";
import { crewOrderStage, crewOrderTitle, crewStatusLabel } from "@/features/crews/crew-helpers";

type Props = { order: CrewOrder; href: string };

/** One crew job in a list, for the client or the crew's leader. */
export function CrewOrderCard({ order, href }: Props) {
  const isOpen = crewOrderStage(order) === "open";
  return (
    <Link href={href} className="card">
      <div className="row">
        <div className="icon-tile icon-tile--sm icon-tile--amber">
          <Icon name={tradeIcon(order.trade)} />
        </div>
        <div className="grow">
          <div style={{ fontSize: 15, fontWeight: 700 }}>{crewOrderTitle(order)}</div>
          <div className="meta">
            {order.suburb} · Asked {formatRelativeTime(order.created_at)}
          </div>
        </div>
        <span className={isOpen ? "badge badge--amber" : "badge badge--emerald"}>
          {crewStatusLabel(order.status)}
        </span>
      </div>
      {order.quote_amount !== null && (
        <div className="card__divider meta meta--secondary">
          Price {formatMoney(order.quote_amount)}
        </div>
      )}
    </Link>
  );
}
