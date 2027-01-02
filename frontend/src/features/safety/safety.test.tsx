import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactElement } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { BlockedPerson, Job, Message } from "@/core/api/schemas";
import { createQueryClient } from "@/core/query/query-client";
import { ChatSafety } from "@/features/messaging/ChatSafety";
import { BlockedPeopleCard } from "@/features/safety/BlockedPeopleCard";
import { SafetyButton } from "@/features/safety/SafetyButton";

const JOB_ID = "6b1d2a52-6d0e-4b8f-9d3f-1f3c2c2b9a10";
const WORKER_ID = "0c5b2a52-6d0e-4b8f-9d3f-1f3c2c2b9a11";
const OTHER_WORKER_ID = "0c5b2a52-6d0e-4b8f-9d3f-1f3c2c2b9a12";
const CLIENT_ID = "1d5b2a52-6d0e-4b8f-9d3f-1f3c2c2b9a13";

type Call = { method: string; url: string; body: unknown };

/** A backend that remembers blocks and answers everything else with "not found". */
function serve(blocked: BlockedPerson[] = []): Call[] {
  const calls: Call[] = [];
  let people = blocked;
  vi.stubGlobal("fetch", (url: string, init?: RequestInit) => {
    const method = init?.method ?? "GET";
    if (method !== "GET") {
      calls.push({ method, url, body: init?.body ? JSON.parse(String(init.body)) : null });
    }
    if (url.startsWith("/api/blocks") && method === "DELETE") {
      people = people.filter((person) => !url.endsWith(person.person_id));
    }
    if (url === "/api/blocks" && method === "GET") return Promise.resolve(Response.json(people));
    if (url.startsWith("/api/blocks")) return Promise.resolve(new Response(null, { status: 204 }));
    if (url === "/api/reports") {
      return Promise.resolve(
        Response.json({
          id: JOB_ID,
          reason: "SCAM",
          details: null,
          created_at: "2027-01-02T08:00:00Z",
          is_closed: false,
        }),
      );
    }
    return Promise.resolve(Response.json({ detail: "Not found" }, { status: 404 }));
  });
  return calls;
}

function show(element: ReactElement): void {
  render(<QueryClientProvider client={createQueryClient()}>{element}</QueryClientProvider>);
}

afterEach(() => vi.unstubAllGlobals());

describe("SafetyButton", () => {
  it("reports and blocks a client by their job, never by an id", async () => {
    const calls = serve();
    const user = userEvent.setup();
    const onBlocked = vi.fn();
    show(
      <SafetyButton
        target={{ about: "client", jobId: JOB_ID }}
        otherName="the client"
        onBlocked={onBlocked}
      />,
    );
    await user.click(screen.getByRole("button", { name: "Report or block" }));
    expect(screen.getByRole("button", { name: "Send report" })).toBeDisabled();
    await user.click(screen.getByRole("radio", { name: /scam/ }));
    await user.click(screen.getByRole("button", { name: "Send report" }));
    expect(await screen.findByText(/Maritcho has your report/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Block the client" }));
    await waitFor(() => expect(onBlocked).toHaveBeenCalled());
    expect(calls).toEqual([
      { method: "POST", url: "/api/reports", body: { job_id: JOB_ID, reason: "SCAM" } },
      { method: "POST", url: "/api/blocks", body: { job_id: JOB_ID } },
    ]);
  });

  it("asks for words with 'Something else', and offers Unblock once blocked", async () => {
    const calls = serve([
      {
        person_id: WORKER_ID,
        name: "Tendai",
        job_trade: null,
        job_suburb: null,
        created_at: "2027-01-02T08:00:00Z",
      },
    ]);
    const user = userEvent.setup();
    show(<SafetyButton target={{ about: "worker", personId: WORKER_ID }} otherName="Tendai" />);
    await user.click(screen.getByRole("button", { name: "Report or block" }));
    await user.click(screen.getByRole("radio", { name: "Something else" }));
    expect(screen.getByRole("button", { name: "Send report" })).toBeDisabled();
    await user.click(await screen.findByRole("button", { name: "Unblock Tendai" }));
    expect(await screen.findByRole("button", { name: "Block Tendai" })).toBeInTheDocument();
    expect(calls).toEqual([{ method: "DELETE", url: `/api/blocks/${WORKER_ID}`, body: null }]);
  });
});

describe("BlockedPeopleCard", () => {
  it("names a client by the job, and takes the block off", async () => {
    const calls = serve([
      {
        person_id: CLIENT_ID,
        name: null,
        job_trade: "PLUMBING",
        job_suburb: "Hillside",
        created_at: "2027-01-02T08:00:00Z",
      },
    ]);
    const user = userEvent.setup();
    show(<BlockedPeopleCard />);
    await user.click(
      await screen.findByRole("button", { name: "Unblock Client, plumber job in Hillside" }),
    );
    expect(await screen.findByText("You haven't blocked anyone.")).toBeInTheDocument();
    expect(calls).toEqual([{ method: "DELETE", url: `/api/blocks/${CLIENT_ID}`, body: null }]);
  });
});

describe("ChatSafety", () => {
  const job = { id: JOB_ID, buyer_id: CLIENT_ID, worker_id: null } as Job;
  const messages = [WORKER_ID, CLIENT_ID, OTHER_WORKER_ID, WORKER_ID].map(
    (sender_id) => ({ sender_id }) as Message,
  );

  it("gives the client one choice per worker who wrote", () => {
    serve();
    show(<ChatSafety job={job} messages={messages} userId={CLIENT_ID} />);
    expect(screen.getAllByRole("button", { name: "Report or block" })).toHaveLength(2);
  });

  it("gives a worker only the client", () => {
    serve();
    show(<ChatSafety job={job} messages={messages} userId={WORKER_ID} />);
    expect(screen.getAllByRole("button", { name: "Report or block" })).toHaveLength(1);
    expect(screen.getByText("The client")).toBeInTheDocument();
  });
});
