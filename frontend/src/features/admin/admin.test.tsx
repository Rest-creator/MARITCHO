import { QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { createQueryClient, shouldPersistQuery } from "@/core/query/query-client";
import { queryKeys } from "@/core/query/keys";
import { homeFor } from "@/core/session/SessionProvider";
import { axisTop, changeLabel, userTypeLabel } from "@/features/admin/admin-format";
import { AdminUserScreen } from "@/features/admin/AdminUserScreen";
import { filtersFrom } from "@/features/admin/AdminUsersScreen";
import { usersQueryString, type AdminUserDetail } from "@/features/admin/api";
import { SignupsChart } from "@/features/admin/SignupsChart";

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

function renderUser(user: AdminUserDetail) {
  const fetchMock = vi.fn((_url: string, init?: RequestInit) => {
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

  it("offers no freeze for staff", async () => {
    renderUser({ ...USER, summary: { ...USER.summary, roles: ["OPS"] } });
    expect(await screen.findByText("Staff")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /freeze/i })).not.toBeInTheDocument();
  });
});

describe("SignupsChart", () => {
  it("reads out a day by keyboard and has every value in a table", () => {
    render(
      <SignupsChart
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
    expect(shouldPersistQuery(queryKeys.adminUser("u1"), {})).toBe(false);
    expect(shouldPersistQuery(queryKeys.adminAnalytics(30), {})).toBe(false);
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
