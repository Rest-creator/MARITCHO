/*
 * Every FastAPI route the BFF depends on, in one place (ADR-009). When the
 * backend renames something, this file changes and neither app does.
 *
 * CI checks each entry against the running backend's /openapi.json
 * (e2e/lifecycle/backend-contract.spec.ts), so a rename fails the build
 * instead of silently switching a feature off in the apps.
 *
 * No `server-only` import here: the drift check reads it from Node.
 */

export type HttpMethod = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

export interface BackendRoute {
  method: HttpMethod;
  /** OpenAPI-style path, e.g. `/media/{media_id}`. */
  path: string;
}

/** Routes the BFF calls itself, translating between the apps and FastAPI. */
export const BACKEND_ROUTES = {
  me: { method: "GET", path: "/users/me" },
  /** Create a new account with phone + password (+ name, + role). */
  authSignUp: { method: "POST", path: "/auth/signup" },
  /** Sign in with phone + password. */
  authSignIn: { method: "POST", path: "/auth/signin" },
  /** Multipart upload of a photo or voice note (issue #1). */
  mediaUpload: { method: "POST", path: "/media/upload" },

  // Read by the screen endpoints (/api/screens/*, ADR-009 phase 2).
  openJobs: { method: "GET", path: "/jobs/open" },
  assignedJobs: { method: "GET", path: "/jobs/assigned" },
  myOffers: { method: "GET", path: "/jobs/my-offers" },
  skills: { method: "GET", path: "/workers/me/skills" },
  standing: { method: "GET", path: "/workers/me/standing" },

  /** Public job teaser for shared links and their previews (no sign-in). */
  jobShare: { method: "GET", path: "/jobs/{job_id}/share" },
} as const satisfies Record<string, BackendRoute>;

/** Routes clients and workers reach through the proxy, web and mobile together. */
const CUSTOMER_ROUTES: readonly BackendRoute[] = [
  { method: "PATCH", path: "/users/me" },
  { method: "POST", path: "/users/me/delete" },
  { method: "GET", path: "/suburbs" },
  { method: "GET", path: "/jobs/mine" },
  { method: "POST", path: "/jobs/request" },
  { method: "GET", path: "/jobs/open" },
  { method: "GET", path: "/jobs/search" },
  { method: "GET", path: "/jobs/search/skills" },
  { method: "GET", path: "/jobs/assigned" },
  { method: "GET", path: "/jobs/my-offers" },
  { method: "GET", path: "/jobs/{job_id}" },
  { method: "PATCH", path: "/jobs/{job_id}" },
  { method: "GET", path: "/jobs/{job_id}/matches" },
  { method: "POST", path: "/jobs/{job_id}/offers" },
  { method: "POST", path: "/jobs/{job_id}/book" },
  { method: "POST", path: "/jobs/{job_id}/quote" },
  { method: "POST", path: "/jobs/{job_id}/complete" },
  { method: "POST", path: "/jobs/{job_id}/review" },
  { method: "GET", path: "/jobs/{job_id}/reviews" },
  { method: "GET", path: "/jobs/{job_id}/client-reviews" },
  { method: "GET", path: "/workers/{worker_id}/reviews" },
  { method: "GET", path: "/clients/{buyer_id}/reviews" },
  { method: "POST", path: "/reviews/{review_id}/reply" },
  { method: "POST", path: "/reviews/{review_id}/report" },
  { method: "POST", path: "/jobs/{job_id}/dispute" },
  { method: "POST", path: "/jobs/{job_id}/dispute/respond" },
  { method: "GET", path: "/jobs/{job_id}/disputes" },
  { method: "GET", path: "/jobs/{job_id}/record" },
  { method: "GET", path: "/jobs/{job_id}/messages" },
  { method: "POST", path: "/jobs/{job_id}/messages" },
  { method: "POST", path: "/jobs/{job_id}/messages/read" },
  { method: "GET", path: "/messages/unread" },
  { method: "GET", path: "/jobs/{job_id}/eligibility" },
  { method: "GET", path: "/workers/me/skills" },
  { method: "POST", path: "/workers/me/skills" },
  { method: "GET", path: "/workers/me/service-areas" },
  { method: "POST", path: "/workers/me/service-areas" },
  { method: "GET", path: "/workers/me/standing" },
  { method: "GET", path: "/workers/me/vetting" },
  { method: "POST", path: "/workers/me/vetting/id-photo" },
  { method: "POST", path: "/workers/me/vetting/police-clearance" },
  { method: "GET", path: "/workers/me/references" },
  { method: "POST", path: "/workers/me/references" },
  { method: "GET", path: "/workers/me/work-photos" },
  { method: "POST", path: "/workers/me/work-photos" },
  { method: "DELETE", path: "/workers/me/work-photos/{photo_id}" },
  { method: "POST", path: "/workers/me/vouches" },
  { method: "GET", path: "/workers" },
  { method: "GET", path: "/workers/{worker_id}" },
  { method: "GET", path: "/media/{media_id}" },
  // Crews (ADR-015).
  { method: "POST", path: "/crews/me" },
  { method: "GET", path: "/crews/me" },
  { method: "POST", path: "/crews/me/members" },
  { method: "DELETE", path: "/crews/me/members/{worker_id}" },
  { method: "GET", path: "/crews/memberships" },
  { method: "POST", path: "/crews/memberships/{crew_id}/accept" },
  { method: "DELETE", path: "/crews/memberships/{crew_id}" },
  { method: "POST", path: "/crew-orders/request" },
  { method: "GET", path: "/crew-orders/mine" },
  { method: "GET", path: "/crew-orders/assigned" },
  { method: "GET", path: "/crew-orders/{order_id}" },
  { method: "GET", path: "/crew-orders/{order_id}/matches" },
  { method: "POST", path: "/crew-orders/{order_id}/book" },
  { method: "POST", path: "/crew-orders/{order_id}/cancel" },
  { method: "POST", path: "/crew-orders/{order_id}/decline" },
  { method: "POST", path: "/crew-orders/{order_id}/quote" },
  { method: "POST", path: "/crew-orders/{order_id}/complete" },
  { method: "GET", path: "/crew-orders/{order_id}/reviews" },
  { method: "POST", path: "/crew-orders/{order_id}/review" },
  { method: "GET", path: "/crew-orders/{order_id}/report" },
  { method: "POST", path: "/crew-orders/{order_id}/report" },
  { method: "GET", path: "/jobs/{job_id}/report" },
  { method: "POST", path: "/jobs/{job_id}/report" },
  // Report what someone wrote, and block them (ADR-019).
  { method: "POST", path: "/reports" },
  { method: "GET", path: "/blocks" },
  { method: "POST", path: "/blocks" },
  { method: "DELETE", path: "/blocks/{person_id}" },
  // Commission and Premium (ADR-017).
  { method: "GET", path: "/billing/me" },
  { method: "GET", path: "/billing/commission" },
  { method: "GET", path: "/billing/spending" },
];

/** Routes only the admin side uses (ADR-014), web only. */
const STAFF_ROUTES: readonly BackendRoute[] = [
  { method: "GET", path: "/ops/analytics" },
  { method: "GET", path: "/ops/users" },
  { method: "GET", path: "/ops/users/{user_id}" },
  { method: "POST", path: "/ops/users/{user_id}/freeze" },
  { method: "POST", path: "/ops/users/{user_id}/unfreeze" },
  { method: "GET", path: "/ops/vetting/pending" },
  { method: "POST", path: "/ops/vetting/{worker_id}/id" },
  { method: "POST", path: "/ops/vetting/{worker_id}/police-clearance" },
  { method: "GET", path: "/ops/reviews/reported" },
  { method: "POST", path: "/ops/reviews/{review_id}/moderate" },
  { method: "GET", path: "/ops/reports" },
  { method: "POST", path: "/ops/reports/{report_id}/close" },
  { method: "GET", path: "/ops/disputes" },
  { method: "POST", path: "/ops/disputes/{dispute_id}/close" },
  { method: "POST", path: "/ops/jobs/{job_id}/close" },
  { method: "GET", path: "/ops/crew-orders" },
  { method: "POST", path: "/ops/crew-orders/{order_id}/close" },
  { method: "GET", path: "/ops/billing" },
  { method: "PUT", path: "/ops/billing/settings" },
  { method: "GET", path: "/ops/billing/people/{person_id}" },
  { method: "POST", path: "/ops/billing/people/{person_id}/commission" },
  { method: "POST", path: "/ops/billing/people/{person_id}/premium" },
  { method: "POST", path: "/ops/billing/premium/{period_id}/cancel" },
];

/** Everything behind the pass-through proxy (`/api/<path>`), for the drift check. */
export const PROXIED_ROUTES: readonly BackendRoute[] = [...CUSTOMER_ROUTES, ...STAFF_ROUTES];

/** Fill `{params}` in a route path, URL-encoding each value. */
export function routePath(route: BackendRoute, params: Record<string, string> = {}): string {
  return route.path.replace(/\{(\w+)\}/g, (_match: string, name: string) => {
    const value = params[name];
    if (value === undefined) throw new Error(`Missing path parameter "${name}" for ${route.path}`);
    return encodeURIComponent(value);
  });
}
