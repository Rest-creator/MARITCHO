"use client";

import { useState, type KeyboardEvent } from "react";

import { axisTop, formatCount, plural } from "@/features/admin/shared/admin-format";
import type { Analytics } from "@/features/admin/api/schemas";

type Day = Analytics["signups_by_day"][number];
type Props = {
  days: readonly Day[];
  /** What is counted, e.g. "Sign-ups". */
  label: string;
  /** One and many, e.g. ["sign-up", "sign-ups"]. */
  unit: readonly [string, string];
};

const DAY_FORMAT = new Intl.DateTimeFormat("en-GB", {
  weekday: "short",
  day: "numeric",
  month: "short",
  timeZone: "UTC",
});

/** The API sends plain calendar days, so they are read and shown as such. */
function dayLabel(day: string): string {
  return DAY_FORMAT.format(new Date(`${day}T00:00:00Z`));
}

/** One count per day. Hover, tap or use the arrow keys to read a day. */
export function DailyChart({ days, label, unit }: Props) {
  const [active, setActive] = useState<number | null>(null);
  const top = axisTop(Math.max(0, ...days.map((day) => day.count)));
  const first = days[0];
  const last = days[days.length - 1];
  const shown = active === null ? undefined : days[active];

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>): void {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    const step = event.key === "ArrowLeft" ? -1 : 1;
    setActive((current) =>
      Math.min(
        days.length - 1,
        Math.max(0, (current ?? days.length - 1) + (current === null ? 0 : step)),
      ),
    );
  }

  return (
    <div>
      <div className="meta day-chart__readout" aria-live="polite">
        {shown ? (
          <>
            <strong>{plural(shown.count, ...unit)}</strong> · {dayLabel(shown.day)}
          </>
        ) : (
          "Tap a bar to see the day"
        )}
      </div>
      <div className="day-chart">
        <div className="day-chart__axis" aria-hidden="true">
          <span>{formatCount(top)}</span>
          <span>{formatCount(top / 2)}</span>
          <span>0</span>
        </div>
        <div
          className="day-chart__plot"
          role="group"
          tabIndex={0}
          aria-label={`${label} per day. Use the left and right arrow keys.`}
          onKeyDown={handleKeyDown}
          onPointerLeave={() => setActive(null)}
          onBlur={() => setActive(null)}
        >
          {days.map((day, index) => (
            <div
              key={day.day}
              className={
                index === active ? "day-chart__slot day-chart__slot--active" : "day-chart__slot"
              }
              onPointerEnter={() => setActive(index)}
              onPointerDown={() => setActive(index)}
            >
              {day.count > 0 && (
                <div className="day-chart__bar" style={{ height: `${(day.count / top) * 100}%` }} />
              )}
            </div>
          ))}
        </div>
      </div>
      {first && last && (
        <div className="day-chart__ends meta" aria-hidden="true">
          <span>{dayLabel(first.day)}</span>
          <span>{dayLabel(last.day)}</span>
        </div>
      )}
      <details className="day-chart__table">
        <summary className="text-link">Show as a table</summary>
        <table>
          <thead>
            <tr>
              <th scope="col">Day</th>
              <th scope="col">{label}</th>
            </tr>
          </thead>
          <tbody>
            {[...days].reverse().map((day) => (
              <tr key={day.day}>
                <td>{dayLabel(day.day)}</td>
                <td>{formatCount(day.count)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}
