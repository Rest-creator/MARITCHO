import { z } from "zod";

export const roleSchema = z.enum(["BUYER", "WORKER", "OPS", "AGGREGATOR"]);

/** Mirrors the backend's TradeEnum: a trade missing here makes the whole response unreadable. */
export const tradeSchema = z.enum([
  "PLUMBING",
  "ELECTRICAL",
  "SOLAR",
  "WELDING",
  "BUILDING",
  "APPLIANCE_REPAIR",
  "GARDENING",
  "CARPENTRY",
  "PAINTING",
  "TILING",
  "ROOFING",
  "GENERAL_MAINTENANCE",
  "FARM_WORK",
  "TRENCHING",
  "HOUSE_HELP",
  "LAUNDRY",
  "DOG_WALKING",
  "MECHANIC",
  "PANEL_BEATING",
  "CAR_WASH",
]);

export const gradeSchema = z.enum([
  "REGISTERED",
  "IDENTIFIED",
  "APPRENTICE",
  "JOURNEYMAN",
  "EXPERT",
]);

export const currencySchema = z.enum(["USD", "ECOCASH", "ZWG"]);

export const distanceBandSchema = z.enum(["SAME_SUBURB", "NEARBY", "MODERATE", "FAR"]);

export const jobStatusSchema = z.enum([
  "REQUESTED",
  "MATCHED",
  "BOOKED",
  "IN_PROGRESS",
  "DISPUTED",
  "COMPLETED",
  "CANCELLED",
]);

export const messageTypeSchema = z.enum(["TEXT", "VOICE_NOTE", "PHOTO", "LOCATION"]);

export const neededBySchema = z.enum(["TODAY", "THIS_WEEK", "FLEXIBLE"]);

export const pricingModeSchema = z.enum(["FIXED", "NEGOTIABLE", "AFTER_VISIT"]);

export const reviewTagSchema = z.enum([
  "CLEAN",
  "ON_TIME",
  "PROFESSIONAL",
  "GOOD_COMMUNICATION",
  "QUALITY_WORK",
  "FAIR_PRICE",
  "RELIABLE",
  // Worker -> client (two-way reviews, ADR-011).
  "PAID_ON_TIME",
  "JOB_AS_DESCRIBED",
  "RESPECTFUL",
  "SAFE_WORKPLACE",
]);

export const reviewDirectionSchema = z.enum(["BUYER_TO_WORKER", "WORKER_TO_BUYER"]);

export const verificationStatusSchema = z.enum(["PENDING", "VERIFIED", "REJECTED"]);

export type Role = z.infer<typeof roleSchema>;

export type Trade = z.infer<typeof tradeSchema>;

export type Grade = z.infer<typeof gradeSchema>;

export type DistanceBand = z.infer<typeof distanceBandSchema>;

export type JobStatus = z.infer<typeof jobStatusSchema>;

export type MessageType = z.infer<typeof messageTypeSchema>;

export type NeededBy = z.infer<typeof neededBySchema>;

export type PricingMode = z.infer<typeof pricingModeSchema>;

export type ReviewTag = z.infer<typeof reviewTagSchema>;

export type ReviewDirection = z.infer<typeof reviewDirectionSchema>;

/** A check a Premium employer can ask for (ADR-017). */
export const workerCheckSchema = z.enum(["ID", "POLICE"]);

export type WorkerCheck = z.infer<typeof workerCheckSchema>;
