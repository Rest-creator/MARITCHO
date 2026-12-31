import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ALL_SKILLS } from "@/core/format/trades";
import { TradePickerSheet } from "@/features/jobs/TradePickerSheet";

describe("TradePickerSheet", () => {
  it("picks a skill and confirms it", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    const onClose = vi.fn();
    render(<TradePickerSheet isOpen selectedId={null} onClose={onClose} onSelect={onSelect} />);

    expect(screen.getByRole("dialog", { name: "Who do you need?" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Pick a skill" })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Electrician" }));
    await user.click(screen.getByRole("button", { name: "Done — Electrician" }));

    expect(onSelect).toHaveBeenCalledWith(
      expect.objectContaining({ id: "electrician", trade: "ELECTRICAL" }),
    );
    expect(onClose).toHaveBeenCalled();
  });

  it("lets every listed skill be picked, with nothing marked as coming soon", () => {
    render(<TradePickerSheet isOpen selectedId={null} onClose={vi.fn()} onSelect={vi.fn()} />);
    for (const skill of ALL_SKILLS) {
      expect(screen.getByRole("button", { name: skill.label })).toBeEnabled();
    }
    expect(screen.queryByText(/soon/i)).not.toBeInTheDocument();
  });

  it("filters by search", async () => {
    const user = userEvent.setup();
    render(<TradePickerSheet isOpen selectedId={null} onClose={vi.fn()} onSelect={vi.fn()} />);
    await user.type(screen.getByRole("searchbox", { name: "Search skills" }), "sol");
    expect(screen.getByRole("button", { name: "Solar installer" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Plumber" })).not.toBeInTheDocument();
  });

  it("closes on Escape", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    render(<TradePickerSheet isOpen selectedId="plumber" onClose={onClose} onSelect={vi.fn()} />);
    await user.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalled();
  });

  it("allows writing in on top of an existing pick", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    const onClose = vi.fn();
    render(<TradePickerSheet isOpen selectedId="plumber" onClose={onClose} onSelect={onSelect} />);

    await user.type(
      screen.getByRole("textbox", { name: "Write in on top of your pick" }),
      "Geyser & borehole",
    );
    await user.click(screen.getByRole("button", { name: "Done — Plumber — Geyser & borehole" }));

    expect(onSelect).toHaveBeenCalledWith({
      id: "plumber",
      label: "Plumber — Geyser & borehole",
      trade: "PLUMBING",
    });
    expect(onClose).toHaveBeenCalled();
  });
});
