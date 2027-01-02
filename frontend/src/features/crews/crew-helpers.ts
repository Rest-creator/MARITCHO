import type { CrewOrder, CrewOrderStatus } from "@/core/api/schemas";
import { tradeLabel } from "@/core/format/trades";

export type CrewOrderStage = "open" | "active" | "done";

const STAGES: Record<CrewOrderStatus, CrewOrderStage> = {
  REQUESTED: "open",
  MATCHED: "open",
  BOOKED: "active",
  IN_PROGRESS: "active",
  COMPLETED: "done",
  CANCELLED: "done",
};

const STATUS_LABELS: Record<CrewOrderStatus, string> = {
  REQUESTED: "Choose a crew",
  MATCHED: "Choose a crew",
  BOOKED: "Booked",
  IN_PROGRESS: "In progress",
  COMPLETED: "Done",
  CANCELLED: "Cancelled",
};

export function crewOrderStage(order: Pick<CrewOrder, "status">): CrewOrderStage {
  return STAGES[order.status];
}

export function crewStatusLabel(status: CrewOrderStatus): string {
  return STATUS_LABELS[status];
}

export function crewOrderTitle(order: Pick<CrewOrder, "trade" | "workers_needed">): string {
  return `${tradeLabel(order.trade)} crew of ${order.workers_needed}`;
}

export const MIN_CREW = 2;
export const MAX_CREW = 1000;

/** How many workers were typed, or null if it isn't a crew. */
export function parseCrewSize(raw: string): number | null {
  const size = Number(raw);
  return Number.isInteger(size) && size >= MIN_CREW && size <= MAX_CREW ? size : null;
}
