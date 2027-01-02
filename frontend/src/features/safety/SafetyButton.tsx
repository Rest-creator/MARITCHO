"use client";

import { useState } from "react";

import type { PersonTarget } from "@/features/safety/person-target";
import { SafetySheet } from "@/features/safety/SafetySheet";

type Props = {
  target: PersonTarget;
  otherName: string;
  className?: string;
  /** Leave a screen that is empty once they're blocked. */
  onBlocked?: () => void;
};

/** A quiet way to report or block someone, wherever their words or photos are shown. */
export function SafetyButton({
  target,
  otherName,
  className = "btn btn--ghost",
  onBlocked,
}: Props) {
  const [isOpen, setIsOpen] = useState(false);
  return (
    <>
      <button type="button" className={className} onClick={() => setIsOpen(true)}>
        Report or block
      </button>
      {isOpen && (
        <SafetySheet
          target={target}
          otherName={otherName}
          onBlocked={onBlocked}
          onClose={() => setIsOpen(false)}
        />
      )}
    </>
  );
}
