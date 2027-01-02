"use client";

import { useState } from "react";

import type { WorkRef } from "@/core/api/work";
import { ReportSheet, type ReportAbout } from "@/features/reports/ReportSheet";

type Props = {
  work: WorkRef;
  about: ReportAbout;
  otherName: string;
  /** A crew leader who is no longer on the order. */
  personId?: string;
};

/** A quiet way to report the other side of a job, shown once someone is hired. */
export function ReportButton({ work, about, otherName, personId }: Props) {
  const [isOpen, setIsOpen] = useState(false);
  return (
    <>
      <button type="button" className="btn btn--ghost" onClick={() => setIsOpen(true)}>
        Report {otherName}
      </button>
      {isOpen && (
        <ReportSheet
          work={work}
          about={about}
          otherName={otherName}
          personId={personId}
          onClose={() => setIsOpen(false)}
        />
      )}
    </>
  );
}
