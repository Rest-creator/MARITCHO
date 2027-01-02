import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { createQueryClient } from "@/core/query/query-client";
import { resetProfileCache, updateProfile } from "@/core/session/profile-store";
import { SessionProvider } from "@/core/session/SessionProvider";
import { DeleteAccountScreen } from "@/features/accounts/DeleteAccountScreen";

vi.mock("next/navigation", () => ({
  usePathname: () => "/delete-account",
  useRouter: () => ({ back: vi.fn(), push: vi.fn(), replace: vi.fn() }),
}));

/** The first render can take over a second on a busy machine. */
const SLOW = { timeout: 5000 };
const PERSON = { id: "p-1", phone: "+263771234567", role: "WORKER", display_name: "Tendai" };

/** A pretend server: who is signed in, and how it answers the deletion. */
function serve(signedIn: unknown, deletion: () => Response) {
  let user = signedIn;
  const calls: { path: string; method: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", (path: string, init: RequestInit = {}) => {
    const method = init.method ?? "GET";
    if (method !== "GET") calls.push({ path, method, body: init.body });
    if (path === "/api/session") {
      if (method === "DELETE") user = null;
      return Promise.resolve(
        method === "DELETE" ? new Response(null, { status: 204 }) : Response.json(user),
      );
    }
    return Promise.resolve(deletion());
  });
  render(
    <QueryClientProvider client={createQueryClient()}>
      <SessionProvider>
        <DeleteAccountScreen />
      </SessionProvider>
    </QueryClientProvider>,
  );
  return calls;
}

beforeEach(() => {
  window.localStorage.clear();
  resetProfileCache();
});
afterEach(() => vi.unstubAllGlobals());

describe("DeleteAccountScreen", () => {
  it("explains it to a visitor and sends them back here after logging in", async () => {
    serve(null, () => new Response(null, { status: 500 }));
    const link = await screen.findByRole("link", { name: /^Log in to delete/ }, SLOW);
    expect(link).toHaveAttribute("href", "/signup?mode=login&next=%2Fdelete-account");
    expect(screen.getByText(/Finished jobs, reviews and commission records stay/)).toBeVisible();
    expect(screen.queryByLabelText(/Your password/)).toBeNull();
  });

  it("sends the password once, signs out and forgets the person", async () => {
    updateProfile({ name: "Tendai", phone: "+263771234567" });
    const calls = serve(PERSON, () => new Response(null, { status: 204 }));
    await userEvent.type(await screen.findByLabelText(/Your password/, {}, SLOW), "password1");
    await userEvent.dblClick(screen.getByRole("button", { name: "Delete my account" }));

    expect(await screen.findByText("Your account is deleted.")).toBeVisible();
    await waitFor(() => expect(calls).toHaveLength(2));
    expect(calls[0]).toEqual({
      path: "/api/users/me/delete",
      method: "POST",
      body: JSON.stringify({ password: "password1" }),
    });
    expect(calls[1]).toMatchObject({ path: "/api/session", method: "DELETE" });
    expect(window.localStorage.getItem("maricho-profile") ?? "").not.toContain("Tendai");
  });

  it("shows why it was refused and keeps the person signed in", async () => {
    const detail = "You have a job that isn't finished.";
    const calls = serve(PERSON, () => Response.json({ detail }, { status: 409 }));
    await userEvent.type(await screen.findByLabelText(/Your password/, {}, SLOW), "password1");
    await userEvent.click(screen.getByRole("button", { name: "Delete my account" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(detail);
    expect(calls).toHaveLength(1);
  });
});
