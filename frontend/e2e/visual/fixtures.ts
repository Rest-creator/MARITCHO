import type { Page, Route } from "@playwright/test";

import type {
  ConversationUnread,
  MatchCandidate,
  Message,
  MyJob,
  MyOffer,
  OpenJob,
  ServiceArea,
  Skill,
  Standing,
  Suburb,
  User,
  WorkerProfile,
} from "../../src/core/api/schemas";

/*
 * A small, fixed world for screenshots: one buyer, one worker, a few jobs
 * in Bulawayo. Every id and time is a constant, so a screenshot only
 * changes when the UI does.
 */

/** Tuesday 14 Oct 2026, 09:30 in Harare — "Good morning". */
export const NOW = new Date("2026-10-14T07:30:00Z");

function minutesAgo(minutes: number): string {
  return new Date(NOW.getTime() - minutes * 60_000).toISOString();
}

export const BUYER: User = { id: "buyer-1", phone: "+263771234567", role: "BUYER" };
export const WORKER: User = { id: "worker-1", phone: "+263782345678", role: "WORKER" };

export const PROFILE = {
  BUYER: { name: "Rudo Ncube", phone: BUYER.phone, lastSuburb: "Hillside", lastAddress: "" },
  WORKER: { name: "Tendai Moyo", phone: WORKER.phone, homeSuburb: "Hillside", travelKm: 10 },
} as const;

const SUBURBS: Suburb[] = [
  { name: "Hillside", latitude: -20.185, longitude: 28.63 },
  { name: "Kumalo", latitude: -20.175, longitude: 28.645 },
  { name: "Njube", latitude: -20.197, longitude: 28.542 },
  { name: "Suburbs", latitude: -20.145, longitude: 28.6 },
];

function job(overrides: Partial<MyJob> & Pick<MyJob, "id" | "status">): MyJob {
  return {
    buyer_id: BUYER.id,
    worker_id: null,
    trade: "PLUMBING",
    suburb: "Hillside",
    address: "14 Harrow Rd",
    landmark_narrative: "Blue gate opposite the church",
    latitude: null,
    longitude: null,
    problem_description: "Kitchen sink is leaking under the basin\nNeeded: Today",
    problem_photo_url: null,
    budget_amount: 40,
    currency: "USD",
    labor_amount: null,
    materials_amount: null,
    quote_amount: null,
    created_at: minutesAgo(25),
    updated_at: minutesAgo(25),
    offer_count: 0,
    ...overrides,
  };
}

export const OPEN_JOB_ID = "job-open";
export const LIVE_JOB_ID = "job-live";
export const EXPERT_ID = "worker-expert";

export const OPEN_JOB = job({ id: OPEN_JOB_ID, status: "MATCHED", offer_count: 2 });
const LIVE_JOB = job({
  id: LIVE_JOB_ID,
  status: "IN_PROGRESS",
  worker_id: WORKER.id,
  trade: "ELECTRICAL",
  suburb: "Kumalo",
  address: "7 Fife St",
  landmark_narrative: null,
  problem_description: "Lights keep tripping in the lounge\nNeeded: This week",
  budget_amount: null,
  labor_amount: 35,
  materials_amount: 10,
  quote_amount: 45,
  problem_photo_url: "/media/lounge-switch.jpg",
  created_at: minutesAgo(60 * 26),
  updated_at: minutesAgo(40),
});
const BOOKED_JOB = job({
  id: "job-booked",
  status: "BOOKED",
  worker_id: WORKER.id,
  trade: "PLUMBING",
  suburb: "Njube",
  address: "22 Lobengula St",
  problem_description: "Geyser is dripping from the overflow pipe\nNeeded: Today",
  budget_amount: 60,
  problem_photo_url: "/media/geyser.jpg",
  created_at: minutesAgo(90),
  updated_at: minutesAgo(15),
});
const DONE_JOB = job({
  id: "job-done",
  status: "COMPLETED",
  worker_id: WORKER.id,
  trade: "SOLAR",
  suburb: "Suburbs",
  problem_description: "Solar inverter keeps beeping at night",
  labor_amount: 50,
  materials_amount: 0,
  quote_amount: 50,
  created_at: minutesAgo(60 * 24 * 5),
  updated_at: minutesAgo(60 * 24 * 4),
});

const MATCHES: MatchCandidate[] = [
  {
    worker_id: EXPERT_ID,
    suburb: "Hillside",
    travel_means: "Kombi",
    distance_band: "SAME_SUBURB",
    distance_km: 0.8,
    grade: "EXPERT",
    on_time_rate: 96,
    dispute_rate: 2,
    fill_rate: 91,
    jobs_completed: 48,
    reason: "SAME_SUBURB; grade EXPERT",
    quoted_amount: 40,
    availability_note: "Can come at 2pm",
    quoted_at: minutesAgo(10),
  },
  {
    worker_id: "worker-journeyman",
    suburb: "Kumalo",
    travel_means: null,
    distance_band: "NEARBY",
    distance_km: 2.4,
    grade: "JOURNEYMAN",
    on_time_rate: 88,
    dispute_rate: 5,
    fill_rate: 80,
    jobs_completed: 12,
    reason: "NEARBY; grade JOURNEYMAN",
    quoted_amount: 35,
    availability_note: "Tomorrow morning",
    quoted_at: minutesAgo(5),
  },
  {
    worker_id: "worker-new",
    suburb: "Njube",
    travel_means: null,
    distance_band: "MODERATE",
    distance_km: 6.1,
    grade: "REGISTERED",
    on_time_rate: 0,
    dispute_rate: 0,
    fill_rate: 0,
    jobs_completed: 0,
    reason: "MODERATE; grade REGISTERED",
    quoted_amount: null,
    availability_note: null,
    quoted_at: null,
  },
];

const OPEN_JOBS: OpenJob[] = [
  {
    job_id: OPEN_JOB_ID,
    trade: "PLUMBING",
    suburb: "Hillside",
    budget_amount: 40,
    problem_description: OPEN_JOB.problem_description,
    created_at: OPEN_JOB.created_at,
    distance_band: "SAME_SUBURB",
    distance_km: 0.8,
  },
  {
    job_id: "job-open-2",
    trade: "ELECTRICAL",
    suburb: "Kumalo",
    budget_amount: null,
    problem_description: "Plug points in the kitchen stopped working\nNeeded: This week",
    created_at: minutesAgo(120),
    distance_band: "NEARBY",
    distance_km: 2.4,
  },
];

const MY_OFFERS: MyOffer[] = [
  {
    id: "offer-1",
    job_id: "job-open-2",
    quoted_amount: 25,
    availability_note: "Tomorrow at 9am",
    created_at: minutesAgo(30),
    updated_at: minutesAgo(30),
    job_trade: "ELECTRICAL",
    job_suburb: "Kumalo",
    job_status: "MATCHED",
  },
];

function message(id: string, sender: User, minutes: number, body: string): Message {
  return {
    id,
    job_id: LIVE_JOB_ID,
    sender_id: sender.id,
    message_type: "TEXT",
    body,
    media_url: null,
    duration_seconds: null,
    latitude: null,
    longitude: null,
    created_at: minutesAgo(minutes),
    read_at: minutesAgo(minutes - 1),
  };
}

const MESSAGES: Message[] = [
  message("m1", BUYER, 50, "Hi, the gate code is 1234. Dogs are friendly."),
  message("m2", WORKER, 48, "Thanks. I'll be there in 20 minutes."),
  message(
    "m3",
    WORKER,
    41,
    "Found it — a burnt wire on the lounge circuit. $35 labour + $10 parts.",
  ),
  message("m4", BUYER, 40, "Okay, go ahead."),
];

const SKILLS: Skill[] = [
  { id: "skill-1", worker_id: WORKER.id, trade: "PLUMBING", grade: "JOURNEYMAN", proof_url: null },
  { id: "skill-2", worker_id: WORKER.id, trade: "ELECTRICAL", grade: null, proof_url: null },
];

const SERVICE_AREAS: ServiceArea[] = [
  { id: "area-1", worker_id: WORKER.id, suburb: "Hillside", travel_means: null },
];

const EXPERT_PROFILE: WorkerProfile = {
  worker_id: EXPERT_ID,
  display_name: null,
  suburb: "Hillside",
  trades: ["PLUMBING"],
  proof_urls: [],
  grade: "EXPERT",
  on_time_rate: 97,
  dispute_rate: 1,
  fill_rate: 95,
  jobs_completed: 41,
  is_available: true,
  travel_km: 20,
  service_areas: ["Hillside"],
  reference_count: 2,
  recent_work: [],
  work_photo_urls: ["/media/work-1", "/media/work-2", "/media/work-3"],
};

const STANDING: Standing = {
  worker_id: WORKER.id,
  grade: "JOURNEYMAN",
  on_time_rate: 92,
  dispute_rate: 3,
  fill_rate: 85,
  jobs_completed: 14,
  is_frozen: false,
};

type Who = "BUYER" | "WORKER" | null;

/** A stubbed answer: a JSON body, or a status with an optional body. */
export type Reply = { status: number; json?: unknown } | { json: unknown };

const CLIENT_REVIEWS = {
  summary: {
    count: 4,
    average: 4.5,
    score: 4.2,
    is_new: false,
    tag_counts: { PAID_ON_TIME: 4, JOB_AS_DESCRIBED: 3 },
  },
  reviews: [
    {
      id: "5f0c9a1e-2b3d-4c5e-8f60-718293a4b5c6",
      direction: "WORKER_TO_BUYER",
      rating: 5,
      tags: ["PAID_ON_TIME", "JOB_AS_DESCRIBED"],
      comment: "Paid in cash the same day, and the job was as described.",
      reviewer_name: "Tendai",
      reviewer_suburb: "Nkulumane",
      trade: "ELECTRICAL",
      created_at: "2026-11-01T10:00:00Z",
      had_dispute: false,
      reply: null,
      replied_at: null,
    },
  ],
};

function ok(json: unknown): Reply {
  return { json };
}

function responsesFor(who: Who): Record<string, Reply> {
  const user = who === "BUYER" ? BUYER : who === "WORKER" ? WORKER : null;
  return {
    "GET session": ok(user),
    "PATCH users/me": ok(user ?? BUYER),
    "GET suburbs": ok(SUBURBS),
    "GET jobs/mine": ok([OPEN_JOB, LIVE_JOB, DONE_JOB]),
    [`GET jobs/${OPEN_JOB_ID}`]: ok(OPEN_JOB),
    [`GET jobs/${LIVE_JOB_ID}`]: ok(LIVE_JOB),
    [`POST jobs/${LIVE_JOB_ID}/review`]: { status: 201, json: {} },
    [`GET jobs/${OPEN_JOB_ID}/matches`]: ok(MATCHES),
    [`GET jobs/${LIVE_JOB_ID}/messages`]: ok(MESSAGES),
    [`POST jobs/${LIVE_JOB_ID}/messages/read`]: { status: 204 },
    "GET jobs/open": ok(OPEN_JOBS),
    "GET jobs/search": ok([]),
    "GET jobs/search/skills": ok([]),
    "GET jobs/assigned": ok([BOOKED_JOB, LIVE_JOB, DONE_JOB]),
    "GET jobs/my-offers": ok(MY_OFFERS),
    "GET workers/me/skills": ok(SKILLS),
    "GET workers/me/service-areas": ok(SERVICE_AREAS),
    "GET workers/me/standing": ok(STANDING),
    "GET workers/me/references": ok([]),
    "GET workers/me/work-photos": ok([]),
    [`GET workers/${EXPERT_ID}`]: ok(EXPERT_PROFILE),
    [`GET workers/${WORKER.id}`]: ok({
      ...EXPERT_PROFILE,
      worker_id: WORKER.id,
      display_name: "Tendai Moyo",
    }),
    // Two-way reviews (ADR-011): what workers said about this job's client.
    "GET jobs/job-open-2/client-reviews": ok(CLIENT_REVIEWS),
    [`GET workers/${EXPERT_ID}/reviews`]: ok(CLIENT_REVIEWS),
    // Screen bundles (ADR-009 phase 2), built from the same world.
    "GET screens/worker-work": ok({
      standing: STANDING,
      offers: MY_OFFERS,
      assigned: [BOOKED_JOB, LIVE_JOB, DONE_JOB],
    }),
    "GET screens/worker-home": ok({ skills: SKILLS, open_jobs: OPEN_JOBS, offers: MY_OFFERS }),
    // The world as designed: uploads exist (POST-only route → 405 on GET).
    "GET media": { status: 405, json: { detail: "Method Not Allowed" } },
    "GET messages/unread": ok([] as ConversationUnread[]),
    // Commission and Premium (ADR-017), switched on.
    "GET billing/me": ok({
      is_live: true,
      commission_percent: "10.00",
      owing_limit: "20.00",
      owed: who === "WORKER" ? "4.00" : "0.00",
      is_blocked: false,
      premium_price: "10.00",
      premium_until: null,
      pay_to_phone: "+263770000009",
      pay_to_name: "Maritcho",
    }),
    // Crews (ADR-015): nobody has started one yet.
    "GET crews/me": { status: 404, json: { detail: "No crew registered" } },
    "GET crews/memberships": ok([]),
    "GET crew-orders/mine": ok([]),
    "GET crew-orders/assigned": ok([]),
  };
}

/**
 * Answer every `/api/*` call from the fixed world above, signed in as
 * `who` (or nobody); `overrides` replace or add answers for one test.
 * Anything unexpected fails loudly rather than letting a screenshot
 * capture an error state by accident.
 */
export async function stubWorld(
  page: Page,
  who: Who,
  overrides: Record<string, Reply> = {},
): Promise<string[]> {
  const unexpected: string[] = [];
  const responses = { ...responsesFor(who), ...overrides };

  await page.clock.setFixedTime(NOW);
  if (who !== null) {
    const profile = { ...PROFILE[who] };
    await page.addInitScript((value: string) => {
      window.localStorage.setItem("maricho-profile", value);
    }, JSON.stringify(profile));
  }

  await page.route("**/api/**", async (route: Route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname.replace(/^\/api\//, "");
    if (path === "session/socket-token") {
      // No live socket in screenshots: the chat shows its polling state.
      await route.fulfill({ status: 401, json: { detail: "No socket in visual tests" } });
      return;
    }
    const key = `${request.method()} ${path}`;
    const reply = responses[key];
    if (reply !== undefined) {
      await route.fulfill(reply);
      return;
    }
    unexpected.push(key);
    await route.fulfill({ status: 404, json: { detail: `No fixture for ${key}` } });
  });

  return unexpected;
}
