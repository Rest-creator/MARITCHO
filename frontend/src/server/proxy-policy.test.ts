import { describe, expect, it } from "vitest";

import { PROXIED_ROUTES } from "@/server/backend-routes";
import { isProxyPathAllowed } from "@/server/proxy-policy";

describe("isProxyPathAllowed", () => {
  it.each([
    [["jobs", "open"], true],
    [["workers", "me", "skills"], true],
    [["media"], true],
    [["media", "abc123"], true],
    [["suburbs"], true],
    [["users", "me"], true],
    [["admin", "payment-gateways", "ecocash"], false],
    [["ops", "analytics"], true],
    [["ops", "users", "abc", "freeze"], true],
    [["ops"], false],
    [["ops", "vetting", "pending"], true],
    [["ops", "dashboard"], false],
    [["ops", "users", "..", "dashboard"], false],
    [["webhooks", "ecocash"], false],
    [["messages", "unread"], true],
    [["token"], false],
    [["payments", "methods"], false],
    [["ops", "reports"], true],
    [["jobs", "..", "admin"], false],
    [["jobs", ""], false],
    [[], false],
  ])("%j → %s", (segments, allowed) => {
    expect(isProxyPathAllowed(segments)).toBe(allowed);
  });
});

describe("the routes the apps use", () => {
  // A route that is used but not let through fails quietly, as the
  // unread-message badges did.
  it.each(PROXIED_ROUTES.map((route) => route.path))("lets %s through", (path) => {
    expect(isProxyPathAllowed(path.slice(1).split("/"))).toBe(true);
  });
});
