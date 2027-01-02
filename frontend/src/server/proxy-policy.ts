/**
 * Only these top-level backend paths are reachable through the BFF proxy.
 * Payment settings (`/admin/...`) and provider callbacks (`/webhooks/...`)
 * are deliberately not exposed to the browser.
 */
const CUSTOMER_PATHS: ReadonlySet<string> = new Set([
  "jobs",
  "workers",
  "suburbs",
  "users",
  "crews",
  "crew-orders",
  // Two-way reviews (ADR-011).
  "reviews",
  "clients",
  // Report what someone wrote, and block them (ADR-019).
  "reports",
  "blocks",
  // Commission and Premium (ADR-017).
  "billing",
  // Unread counts for the message badges.
  "messages",
  // Photo and voice-note uploads, and reading them back (WEB-004, issue #1).
  "media",
]);

/**
 * The staff paths the admin side uses (ADR-014); the backend checks the OPS
 * role on each. Anything else under `/ops/...` stays off the proxy.
 */
const STAFF_PATHS: ReadonlySet<string> = new Set([
  "analytics",
  "users",
  "vetting",
  "reviews",
  "disputes",
  "jobs",
  "reports",
  "crew-orders",
  "billing",
]);

export function isProxyPathAllowed(segments: readonly string[]): boolean {
  const [root, section] = segments;
  const isAllowed =
    root === "ops"
      ? section !== undefined && STAFF_PATHS.has(section)
      : root !== undefined && CUSTOMER_PATHS.has(root);
  if (!isAllowed) {
    return false;
  }
  return segments.every((segment) => segment !== ".." && segment !== "." && segment !== "");
}
