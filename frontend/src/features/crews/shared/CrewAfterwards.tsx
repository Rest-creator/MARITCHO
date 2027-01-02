import type { CrewOrderDetail } from "@/core/api/schemas";
import { ReportButton } from "@/features/reports/ReportButton";
import type { ReportAbout } from "@/features/reports/ReportSheet";
import { WorkReviewCard } from "@/features/reviews/WorkReviewCard";

type Props = { order: CrewOrderDetail; about: ReportAbout };

const HIRED: ReadonlySet<CrewOrderDetail["status"]> = new Set([
  "BOOKED",
  "IN_PROGRESS",
  "COMPLETED",
]);

/** What keeps a crew job fair: reviews once it's signed off, and reporting from the booking on. */
export function CrewAfterwards({ order, about }: Props) {
  // Cancelled with a crew still on it: Maritcho ended it, and either side may report the other.
  const isEnded = order.status === "CANCELLED" && order.crew_id !== null;
  if (!HIRED.has(order.status) && !isEnded) return null;
  const work = { crewOrderId: order.id };
  const otherName =
    order.contact_name?.trim().split(/\s+/)[0] ||
    (about === "worker" ? "the crew leader" : "the client");
  return (
    <>
      {isEnded && (
        <p className="banner banner--quiet">Maritcho ended this job before it was signed off.</p>
      )}
      {order.status === "COMPLETED" && <WorkReviewCard work={work} otherName={otherName} />}
      <ReportButton work={work} about={about} otherName={otherName} />
    </>
  );
}
