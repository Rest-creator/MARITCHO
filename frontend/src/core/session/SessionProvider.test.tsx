import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { createQueryClient } from "@/core/query/query-client";
import { resetProfileCache, updateProfile, useLocalProfile } from "@/core/session/profile-store";
import { SessionProvider, useSession } from "@/core/session/SessionProvider";

const replace = vi.hoisted(() => vi.fn());
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace }) }));

const TENDAI = { id: "p-1", phone: "+263771234567", role: "WORKER", display_name: "Tendai" };
const RUDO = { id: "p-2", phone: "+263772222222", role: "WORKER", display_name: null };

function Page() {
  const { user, signIn, signInError, signOut } = useSession();
  const profile = useLocalProfile();
  return (
    <>
      <p>{user === null ? "signed out" : `signed in ${user.phone}`}</p>
      <p>{`name:${profile.name} address:${profile.lastAddress} theme:${profile.theme}`}</p>
      <p>{signInError}</p>
      <button onClick={() => void signOut()}>out</button>
      <button
        onClick={() =>
          void signIn({ phone: RUDO.phone, password: "password1" }).catch(() => undefined)
        }
      >
        in
      </button>
    </>
  );
}

/** A pretend server that remembers who is signed in. */
function open(signedIn: unknown, refusal?: string): void {
  let current = signedIn;
  vi.stubGlobal("fetch", (_path: string, init: RequestInit = {}) => {
    if (init.method === "DELETE") {
      current = null;
      return Promise.resolve(new Response(null, { status: 204 }));
    }
    if (init.method === "POST" && refusal !== undefined) {
      return Promise.resolve(Response.json({ detail: refusal }, { status: 401 }));
    }
    if (init.method === "POST") current = RUDO;
    return Promise.resolve(Response.json(current));
  });
  render(
    <QueryClientProvider client={createQueryClient()}>
      <SessionProvider>
        <Page />
      </SessionProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  window.localStorage.clear();
  resetProfileCache();
  updateProfile({
    name: "Tendai",
    phone: TENDAI.phone,
    lastAddress: "12 Samora Ave",
    theme: "light",
  });
});
afterEach(() => {
  vi.unstubAllGlobals();
  replace.mockClear();
});

it("signing out leaves nothing of the person on the device", async () => {
  open(TENDAI);
  await screen.findByText(`signed in ${TENDAI.phone}`);
  await userEvent.click(screen.getByText("out"));
  await screen.findByText("signed out");
  expect(screen.getByText("name: address: theme:light")).toBeVisible();
  const saved = window.localStorage.getItem("maricho-profile") ?? "";
  expect(saved).not.toMatch(/Tendai|771234567|Samora/);
});

it("the next person after an expired session doesn't see the last one's details", async () => {
  open(null);
  await screen.findByText("signed out");
  await userEvent.click(screen.getByText("in"));
  await screen.findByText(`signed in ${RUDO.phone}`);
  expect(screen.getByText("name: address: theme:light")).toBeVisible();
});

it("a wrong password stays on the login page instead of saying the session ended", async () => {
  open(null, "Incorrect phone number or password.");
  await screen.findByText("signed out");
  await userEvent.click(screen.getByText("in"));
  await screen.findByText("Incorrect phone number or password.");
  expect(replace).not.toHaveBeenCalled();
});
