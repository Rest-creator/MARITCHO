import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { CrewOrderDetail } from "@/core/api/schemas";
import { REPORT_REASON_LABEL } from "@/core/format/report-reasons";
import { createQueryClient } from "@/core/query/query-client";
import { SessionProvider } from "@/core/session/SessionProvider";
import { ClientCrewOrderScreen } from "@/features/crews/client/ClientCrewOrderScreen";
import { crewOrderStage, parseCrewSize } from "@/features/crews/crew-helpers";
import { LeadCrewOrderScreen } from "@/features/crews/worker/LeadCrewOrderScreen";
import { MyCrewScreen } from "@/features/crews/worker/MyCrewScreen";

const replace = vi.fn();
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ back: vi.fn(), push: vi.fn(), replace }),
}));

type Routes = Record<string, { status?: number; json?: unknown }>;

/** Answers `/api/...` from a table and records what was sent. */
function serve(routes: Routes): { sent: { route: string; body: unknown }[] } {
  const sent: { route: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    const route = `${init?.method ?? "GET"} ${url.replace(/^\/api/, "")}`;
    if (init?.method && init.method !== "GET") {
      sent.push({ route, body: init.body ? JSON.parse(String(init.body)) : null });
    }
    const reply = routes[route] ?? { status: 404, json: { detail: `No route ${route}` } };
    const status = reply.status ?? 200;
    return new Response(status === 204 ? null : JSON.stringify(reply.json), { status });
  });
  return { sent };
}

function show(ui: React.ReactNode): void {
  render(
    <QueryClientProvider client={createQueryClient()}>
      <SessionProvider>{ui}</SessionProvider>
    </QueryClientProvider>,
  );
}

const ORDER: CrewOrderDetail = {
  id: "o1",
  crew_id: null,
  status: "MATCHED",
  trade: "BUILDING",
  suburb: "Hillside",
  address: "12 Site Road",
  landmark_narrative: null,
  workers_needed: 3,
  problem_description: "Build a wall",
  currency: null,
  labor_amount: null,
  materials_amount: null,
  quote_amount: null,
  completion_note: null,
  created_at: "2026-12-30T10:00:00Z",
  updated_at: "2026-12-30T10:00:00Z",
  crew_name: null,
  contact_name: null,
  contact_phone: null,
  was_declined: false,
};
const MATCH = {
  crew_id: "c1",
  crew_name: "Moyo Builders",
  lead_id: "w1",
  qualifying_members: 4,
  total_members: 5,
  distance_band: "NEARBY",
  distance_km: 3.2,
  reason: "",
};

afterEach(() => {
  vi.unstubAllGlobals();
  replace.mockReset();
});

describe("crew rules", () => {
  it("takes whole numbers from 2 to 1000", () => {
    expect(["", "0", "1", "2", "1000", "1001", "2.5"].map(parseCrewSize)).toEqual([
      null,
      null,
      null,
      2,
      1000,
      null,
      null,
    ]);
  });

  it("sorts orders by stage", () => {
    expect(crewOrderStage({ status: "MATCHED" })).toBe("open");
    expect(crewOrderStage({ status: "BOOKED" })).toBe("active");
    expect(crewOrderStage({ status: "CANCELLED" })).toBe("done");
  });
});

describe("client", () => {
  it("is told numbers are shared before booking, then books without paying Maritcho", async () => {
    const { sent } = serve({
      "GET /crew-orders/o1": { json: ORDER },
      "GET /crew-orders/o1/matches": { json: [MATCH] },
      "POST /crew-orders/o1/book": { json: { ...ORDER, status: "BOOKED", crew_id: "c1" } },
    });
    show(<ClientCrewOrderScreen orderId="o1" />);
    await userEvent.click(await screen.findByRole("button", { name: "Choose this crew" }));
    expect(screen.getByText(/sees your name, phone number and the address/)).toBeInTheDocument();
    expect(screen.getByText(/Maritcho doesn't hold any money/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "EcoCash" }));
    await userEvent.click(screen.getByRole("button", { name: "Book this crew" }));
    await waitFor(() =>
      expect(sent).toEqual([
        {
          route: "POST /crew-orders/o1/book",
          body: { crew_id: "c1", currency: "ECOCASH" },
        },
      ]),
    );
  });

  it("hears that a crew turned the job down", async () => {
    serve({
      "GET /crew-orders/o1": { json: { ...ORDER, was_declined: true } },
      "GET /crew-orders/o1/matches": { json: [] },
    });
    show(<ClientCrewOrderScreen orderId="o1" />);
    expect(await screen.findByText(/turned this job down/)).toBeInTheDocument();
    expect(await screen.findByText("No crew is free for this yet")).toBeInTheDocument();
  });

  it("is told plainly when a booking didn't send, and nothing is queued", async () => {
    serve({
      "GET /crew-orders/o1": { json: ORDER },
      "GET /crew-orders/o1/matches": { json: [MATCH] },
      "POST /crew-orders/o1/book": { status: 503, json: { detail: "will send later" } },
    });
    show(<ClientCrewOrderScreen orderId="o1" />);
    await userEvent.click(await screen.findByRole("button", { name: "Choose this crew" }));
    await userEvent.click(screen.getByRole("button", { name: "Book this crew" }));
    expect(await screen.findByText(/That didn't send/)).toBeInTheDocument();
  });
});

describe("worker", () => {
  it("can start a crew and answer an invitation", async () => {
    const { sent } = serve({
      "GET /crews/me": { status: 404, json: { detail: "No crew registered" } },
      "GET /crews/memberships": {
        json: [
          { crew_id: "c9", crew_name: "Ncube Roofing", lead_name: "Sipho", is_accepted: false },
        ],
      },
      "GET /crew-orders/assigned": { json: [] },
      "POST /crews/memberships/c9/accept": { status: 204 },
    });
    show(<MyCrewScreen />);
    expect(await screen.findByText("Start your own crew")).toBeInTheDocument();
    await userEvent.click(await screen.findByRole("button", { name: "Join" }));
    await waitFor(() => expect(sent[0]?.route).toBe("POST /crews/memberships/c9/accept"));
  });

  it("who leads a booked crew can phone the client and send one price", async () => {
    const { sent } = serve({
      "GET /crew-orders/o1": {
        json: {
          ...ORDER,
          status: "BOOKED",
          contact_name: "Thandi",
          contact_phone: "+263771000111",
        },
      },
      "POST /crew-orders/o1/quote": { json: { ...ORDER, status: "IN_PROGRESS" } },
    });
    show(<LeadCrewOrderScreen orderId="o1" />);
    expect(await screen.findByRole("link", { name: /Call/ })).toHaveAttribute(
      "href",
      "tel:+263771000111",
    );
    await userEvent.type(screen.getByLabelText("Work, whole crew"), "300");
    await userEvent.click(screen.getByRole("button", { name: /^Send price/ }));
    await waitFor(() => expect(sent[0]?.body).toEqual({ labor_amount: 300, materials_amount: 0 }));
  });
});

describe("keeping a crew job fair", () => {
  const DONE: CrewOrderDetail = {
    ...ORDER,
    status: "COMPLETED",
    crew_id: "c1",
    quote_amount: 300,
    labor_amount: 300,
    materials_amount: 0,
    currency: "USD",
    contact_name: "Thandi Dube",
    contact_phone: "+263771000111",
  };
  const NO_REVIEWS = {
    job_id: null,
    crew_order_id: "o1",
    my_direction: "WORKER_TO_BUYER",
    window_closes_at: "2027-01-13T10:00:00Z",
    can_review: true,
    mine: null,
    theirs: null,
    is_theirs_waiting: false,
  };
  const REPORT = {
    id: "r1",
    reason: "DIDNT_PAY",
    details: null,
    created_at: "2026-12-30T10:00:00Z",
    is_closed: false,
  };

  it("lets the leader review the client once the work is signed off", async () => {
    const { sent } = serve({
      "GET /crew-orders/o1": { json: DONE },
      "GET /crew-orders/o1/reviews": { json: NO_REVIEWS },
      "POST /crew-orders/o1/review": { json: {} },
    });
    show(<LeadCrewOrderScreen orderId="o1" />);
    await userEvent.click(await screen.findByRole("radio", { name: "2 stars" }));
    await userEvent.click(screen.getByRole("button", { name: "Send review" }));
    await waitFor(() =>
      expect(sent).toEqual([
        { route: "POST /crew-orders/o1/review", body: { rating: 2, tags: [] } },
      ]),
    );
  });

  it("lets the leader report a client who didn't pay", async () => {
    const { sent } = serve({
      "GET /crew-orders/o1": { json: DONE },
      "GET /crew-orders/o1/reviews": { json: NO_REVIEWS },
      "GET /crew-orders/o1/report": { json: null },
      "POST /crew-orders/o1/report": { status: 201, json: REPORT },
    });
    show(<LeadCrewOrderScreen orderId="o1" />);
    await userEvent.click(await screen.findByRole("button", { name: "Report Thandi" }));
    const send = await screen.findByRole("button", { name: "Send report" });
    expect(send).toBeDisabled();
    await userEvent.click(screen.getByRole("radio", { name: "Something else" }));
    expect(send).toBeDisabled();
    await userEvent.click(screen.getByRole("radio", { name: "They didn't pay me" }));
    await userEvent.click(send);
    expect(await screen.findByText("Maritcho has your report.")).toBeInTheDocument();
    expect(sent).toEqual([{ route: "POST /crew-orders/o1/report", body: { reason: "DIDNT_PAY" } }]);
  });

  it("lets the client report a leader who took money and turned the job down", async () => {
    const { sent } = serve({
      "GET /crew-orders/o1": {
        json: {
          ...ORDER,
          was_declined: true,
          declined_crews: [{ lead_id: "w9", crew_name: "Moyo Builders", lead_name: "Tendai Moyo" }],
        },
      },
      "GET /crew-orders/o1/matches": { json: [] },
      "GET /crew-orders/o1/report?about=w9": { json: null },
      "POST /crew-orders/o1/report": { status: 201, json: { ...REPORT, reason: "TOOK_MONEY" } },
    });
    show(<ClientCrewOrderScreen orderId="o1" />);
    await userEvent.click(
      await screen.findByRole("button", { name: "Report Tendai, who turned it down" }),
    );
    await userEvent.click(
      await screen.findByRole("radio", { name: REPORT_REASON_LABEL.TOOK_MONEY }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Send report" }));
    expect(await screen.findByText("Maritcho has your report.")).toBeInTheDocument();
    expect(sent).toEqual([
      { route: "POST /crew-orders/o1/report", body: { reason: "TOOK_MONEY", about: "w9" } },
    ]);
  });

  it("says when Maritcho ended the job, and still takes a report", async () => {
    serve({ "GET /crew-orders/o1": { json: { ...DONE, status: "CANCELLED" } } });
    show(<LeadCrewOrderScreen orderId="o1" />);
    expect(await screen.findByText(/Maritcho ended this job/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Report Thandi" })).toBeInTheDocument();
  });
});
