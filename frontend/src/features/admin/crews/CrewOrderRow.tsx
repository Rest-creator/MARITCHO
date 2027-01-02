import { formatMoney } from "@/core/format/format";
import { tradeLabel } from "@/core/format/trades";
import type { StaffCrewOrder } from "@/features/admin/api/crews";
import { formatFullDate } from "@/features/admin/shared/admin-format";
import { EndWork } from "@/features/admin/shared/EndWork";
import { PersonLine } from "@/features/admin/shared/PersonLine";

const STATUS: Record<StaffCrewOrder["status"], string> = {
  REQUESTED: "Looking for a crew",
  MATCHED: "Looking for a crew",
  BOOKED: "Booked, no price yet",
  IN_PROGRESS: "In progress",
  COMPLETED: "Done",
  CANCELLED: "Cancelled",
};

type Props = { order: StaffCrewOrder };

/** One crew job with both people to phone. */
export function CrewOrderRow({ order }: Props) {
  return (
    <article className="card stack" style={{ gap: 10 }}>
      <div className="row row--between">
        <h2 className="section-title">
          {order.workers_needed} × {tradeLabel(order.trade)} in {order.suburb}
        </h2>
        <span className="badge">{STATUS[order.status]}</span>
      </div>
      <p className="meta">
        {order.created_at ? `Asked ${formatFullDate(order.created_at)}` : ""}
        {order.quote_amount !== null && order.currency !== null
          ? ` · ${formatMoney(order.quote_amount, order.currency)}`
          : ""}
      </p>
      <PersonLine
        role="Client"
        id={order.buyer_id}
        name={order.buyer_name}
        phone={order.buyer_phone}
      />
      {order.lead_phone !== null && (
        <PersonLine
          role={`Leads ${order.crew_name ?? "the crew"}`}
          name={order.lead_name}
          phone={order.lead_phone}
        />
      )}
      {order.declined_crews.map((crew) => (
        <PersonLine
          key={crew.lead_id}
          role={`Turned it down${crew.crew_name ? ` (${crew.crew_name})` : ""}`}
          id={crew.lead_id}
          name={crew.lead_name}
          phone={crew.lead_phone}
        />
      ))}
      {(order.status === "BOOKED" || order.status === "IN_PROGRESS") && (
        <EndWork path={`/ops/crew-orders/${encodeURIComponent(order.id)}`} />
      )}
    </article>
  );
}
