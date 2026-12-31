import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { createQueryClient } from "@/core/query/query-client";
import { WorkPhotosCard } from "@/features/workers/WorkPhotosCard";

vi.mock("@/core/media/compress-image", () => ({
  compressImage: (file: Blob) => Promise.resolve(file),
}));

const CREATED = "2026-12-31T09:00:00Z";

/** A backend holding `count` photos; returns the live list. */
function stubBackend(count: number) {
  const photos = Array.from({ length: count }, (_, i) => ({
    id: `p${i}`,
    photo_url: `/media/m${i}`,
    created_at: CREATED,
  }));
  let uploads = 0;
  vi.stubGlobal(
    "fetch",
    vi.fn((url: string, init?: RequestInit) => {
      if (url === "/api/media") {
        uploads += 1;
        return Promise.resolve(
          Response.json({ url: `/media/new${uploads}`, content_type: "image/jpeg", size_bytes: 9 }),
        );
      }
      if (init?.method === "POST") {
        const body = JSON.parse(String(init.body)) as { photo_url: string };
        const photo = { id: body.photo_url, photo_url: body.photo_url, created_at: CREATED };
        photos.push(photo);
        return Promise.resolve(Response.json(photo, { status: 201 }));
      }
      if (init?.method === "DELETE") {
        const id = decodeURIComponent(url.split("/").pop() ?? "");
        photos.splice(
          photos.findIndex((photo) => photo.id === id),
          1,
        );
        return Promise.resolve(new Response(null, { status: 204 }));
      }
      return Promise.resolve(Response.json(photos));
    }),
  );
  return photos;
}

function renderCard(): void {
  render(
    <QueryClientProvider client={createQueryClient()}>
      <WorkPhotosCard />
    </QueryClientProvider>,
  );
}

const picture = (name: string): File => new File([name], name, { type: "image/jpeg" });

afterEach(() => vi.unstubAllGlobals());

describe("WorkPhotosCard", () => {
  it("adds the chosen pictures and shows the new count", async () => {
    const user = userEvent.setup();
    const photos = stubBackend(1);
    renderCard();
    await screen.findByText("1 / 10 photos");

    await user.upload(screen.getByTestId("photo-gallery-input"), [picture("a"), picture("b")]);

    expect(await screen.findByText("2 photos added.")).toBeInTheDocument();
    expect(await screen.findByText("3 / 10 photos")).toBeInTheDocument();
    expect(photos).toHaveLength(3);
  });

  it("only takes as many as there is room for, and says so", async () => {
    const user = userEvent.setup();
    const photos = stubBackend(8);
    renderCard();
    await screen.findByText("8 / 10 photos");

    await user.upload(
      screen.getByTestId("photo-gallery-input"),
      ["a", "b", "c"].map((name) => picture(name)),
    );

    expect(await screen.findByText(/1 left out: the most you can show is 10/)).toBeInTheDocument();
    expect(photos).toHaveLength(10);
    expect(await screen.findByRole("button", { name: /Remove a photo to add/ })).toBeDisabled();
  });

  it("loads no pictures until asked, then lets one be removed", async () => {
    const user = userEvent.setup();
    const photos = stubBackend(2);
    renderCard();
    const show = await screen.findByRole("button", { name: "Show 2 photos" });
    expect(screen.queryByRole("img", { name: /photo 1/ })).not.toBeInTheDocument();

    await user.click(show);
    expect(screen.getByRole("img", { name: /photo 1/ })).toHaveAttribute("src", "/api/media/m0");
    await user.click(screen.getByRole("button", { name: "Remove photo 1" }));

    await waitFor(() => expect(screen.getByText("1 / 10 photos")).toBeInTheDocument());
    expect(photos.map((photo) => photo.id)).toEqual(["p1"]);
  });
});
