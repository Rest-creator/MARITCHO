import type { Grade } from "@/core/api/schemas";

export const GRADE_TIERS: readonly {
  grade: Grade;
  shortLabel: string;
  requirement: string;
}[] = [
  { grade: "REGISTERED", shortLabel: "Registered", requirement: "Account created" },
  { grade: "IDENTIFIED", shortLabel: "ID checked", requirement: "National ID photo submitted" },
  { grade: "APPRENTICE", shortLabel: "Apprentice", requirement: "ID + 1 contactable reference" },
  { grade: "JOURNEYMAN", shortLabel: "Journeyman", requirement: "1 Journeyman+ peer vouch" },
  { grade: "EXPERT", shortLabel: "Expert", requirement: "3 Journeyman+ peer vouches" },
];

export const GRADE_ORDER: Record<Grade, number> = {
  REGISTERED: 0,
  IDENTIFIED: 1,
  APPRENTICE: 2,
  JOURNEYMAN: 3,
  EXPERT: 4,
};
