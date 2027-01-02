import type { BlockInput, ReportContentInput } from "@/core/api/endpoints";

/**
 * Who a report or block is about. A client is named by their job, because
 * their own name isn't public; a worker by their id, with the job if any.
 */
export type PersonTarget =
  | { about: "client"; jobId: string; personId?: string }
  | { about: "worker"; personId: string; jobId?: string };

export function blockInput(target: PersonTarget): BlockInput {
  return target.about === "client" ? { job_id: target.jobId } : { person_id: target.personId };
}

export function reportTarget(
  target: PersonTarget,
): Pick<ReportContentInput, "person_id" | "job_id"> {
  if (target.about === "client") return { job_id: target.jobId };
  return {
    person_id: target.personId,
    ...(target.jobId === undefined ? {} : { job_id: target.jobId }),
  };
}
