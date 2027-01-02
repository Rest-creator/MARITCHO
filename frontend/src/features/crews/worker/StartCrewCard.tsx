"use client";

import { useState, type FormEvent } from "react";

import { useStartCrew } from "@/features/crews/hooks";

/** For a worker who doesn't lead a crew yet. */
export function StartCrewCard() {
  const start = useStartCrew();
  const [name, setName] = useState("");
  const canStart = name.trim().length >= 2 && !start.isPending;

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (canStart) start.mutate(name.trim());
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h2 className="section-title">Start your own crew</h2>
      <p className="meta" style={{ lineHeight: 1.5 }}>
        Clients with big jobs book a whole crew at once. You lead: you agree the price with the
        client, they pay you, and you pay your crew.
      </p>
      <label className="field">
        <span className="field__label">Crew name</span>
        <input
          className="input"
          maxLength={100}
          placeholder="e.g. Moyo Builders"
          value={name}
          onChange={(event) => setName(event.target.value)}
        />
      </label>
      {start.error && (
        <p className="field-error" role="alert">
          {start.error.message}
        </p>
      )}
      <button type="submit" className="btn btn--primary" disabled={!canStart}>
        {start.isPending ? "Starting…" : "Start my crew"}
      </button>
    </form>
  );
}
