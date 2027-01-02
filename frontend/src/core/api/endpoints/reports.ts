import { apiRequest } from "@/core/api/http";
import { type MyReport, myReportSchema, type ReportReason } from "@/core/api/schemas/reports";
import { type WorkRef, workPath } from "@/core/api/work";

export interface ReportPersonInput {
  reason: ReportReason;
  details?: string;
  /** Which crew leader, when an order had more than one. */
  about?: string;
}

/** The report this person already made about this work, or null. */
export function fetchMyReport(work: WorkRef, personId?: string): Promise<MyReport | null> {
  const about = personId === undefined ? "" : `?about=${encodeURIComponent(personId)}`;
  return apiRequest(`${workPath(work)}/report${about}`, { schema: myReportSchema.nullable() });
}

export function reportPerson(work: WorkRef, input: ReportPersonInput): Promise<MyReport> {
  return apiRequest(`${workPath(work)}/report`, {
    method: "POST",
    body: input,
    schema: myReportSchema,
  });
}

export interface ReportContentInput {
  /** Left out for the client behind a job. */
  person_id?: string;
  job_id?: string;
  reason: ReportReason;
  details?: string;
}

/** Report a job post, a message or a profile; nobody has to be hired (ADR-019). */
export function reportContent(input: ReportContentInput): Promise<MyReport> {
  return apiRequest("/reports", { method: "POST", body: input, schema: myReportSchema });
}
