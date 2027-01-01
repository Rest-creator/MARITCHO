import { apiRequest } from "@/core/api/http";
import { type MyReport, myReportSchema, type ReportReason } from "@/core/api/schemas/reports";
import { type WorkRef, workPath } from "@/core/api/work";

export interface ReportPersonInput {
  reason: ReportReason;
  details?: string;
}

/** The report this person already made about this work, or null. */
export function fetchMyReport(work: WorkRef): Promise<MyReport | null> {
  return apiRequest(`${workPath(work)}/report`, { schema: myReportSchema.nullable() });
}

export function reportPerson(work: WorkRef, input: ReportPersonInput): Promise<MyReport> {
  return apiRequest(`${workPath(work)}/report`, {
    method: "POST",
    body: input,
    schema: myReportSchema,
  });
}
