import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import {
  type Dispute,
  disputeSchema,
  type Job,
  type JobEligibility,
  jobEligibilitySchema,
  type JobOffer,
  jobOfferSchema,
  jobSchema,
  type JobSearchResult,
  jobSearchResultSchema,
  type MatchCandidate,
  matchCandidateSchema,
  type MyJob,
  myJobSchema,
  type MyOffer,
  myOfferSchema,
  type NeededBy,
  type OpenJob,
  openJobSchema,
  type PricingMode,
  type RecordEntry,
  recordEntrySchema,
  type SkillSearchResult,
  skillSearchResultSchema,
  type Trade,
  type WorkerCheck,
} from "@/core/api/schemas";

export interface CreateJobInput {
  trade: Trade;
  suburb: string;
  address: string;
  problem_description: string;
  landmark_narrative?: string;
  latitude?: number;
  longitude?: number;
  budget_amount?: number;
  problem_photo_url?: string;
  needed_by?: NeededBy;
  pricing_mode?: PricingMode;
  required_check?: WorkerCheck | null;
}

export interface UpdateJobInput {
  jobId: string;
  trade?: Trade;
  suburb?: string;
  address?: string;
  problem_description?: string;
  landmark_narrative?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  budget_amount?: number | null;
  problem_photo_url?: string | null;
  needed_by?: NeededBy;
  pricing_mode?: PricingMode;
  required_check?: WorkerCheck | null;
}

export interface SubmitOfferInput {
  jobId: string;
  quoted_amount: number;
  availability_note?: string;
}

export interface BookJobInput {
  jobId: string;
  worker_id: string;
  currency: "USD" | "ECOCASH" | "ZWG";
}

export interface SubmitQuoteInput {
  jobId: string;
  labor_amount: number;
  materials_amount: number;
}

export interface CompleteJobInput {
  jobId: string;
  what_was_done: string;
  client_words?: string;
}

export interface RaiseDisputeInput {
  jobId: string;
  reason: string;
}

export interface RespondToDisputeInput {
  jobId: string;
  response: string;
}

export function fetchMyJobs(): Promise<MyJob[]> {
  return apiRequest("/jobs/mine", { schema: z.array(myJobSchema) });
}

export function fetchJob(jobId: string): Promise<Job> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}`, { schema: jobSchema });
}

export function fetchMatches(jobId: string): Promise<MatchCandidate[]> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/matches`, {
    schema: z.array(matchCandidateSchema),
  });
}

export function fetchRecord(jobId: string): Promise<RecordEntry> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/record`, { schema: recordEntrySchema });
}

export function fetchOpenJobs(query?: string, signal?: AbortSignal): Promise<OpenJob[]> {
  const trimmed = query?.trim() ?? "";
  const search = trimmed === "" ? "" : `?q=${encodeURIComponent(trimmed)}`;
  return apiRequest(`/jobs/open${search}`, { schema: z.array(openJobSchema), signal });
}

export interface SearchJobsParams {
  q: string;
  trade?: Trade;
  suburb?: string;
  limit?: number;
}

export function searchOpenJobs(
  params: SearchJobsParams,
  signal?: AbortSignal,
): Promise<JobSearchResult[]> {
  const query = new URLSearchParams({ q: params.q.trim() });
  if (params.trade) query.set("trade", params.trade);
  if (params.suburb) query.set("suburb", params.suburb);
  if (params.limit !== undefined) query.set("limit", String(params.limit));
  return apiRequest(`/jobs/search?${query.toString()}`, {
    schema: z.array(jobSearchResultSchema),
    signal,
  });
}

export function searchSkillsVector(
  query: string,
  signal?: AbortSignal,
): Promise<SkillSearchResult[]> {
  const params = new URLSearchParams({ q: query.trim() });
  return apiRequest(`/jobs/search/skills?${params.toString()}`, {
    schema: z.array(skillSearchResultSchema),
    signal,
  });
}

export function fetchAssignedJobs(): Promise<Job[]> {
  return apiRequest("/jobs/assigned", { schema: z.array(jobSchema) });
}

export function fetchMyOffers(): Promise<MyOffer[]> {
  return apiRequest("/jobs/my-offers", { schema: z.array(myOfferSchema) });
}

export function createJob(input: CreateJobInput): Promise<Job> {
  return apiRequest("/jobs/request", { method: "POST", body: input, schema: jobSchema });
}

export function updateJob({ jobId, ...body }: UpdateJobInput): Promise<Job> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}`, {
    method: "PATCH",
    body,
    schema: jobSchema,
  });
}

export function submitOffer({ jobId, ...body }: SubmitOfferInput): Promise<JobOffer> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/offers`, {
    method: "POST",
    body,
    schema: jobOfferSchema,
  });
}

export function bookJob({ jobId, ...body }: BookJobInput): Promise<Job> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/book`, {
    method: "POST",
    body,
    schema: jobSchema,
  });
}

export function submitQuote({ jobId, ...body }: SubmitQuoteInput): Promise<Job> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/quote`, {
    method: "POST",
    body,
    schema: jobSchema,
  });
}

export function completeJob({ jobId, ...body }: CompleteJobInput): Promise<Job> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/complete`, {
    method: "POST",
    body,
    schema: jobSchema,
  });
}

export function raiseDispute({ jobId, ...body }: RaiseDisputeInput): Promise<Dispute> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/dispute`, {
    method: "POST",
    body,
    schema: disputeSchema,
  });
}

export function fetchDisputes(jobId: string): Promise<Dispute[]> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/disputes`, {
    schema: z.array(disputeSchema),
  });
}

export function respondToDispute({ jobId, ...body }: RespondToDisputeInput): Promise<Dispute> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/dispute/respond`, {
    method: "POST",
    body,
    schema: disputeSchema,
  });
}

/** Whether the signed-in worker's skills match this job, and why not. */
export function fetchJobEligibility(jobId: string): Promise<JobEligibility> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/eligibility`, {
    schema: jobEligibilitySchema,
  });
}
