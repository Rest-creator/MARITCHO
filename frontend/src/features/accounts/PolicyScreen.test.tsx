import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { PolicyScreen } from "./PolicyScreen";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn(), back: vi.fn() }) }));

describe("PolicyScreen", () => {
  it("gives an email address in the privacy policy, as Google Play requires", () => {
    render(<PolicyScreen title="Privacy Policy" />);

    const link = screen.getByRole("link", { name: /@/ });
    expect(link).toHaveAttribute("href", `mailto:${link.textContent}`);
  });
});
