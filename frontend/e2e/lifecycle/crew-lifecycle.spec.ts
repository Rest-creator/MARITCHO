import { expect, test, type Page } from "@playwright/test";

import { freshPhone, signUp } from "../support/people";

/*
 * Hiring a crew from start to finish against the real backend (ADR-015): a
 * worker starts a crew and invites another, who joins; a client books them;
 * the leader turns it down once, is booked again, prices it, and the client
 * signs it off.
 *
 * Crews are booked whole and matched on their free members, so each run uses
 * its own crew name and looks for it.
 */

const SUBURB = "Hillside";

/**
 * Gives a signed-up worker a trade and an area, the way the skills screen does.
 * Sent from the page: its session cookie is `secure`, so page.request drops it on http.
 */
async function setUpTrade(page: Page): Promise<void> {
  const statuses = await page.evaluate(async (suburb: string) => {
    const post = async (path: string, body: unknown): Promise<number> => {
      const response = await fetch(`/api/workers/me/${path}`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(body),
      });
      return response.status;
    };
    return [
      await post("skills", { trade: "TRENCHING" }),
      await post("service-areas", { suburb, travel_means: "Kombi / bus" }),
    ];
  }, SUBURB);
  expect(statuses).toEqual([201, 201]);
}

async function bookCrew(client: Page, crewName: string): Promise<void> {
  await client
    .locator(".card", { hasText: crewName })
    .getByRole("button", { name: "Choose this crew" })
    .click();
  await expect(client.getByText(/sees your name, phone number and the address/)).toBeVisible();
  await client.getByRole("button", { name: "Book this crew" }).click();
  await expect(client.getByRole("link", { name: /^Call/ })).toBeVisible();
}

test("a crew goes from invited to paid", async ({ browser }) => {
  const crewName = `Moyo Trenching ${Math.random().toString(36).slice(2, 8)}`;
  const lead = await (await browser.newContext()).newPage();
  const mate = await (await browser.newContext()).newPage();
  const client = await (await browser.newContext()).newPage();
  const matePhone = freshPhone();

  await test.step("a worker starts a crew and invites another", async () => {
    await signUp(lead, "worker", "Tendai Moyo", freshPhone());
    await setUpTrade(lead);
    await signUp(mate, "worker", "Sipho Dube", matePhone);
    await setUpTrade(mate);

    await lead.goto("/worker/work");
    await lead.getByRole("link", { name: /My crew/ }).click();
    await lead.getByLabel("Crew name").fill(crewName);
    await lead.getByRole("button", { name: "Start my crew" }).click();
    await expect(lead.getByText("Tendai Moyo (you)")).toBeVisible();
    await lead.getByLabel("Invite a worker by phone number").fill(`0${matePhone}`);
    await lead.getByRole("button", { name: "Invite", exact: true }).click();
    await expect(lead.getByText("Invited, not joined yet")).toBeVisible();
  });

  await test.step("the client can't book the crew before the worker joins", async () => {
    await signUp(client, "buyer", "Rudo Ncube", freshPhone());
    await client.getByRole("link", { name: /Need more than one person/ }).click();
    await client.getByRole("button", { name: /What kind of workers/ }).click();
    await client.getByLabel("Search skills").fill("trench");
    await client.getByRole("button", { name: "Trencher", exact: true }).click();
    await client.getByRole("button", { name: /^Done/ }).click();
    await client.getByLabel("How many workers?").fill("2");
    await client.getByLabel("What is the work?").fill("Dig a 40 metre water trench");
    await client.getByRole("button", { name: /Where is the work/ }).click();
    await client.getByLabel("Street address").fill("12 Site Road");
    await client.getByRole("button", { name: "Use this place" }).click();
    await client.getByRole("button", { name: "Find a crew" }).click();
    await expect(client).toHaveURL(/\/employer\/crews\/[0-9a-f-]{36}$/);
    await expect(client.getByText(crewName)).toHaveCount(0);
  });

  await test.step("the worker joins", async () => {
    await mate.goto("/worker/work");
    await expect(mate.getByText("You're invited to join a crew")).toBeVisible();
    await mate.getByRole("link", { name: /My crew/ }).click();
    await expect(mate.getByText("Led by Tendai Moyo")).toBeVisible();
    await mate.getByRole("button", { name: "Join" }).click();
    await expect(mate.getByRole("button", { name: "Leave crew" })).toBeVisible();
  });

  await test.step("the client books; the leader turns it down", async () => {
    await client.reload();
    await bookCrew(client, crewName);
    await lead.goto("/worker/crew");
    await lead.getByRole("link", { name: /crew of 2/ }).click();
    await expect(lead.getByText("12 Site Road", { exact: false })).toBeVisible();
    await expect(lead.getByRole("link", { name: /^Call/ })).toBeVisible();
    await lead.getByRole("button", { name: "We can't do this job" }).click();
    await lead.getByRole("button", { name: "Turn it down" }).click();
    await expect(lead).toHaveURL(/\/worker\/crew$/);
  });

  await test.step("booked again, priced and signed off", async () => {
    await client.reload();
    await expect(client.getByText(/turned this job down/)).toBeVisible();
    await bookCrew(client, crewName);

    await lead.reload();
    await lead.getByRole("link", { name: /crew of 2/ }).click();
    await lead.getByLabel("Work, whole crew").fill("200");
    await lead.getByLabel("Materials").fill("50");
    await lead.getByRole("button", { name: /^Send price/ }).click();
    await expect(lead.getByText(/The client pays you directly/)).toBeVisible();

    await client.reload();
    await client.getByRole("button", { name: "The work is done" }).click();
    await client.getByRole("button", { name: "Work is done", exact: true }).click();
    await expect(client.getByText("What was done: Work finished")).toBeVisible();
  });

  await test.step("they review each other, and the leader reports not being paid", async () => {
    await client.getByRole("radio", { name: "5 stars" }).click();
    await client.getByRole("button", { name: "Send review" }).click();
    await expect(client.getByText(/Your review is shared when/)).toBeVisible();

    await lead.reload();
    await lead.getByRole("radio", { name: "2 stars" }).click();
    await lead.getByRole("button", { name: "Send review" }).click();
    await expect(lead.getByText("What Rudo said")).toBeVisible();

    await lead.getByRole("button", { name: "Report Rudo" }).click();
    await lead.getByRole("radio", { name: "They didn't pay me" }).click();
    await lead.getByRole("button", { name: "Send report" }).click();
    await expect(lead.getByText("Maritcho has your report.")).toBeVisible();
  });
});
