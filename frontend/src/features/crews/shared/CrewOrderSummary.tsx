import { Icon } from "@/components/ui/Icon";
import type { CrewOrderDetail } from "@/core/api/schemas";
import { formatMoney } from "@/core/format/format";
import { tradeIcon } from "@/core/format/trades";
import { crewOrderTitle, crewStatusLabel } from "@/features/crews/crew-helpers";

type Props = {
  order: CrewOrderDetail;
  /** What to call the other side: "Crew leader" or "Client". */
  contactRole: string;
};

/** What the crew is for, where, the price, and who to phone. */
export function CrewOrderSummary({ order, contactRole }: Props) {
  return (
    <section className="card stack">
      <div className="row">
        <div className="icon-tile icon-tile--sm icon-tile--amber">
          <Icon name={tradeIcon(order.trade)} />
        </div>
        <div className="grow">
          <h2 style={{ fontSize: 16, fontWeight: 700 }}>{crewOrderTitle(order)}</h2>
          <div className="meta">{crewStatusLabel(order.status)}</div>
        </div>
      </div>
      {order.problem_description && <p>{order.problem_description}</p>}
      <div className="row row--tight meta meta--secondary">
        <Icon name="pin" size={16} />
        <span>
          {order.address}, {order.suburb}
          {order.landmark_narrative ? ` (${order.landmark_narrative})` : ""}
        </span>
      </div>
      {order.quote_amount !== null && (
        <div className="card__divider stack" style={{ gap: 6 }}>
          <div className="row row--between meta meta--secondary">
            <span>Work</span>
            <span>{formatMoney(order.labor_amount)}</span>
          </div>
          <div className="row row--between meta meta--secondary">
            <span>Materials</span>
            <span>{formatMoney(order.materials_amount)}</span>
          </div>
          <div className="row row--between strong">
            <span>Full price</span>
            <span>{formatMoney(order.quote_amount)}</span>
          </div>
        </div>
      )}
      {order.completion_note && <p className="meta">What was done: {order.completion_note}</p>}
      {order.contact_phone && (
        <div className="card__divider row row--between">
          <div className="grow">
            <div className="meta">{contactRole}</div>
            <div className="strong">{order.contact_name ?? "No name yet"}</div>
          </div>
          <a href={`tel:${order.contact_phone}`} className="btn btn--soft btn--sm">
            <Icon name="phone" size={16} />
            Call {order.contact_phone}
          </a>
        </div>
      )}
    </section>
  );
}
