import { QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { createQueryClient, shouldPersistQuery } from "@/core/query/query-client";
import { queryKeys } from "@/core/query/keys";
import { homeFor } from "@/core/session/SessionProvider";
import { adminKeys } from "@/features/admin/api/keys";
import { axisTop, changeLabel, userTypeLabel } from "@/features/admin/shared/admin-format";
import { AdminUserScreen } from "@/features/admin/users/AdminUserScreen";
import { filtersFrom } from "@/features/admin/users/AdminUsersScreen";
import type { AdminUserDetail, PendingDocument, StaffReport } from "@/features/admin/api/schemas";
import { usersQueryString } from "@/features/admin/api/users";
import { DailyChart } from "@/features/admin/overview/DailyChart";
import { ReportCard } from "@/features/admin/queue/ReportCard";
import { DocumentCard } from "@/features/admin/queue/DocumentCard";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: vi.fn(), push: vi.fn(), back: vi.fn() }),
  usePathname: () => "/admin/users/u1",
}));

const USER: AdminUserDetail = {
  summary: {
    id: "u1",
    phone: "+263774123089",
    display_name: "Tendai Moyo",
    roles: ["WORKER"],
    home_suburb: "Hillside",
    created_at: "2026-12-01T08:00:00Z",
    frozen_at: null,
    jobs_posted: 0,
    jobs_won: 1,
  },
  trades: ["PLUMBING"],
  grade: null,
  id_status: "PENDING",
  police_clearance_status: null,
  rating_average: null,
  rating_count: 0,
  offers_sent: 2,
  jobs_completed_as_worker: 0,
  jobs_completed_as_client: 0,
  disputes: 0,
  active_jobs: 1,
  last_visit_on: null,
  logins: 0,
  recent_jobs: [
    {
      job_id: "j1",
      trade: "PLUMBING",
      suburb: "Hillside",
      status: "BOOKED",
      created_at: "2026-12-02T08:00:00Z",
      is_worker: true,
      hired_through: "OFFER",
    },
  ],
  actions: [],
};

const REPORT: StaffReport = {
  id: "r1",
  kind: "WORK",
  reason: "TOOK_MONEY",
  details: "Paid $20 and nobody came back",
  created_at: "2026-12-30T08:00:00Z",
  closed_at: null,
  outcome: null,
  staff_note: null,
  trade: "PLUMBING",
  suburb: "Hillside",
  quote_amount: 40,
  currency: "USD",
  reporter: { id: "c1", name: "Rudo Ncube", phone: "+263771000111" },
  subject: { id: "u1", name: "Tendai Moyo", phone: "+263774123089" },
  is_subject_worker: true,
  is_subject_frozen: false,
  upheld_before: 1,
};

function renderUser(user: AdminUserDetail, reports: StaffReport[] = []) {
  const fetchMock = vi.fn((url: string, init?: RequestInit) => {
    if (url.startsWith("/api/ops/reports")) {
      return Promise.resolve(new Response(JSON.stringify(reports), { status: 200 }));
    }
    const body =
      init?.method === "POST"
        ? { ...user, summary: { ...user.summary, frozen_at: "2026-12-31T08:00:00Z" } }
        : user;
    return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
  });
  vi.stubGlobal("fetch", fetchMock);
  render(
    <QueryClientProvider client={createQueryClient()}>
      <AdminUserScreen userId="u1" />
    </QueryClientProvider>,
  );
  return fetchMock;
}

afterEach(() => vi.unstubAllGlobals());

describe("AdminUserScreen", () => {
  it("freezes an account only once a reason is given", async () => {
    const fetchMock = renderUser(USER);
    expect(await screen.findByText("Got it by sending an offer")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Freeze account" }));
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveTextContent("1 job under way");
    const confirm = screen.getAllByRole("button", { name: "Freeze account" }).at(-1)!;
    expect(confirm).toBeDisabled();

    fireEvent.change(screen.getByRole("textbox"), { target: { value: "Fake ID" } });
    fireEvent.click(confirm);

    expect(await screen.findByRole("button", { name: "Unfreeze account" })).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    const call = fetchMock.mock.calls.find(([, init]) => init?.method === "POST");
    expect(call?.[0]).toBe("/api/ops/users/u1/freeze");
    expect(call?.[1]?.body).toBe(JSON.stringify({ reason: "Fake ID" }));
  });

  it("ends a stuck job once a reason is given", async () => {
    const fetchMock = renderUser({
      ...USER,
      recent_jobs: [{ ...USER.recent_jobs[0]!, job_id: "j1", status: "BOOKED" }],
    });
    fireEvent.click(await screen.findByRole("button", { name: "End this job" }));
    const confirm = screen.getByRole("button", { name: "End job" });
    expect(confirm).toBeDisabled();
    await userEvent.click(screen.getByRole("textbox"));
    await userEvent.keyboard(" Client is frozen ");
    fireEvent.click(confirm);
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    const call = fetchMock.mock.calls.find(([, init]) => init?.method === "POST");
    expect(call?.[0]).toBe("/api/ops/jobs/j1/close");
    expect(call?.[1]?.body).toBe(JSON.stringify({ note: "Client is frozen" }));
  });

  it("can't end a job that is already finished", async () => {
    renderUser({ ...USER, recent_jobs: [{ ...USER.recent_jobs[0]!, status: "COMPLETED" }] });
    await screen.findByRole("button", { name: "Freeze account" });
    expect(screen.queryByRole("button", { name: "End this job" })).not.toBeInTheDocument();
  });

  it("shows what others have reported about the person", async () => {
    renderUser(USER, [
      { ...REPORT, closed_at: "2026-12-31T08:00:00Z", outcome: "UPHELD", staff_note: "Admitted" },
    ]);
    expect(await screen.findByText("Reports about them")).toBeInTheDocument();
    expect(screen.getByText(/by Rudo Ncube · True/)).toBeInTheDocument();
    expect(screen.getByText("Staff note: Admitted")).toBeInTheDocument();
  });

  it("offers no freeze for staff", async () => {
    renderUser({ ...USER, summary: { ...USER.summary, roles: ["OPS"] } });
    expect(await screen.findByText("Staff")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /freeze/i })).not.toBeInTheDocument();
  });
});

describe("ReportCard", () => {
  it("needs a note, and shows who to phone and earlier true reports", async () => {
    const fetchMock = vi.fn<(url: string, init?: RequestInit) => Promise<Response>>(() =>
      Promise.resolve(new Response(null, { status: 204 })),
    );
    vi.stubGlobal("fetch", fetchMock);
    render(
      <QueryClientProvider client={createQueryClient()}>
        <ReportCard item={REPORT} />
      </QueryClientProvider>,
    );
    expect(screen.getByRole("link", { name: "+263774123089" })).toBeInTheDocument();
    expect(screen.getByText(/1 earlier report/)).toBeInTheDocument();
    const confirm = screen.getByRole("button", { name: "It's true" });
    expect(confirm).toBeDisabled();
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "Worker admitted it" } });
    fireEvent.click(confirm);
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/ops/reports/r1/close");
    expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body))).toEqual({
      outcome: "UPHELD",
      note: "Worker admitted it",
    });
  });
});

describe("ReportCard without a job", () => {
  it("says it is about what someone wrote, and doesn't invent a trade or a side", () => {
    render(
      <QueryClientProvider client={createQueryClient()}>
        <ReportCard
          item={{
            ...REPORT,
            kind: "CONTENT",
            reason: "OFFENSIVE",
            trade: null,
            suburb: null,
            quote_amount: null,
            currency: null,
          }}
        />
      </QueryClientProvider>,
    );
    expect(screen.getByText(/not about a job/)).toBeInTheDocument();
    expect(screen.getByText(/rude, hateful or indecent/)).toBeInTheDocument();
    expect(screen.queryByText(/Reported by the/)).toBeNull();
  });
});

describe("DocumentCard", () => {
  const ID_PAPER: PendingDocument = {
    worker_id: "u1",
    worker_name: "Tendai Moyo",
    worker_phone: "+263774123089",
    document: "ID",
    photo_url: "/media/m1",
    submitted_at: "2026-12-30T08:00:00Z",
    id_status: "PENDING",
    id_verified_name: null,
  };

  function renderCard(item: PendingDocument) {
    const fetchMock = vi.fn<(url: string, init?: RequestInit) => Promise<Response>>(() =>
      Promise.resolve(new Response("{}", { status: 200 })),
    );
    vi.stubGlobal("fetch", fetchMock);
    render(
      <QueryClientProvider client={createQueryClient()}>
        <DocumentCard item={item} />
      </QueryClientProvider>,
    );
    return fetchMock;
  }

  it("approves an ID with the name and number from the photo", async () => {
    const fetchMock = renderCard(ID_PAPER);
    expect(screen.getByRole("button", { name: "Approve" })).toBeDisabled();
    fireEvent.change(screen.getByLabelText(/Name exactly/), { target: { value: "MOYO TENDAI" } });
    fireEvent.change(screen.getByLabelText(/ID number/), { target: { value: "08-2047823 Q 29" } });
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/ops/vetting/u1/id");
    expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body))).toEqual({
      decision: "APPROVE",
      verified_name: "MOYO TENDAI",
      id_number: "08-2047823 Q 29",
    });
  });

  it("needs a reason to reject", async () => {
    const fetchMock = renderCard(ID_PAPER);
    fireEvent.click(screen.getByRole("button", { name: "Reject" }));
    expect(screen.getByRole("button", { name: "Send back" })).toBeDisabled();
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "Blurry" } });
    fireEvent.click(screen.getByRole("button", { name: "Send back" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body))).toEqual({
      decision: "REJECT",
      rejection_reason: "Blurry",
    });
  });

  it("holds a police clearance until the ID is approved", () => {
    renderCard({ ...ID_PAPER, document: "POLICE_CLEARANCE" });
    expect(screen.getByText(/ID first/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Approve" })).toBeDisabled();
  });
});

describe("DailyChart", () => {
  it("reads out a day by keyboard and has every value in a table", () => {
    render(
      <DailyChart
        label="Sign-ups"
        unit={["sign-up", "sign-ups"]}
        days={[
          { day: "2026-12-30", count: 1 },
          { day: "2026-12-31", count: 4 },
        ]}
      />,
    );
    const plot = screen.getByRole("group", { name: /Sign-ups per day/ });
    fireEvent.keyDown(plot, { key: "ArrowLeft" });
    expect(screen.getByText("4 sign-ups")).toBeInTheDocument();
    fireEvent.keyDown(plot, { key: "ArrowLeft" });
    expect(screen.getByText("1 sign-up")).toBeInTheDocument();
    expect(screen.getAllByRole("row", { hidden: true })).toHaveLength(3);
  });
});

describe("admin helpers", () => {
  it("never saves other people's details on the device", () => {
    expect(shouldPersistQuery(adminKeys.user("u1"), {})).toBe(false);
    expect(shouldPersistQuery(adminKeys.analytics(30), {})).toBe(false);
    expect(shouldPersistQuery(queryKeys.myJobs, [])).toBe(true);
  });

  it("sends staff to the admin side", () => {
    expect(homeFor("OPS")).toBe("/admin");
    expect(homeFor("WORKER")).toBe("/worker");
  });

  it("builds the people query", () => {
    expect(usersQueryString({ q: " rudo ", type: "WORKING", status: "", offset: 50 })).toBe(
      "limit=50&offset=50&q=rudo&type=WORKING",
    );
  });

  it("reads the people filters from the address", () => {
    expect(filtersFrom(new URLSearchParams("q=rudo&status=FROZEN&type=nope&offset=-5"))).toEqual({
      q: "rudo",
      type: "",
      status: "FROZEN",
      offset: 0,
    });
  });

  it("words changes, account types and the axis", () => {
    expect(changeLabel(5, 3, 30)).toBe("2 more than the 30 days before");
    expect(changeLabel(3, 3, 7)).toBe("Same as the 7 days before");
    expect(userTypeLabel(["BUYER", "WORKER"])).toBe("Hires and works");
    expect([0, 1, 3, 9, 11, 45, 110].map(axisTop)).toEqual([2, 2, 4, 10, 20, 60, 200]);
  });
});
