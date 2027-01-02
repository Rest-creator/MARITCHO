import { z } from "zod";

import { apiRequest } from "@/core/api/http";
import {
  type Reference,
  referenceSchema,
  type ServiceArea,
  serviceAreaSchema,
  type Skill,
  skillSchema,
  type Standing,
  standingSchema,
  type Trade,
  type Vouch,
  vouchSchema,
  type WorkerProfile,
  workerProfileSchema,
  type WorkerSummary,
  workerSummarySchema,
  type WorkerVetting,
  workerVettingSchema,
  type WorkPhoto,
  workPhotoSchema,
} from "@/core/api/schemas";

export interface RegisterServiceAreaInput {
  suburb: string;
  travel_means?: string;
}

export type RegisterSkillInput = Trade | { trade: Trade; proof_url?: string };

export interface SubmitIdPhotoInput {
  id_photo_url: string;
}

export interface SubmitPoliceClearanceInput {
  police_clearance_url: string;
}

export interface AddReferenceInput {
  name: string;
  phone: string;
}

export interface VouchForWorkerInput {
  worker_id: string;
}

export function fetchSkills(): Promise<Skill[]> {
  return apiRequest("/workers/me/skills", { schema: z.array(skillSchema) });
}

export function registerSkill(input: RegisterSkillInput): Promise<Skill> {
  const body = typeof input === "string" ? { trade: input } : input;
  return apiRequest("/workers/me/skills", {
    method: "POST",
    body,
    schema: skillSchema,
  });
}

export function fetchServiceAreas(): Promise<ServiceArea[]> {
  return apiRequest("/workers/me/service-areas", { schema: z.array(serviceAreaSchema) });
}

export function registerServiceArea(input: RegisterServiceAreaInput): Promise<ServiceArea> {
  return apiRequest("/workers/me/service-areas", {
    method: "POST",
    body: input,
    schema: serviceAreaSchema,
  });
}

export function fetchStanding(): Promise<Standing> {
  return apiRequest("/workers/me/standing", { schema: standingSchema });
}

export function fetchWorkerVetting(): Promise<WorkerVetting> {
  return apiRequest("/workers/me/vetting", { schema: workerVettingSchema });
}

export function submitIdPhoto(input: SubmitIdPhotoInput): Promise<WorkerVetting> {
  return apiRequest("/workers/me/vetting/id-photo", {
    method: "POST",
    body: input,
    schema: workerVettingSchema,
  });
}

export function submitPoliceClearance(input: SubmitPoliceClearanceInput): Promise<WorkerVetting> {
  return apiRequest("/workers/me/vetting/police-clearance", {
    method: "POST",
    body: input,
    schema: workerVettingSchema,
  });
}

export function fetchReferences(): Promise<Reference[]> {
  return apiRequest("/workers/me/references", { schema: z.array(referenceSchema) });
}

export function addReference(input: AddReferenceInput): Promise<Reference> {
  return apiRequest("/workers/me/references", {
    method: "POST",
    body: input,
    schema: referenceSchema,
  });
}

export function fetchWorkPhotos(): Promise<WorkPhoto[]> {
  return apiRequest("/workers/me/work-photos", { schema: z.array(workPhotoSchema) });
}

/** Show an uploaded photo (`/media/{id}`) as evidence of completed work. */
export function addWorkPhoto(photoUrl: string): Promise<WorkPhoto> {
  return apiRequest("/workers/me/work-photos", {
    method: "POST",
    body: { photo_url: photoUrl },
    schema: workPhotoSchema,
  });
}

export function removeWorkPhoto(photoId: string): Promise<void> {
  return apiRequest(`/workers/me/work-photos/${encodeURIComponent(photoId)}`, {
    method: "DELETE",
  });
}

export function vouchForWorker(input: VouchForWorkerInput): Promise<Vouch> {
  return apiRequest("/workers/me/vouches", {
    method: "POST",
    body: input,
    schema: vouchSchema,
  });
}

export interface FetchNearbyWorkersParams {
  suburb?: string;
  trade?: Trade;
  q?: string;
}

export function fetchNearbyWorkers(
  params: FetchNearbyWorkersParams = {},
  signal?: AbortSignal,
): Promise<WorkerSummary[]> {
  const query = new URLSearchParams();
  if (params.suburb && params.suburb.trim() !== "") query.set("suburb", params.suburb.trim());
  if (params.trade) query.set("trade", params.trade);
  if (params.q && params.q.trim() !== "") query.set("q", params.q.trim());
  const qs = query.toString();
  return apiRequest(`/workers${qs ? `?${qs}` : ""}`, {
    schema: z.array(workerSummarySchema),
    signal,
  });
}

export function fetchWorkerProfile(
  workerId: string,
  suburb?: string,
  signal?: AbortSignal,
): Promise<WorkerProfile> {
  const qs = suburb && suburb.trim() !== "" ? `?suburb=${encodeURIComponent(suburb.trim())}` : "";
  return apiRequest(`/workers/${encodeURIComponent(workerId)}${qs}`, {
    schema: workerProfileSchema,
    signal,
  });
}
