import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { MyBilling, SpendingLine, WorkerCheck } from "@/core/api/schemas";
import { queryKeys } from "@/core/query/keys";
import { createQueryClient } from "@/core/query/query-client";
import { SessionProvider } from "@/core/session/SessionProvider";
import { BlockedNotice } from "@/features/billing/BlockedNotice";
import { CommissionCard } from "@/features/billing/CommissionCard";
import { CommissionNote } from "@/features/billing/CommissionNote";
import { PremiumCard } from "@/features/billing/PremiumCard";
import { recentMonths, spendingCsv, spendingTotals } from "@/features/billing/spending-csv";
import { CheckedWorkersChoice } from "@/features/jobs/CheckedWorkersChoice";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ back: vi.fn(), push: vi.fn(), replace: vi.fn() }),
}));

const BILLING: MyBilling = {
  is_live: true,
  commission_percent: 10,
  owing_limit: 20,
  owed: 0,
  is_blocked: false,
  premium_price: 10,
  premium_until: null,
  pay_to_phone: "+263770000009",
  pay_to_name: "Maritcho",
};

const LINE: SpendingLine = {
  finished_at: "2026-12-31T22:30:00Z",
  trade: "PLUMBING",
  suburb: "Hillside",
  worker_name: "Tendai Moyo",
  is_crew: false,
  labor_amount: 30,
  materials_amount: 10.1,
  total_amount: 40.1,
  currency: "ECOCASH",
};

function show(ui: React.ReactNode, billing: Partial<MyBilling>, replies: object = {}): void {
  const answers: Record<string, unknown> = {
    "/api/billing/me": { ...BILLING, ...billing },
    "/api/session": { id: "p1", phone: "+263774123089", role: "WORKER", display_name: "Tendai" },
    ...replies,
  };
  vi.stubGlobal("fetch", async (url: string) => {
    const key = Object.keys(answers).find((path) => url.startsWith(path));
    return new Response(JSON.stringify(key ? answers[key] : []), { status: key ? 200 : 404 });
  });
  const client = createQueryClient();
  client.setQueryData(queryKeys.myBilling, { ...BILLING, ...billing });
  render(
    <QueryClientProvider client={client}>
      <SessionProvider>{ui}</SessionProvider>
    </QueryClientProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("what a worker sees", () => {
  it("shows the commission on a price before they agree to it", () => {
    render(<CommissionNote percent={10} price={33.35} />);
    expect(screen.getByText(/\$3\.34 \(10% of \$33\.35/)).toBeInTheDocument();
  });

  it("says nothing about jobs that aren't charged", () => {
    const { container } = render(<CommissionNote percent={null} price={40} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("shows what they owe, where to pay, and each line on request", async () => {
    show(
      <CommissionCard />,
      { owed: 4 },
      {
        "/api/billing/commission": [
          {
            id: "e1",
            kind: "CHARGE",
            amount: "4.00",
            created_at: "2026-12-30T10:00:00Z",
            price: "40.00",
            percent: "10.00",
          },
        ],
      },
    );
    expect(screen.getByText("You owe $4")).toBeInTheDocument();
    expect(screen.getByText("077 000 0009")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "See charges and payments" }));
    expect(await screen.findByText("Finished job: 10% of $40")).toBeInTheDocument();
  });

  it("is told before trying that new jobs are closed", () => {
    show(<BlockedNotice />, { owed: 22, is_blocked: true });
    expect(screen.getByText(/You owe Maritcho \$22/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "How to pay" })).toHaveAttribute(
      "href",
      "/worker/account",
    );
  });

  it("sees nothing while Maritcho isn't charging", () => {
    show(<CommissionCard />, { is_live: false, pay_to_phone: null });
    expect(screen.queryByText("Maritcho commission")).toBeNull();
  });
});

describe("what an employer sees", () => {
  it("offers Premium without the report until it's paid", () => {
    show(<PremiumCard />, {});
    expect(screen.getByText("$10 a month")).toBeInTheDocument();
    expect(screen.queryByText("Monthly spending report")).toBeNull();
  });

  it("shows when Premium ends, and the report", async () => {
    show(
      <PremiumCard />,
      { premium_until: "2027-02-01T10:00:00Z" },
      { "/api/billing/spending": [{ ...LINE, total_amount: "40.10" }] },
    );
    expect(screen.getByText(/Premium until 1 February 2027/)).toBeInTheDocument();
    expect(await screen.findByText(/1 finished job, \$40\.10/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Download for Excel" })).toBeEnabled();
  });

  it("can only ask for checked workers with Premium, but can always stop asking", async () => {
    const onChange = vi.fn<(value: WorkerCheck | null) => void>();
    show(<CheckedWorkersChoice value="ID" onChange={onChange} />, {});
    expect(screen.getByRole("button", { name: "Police clearance" })).toBeDisabled();
    await userEvent.click(screen.getByRole("button", { name: "Anyone" }));
    expect(onChange).toHaveBeenCalledWith(null);
  });
});

describe("the spending report", () => {
  it("uses Zimbabwe's date and never lets a name run as a formula", () => {
    const csv = spendingCsv([LINE, { ...LINE, worker_name: '=HYPERLINK("x","y")', is_crew: true }]);
    const [, first, second] = csv.split("\r\n");
    expect(first).toMatch(
      /^2027-01-01,.*,Worker,Tendai Moyo,Hillside,30\.00,10\.10,40\.10,EcoCash/,
    );
    expect(second).toContain(`"'=HYPERLINK(""x"",""y"")"`);
  });

  it("adds up cash and EcoCash together and ZWG apart", () => {
    const lines: SpendingLine[] = [
      LINE,
      { ...LINE, currency: "USD", total_amount: 0.2 },
      { ...LINE, currency: "ZWG", total_amount: 500 },
    ];
    expect(spendingTotals(lines)).toEqual([
      { currency: "USD", total: 40.3 },
      { currency: "ZWG", total: 500 },
    ]);
  });

  it("lists months back over the new year", () => {
    expect(recentMonths(3, new Date("2026-12-31T23:00:00Z"))).toEqual([
      "2027-01",
      "2026-12",
      "2026-11",
    ]);
  });
});
