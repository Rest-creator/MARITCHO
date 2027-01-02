"use client";

import type { ReactNode } from "react";

import { Sheet } from "@/components/ui/Sheet";

type Props = {
  title: string;
  confirmLabel: string;
  isPending: boolean;
  error: Error | null;
  onConfirm: () => void;
  onClose: () => void;
  children: ReactNode;
};

/** Says what will happen before something that can't be taken back. */
export function ConfirmSheet({
  title,
  confirmLabel,
  isPending,
  error,
  onConfirm,
  onClose,
  children,
}: Props) {
  return (
    <Sheet
      title={title}
      isOpen
      isFitContent
      onClose={onClose}
      footer={
        <button
          type="button"
          className="btn btn--primary btn--cta"
          disabled={isPending}
          onClick={onConfirm}
        >
          {isPending ? "Sending…" : confirmLabel}
        </button>
      }
    >
      {children}
      {error && (
        <p className="field-error" role="alert">
          {error.message}
        </p>
      )}
    </Sheet>
  );
}
