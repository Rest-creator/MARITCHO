import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { createQueryClient } from "@/core/query/query-client";
import { AdminBillingScreen } from "@/features/admin/billing/AdminBillingScreen";
import { PersonBillingCard } from "@/features/admin/users/PersonBillingCard";

vi.mock("next/navigation", () => ({ usePathname: () => "/admin/billing" }));

const SETTINGS = {
  commission_percent: "10.00",
  owing_limit: "20.00",
  premium_price: "10.00",
  pay_to_phone: null,
  pay_to_name: null,
};
const OVERVIEW = {
  settings: SETTINGS,
  owed_total: "22.00",
  commission_paid: "8.00",
  premium_paid: "10.00",
  premium_people: 1,
  owing: [
    { person_id: "w1", name: "Tendai", phone: "+263774123089", owed: "22.00", is_blocked: true },
  ],
};
const PERSON = {
  owed: "4.00",
  is_blocked: false,
  premium_until: null,
  entries: [],
  premium: [],
};

function show(ui: React.ReactNode, reply: unknown) {
  const sent: { url: string; method: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    if (init?.method && init.method !== "GET") {
      sent.push({ url, method: init.method, body: JSON.parse(String(init.body)) });
      if (init.method === "POST") return new Response(null, { status: 204 });
      return new Response(String(init.body), { status: 200 });
    }
    return new Response(JSON.stringify(reply), { status: 200 });
  });
  render(<QueryClientProvider client={createQueryClient()}>{ui}</QueryClientProvider>);
  return sent;
}

afterEach(() => vi.unstubAllGlobals());

describe("AdminBillingScreen", () => {
  it("says nothing is charged until there is a number, then saves it", async () => {
    const sent = show(<AdminBillingScreen />, OVERVIEW);
    expect(await screen.findByText(/Nothing is charged yet/)).toBeInTheDocument();
    expect(screen.getByText("Owes $22, can't take new jobs")).toBeInTheDocument();
    const phone = screen.getByLabelText("EcoCash number people pay");
    await userEvent.type(phone, "0771");
    await userEvent.click(screen.getByRole("button", { name: "Save and start charging" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Write the EcoCash number");
    expect(sent).toEqual([]);
    await userEvent.type(phone, " 234 567");
    await userEvent.click(screen.getByRole("button", { name: "Save and start charging" }));
    await waitFor(() =>
      expect(sent).toEqual([
        {
          url: "/api/ops/billing/settings",
          method: "PUT",
          body: {
            commission_percent: 10,
            owing_limit: 20,
            premium_price: 10,
            pay_to_phone: "+263771234567",
            pay_to_name: null,
          },
        },
      ]),
    );
  });
});

describe("PersonBillingCard", () => {
  it("records a worker's payment with its reference", async () => {
    const sent = show(<PersonBillingCard userId="w1" roles={["WORKER"]} />, PERSON);
    expect(await screen.findByText("Owes $4")).toBeInTheDocument();
    expect(screen.queryByText("Premium")).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: "Record a payment" }));
    expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
    await userEvent.type(screen.getByLabelText("EcoCash reference"), "MP27");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    await waitFor(() =>
      expect(sent[0]?.body).toEqual({ kind: "PAYMENT", amount: "4.00", note: "MP27" }),
    );
  });

  it("adds months of Premium for an employer", async () => {
    const sent = show(<PersonBillingCard userId="c1" roles={["BUYER"]} />, PERSON);
    await userEvent.click(await screen.findByRole("button", { name: "Add Premium" }));
    await userEvent.click(screen.getByRole("button", { name: "3 months" }));
    await userEvent.type(screen.getByLabelText("EcoCash reference"), "MP28");
    await userEvent.click(screen.getByRole("button", { name: "Add 3 months" }));
    await waitFor(() => expect(sent[0]?.body).toEqual({ months: "3", reference: "MP28" }));
  });
});
