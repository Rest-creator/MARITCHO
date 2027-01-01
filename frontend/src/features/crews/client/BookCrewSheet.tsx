"use client";

import { useState } from "react";

import type { CrewMatch, CrewOrderDetail, PaymentMethod } from "@/core/api/schemas";
import { useBookCrew } from "@/features/crews/hooks";
import { ConfirmSheet } from "@/features/crews/shared/ConfirmSheet";
import { PaymentMethodPicker } from "@/features/payments/PaymentMethodPicker";

type Props = { order: CrewOrderDetail; crew: CrewMatch; onClose: () => void };

/** Confirms the crew, how they pay, and that phone numbers are shared. */
export function BookCrewSheet({ order, crew, onClose }: Props) {
  const book = useBookCrew(order.id);
  const [currency, setCurrency] = useState<PaymentMethod>("USD");

  return (
    <ConfirmSheet
      title={`Book ${crew.crew_name ?? "this crew"}?`}
      confirmLabel="Book this crew"
      isPending={book.isPending}
      error={book.error}
      onClose={onClose}
      onConfirm={() => book.mutate({ crew_id: crew.crew_id, currency }, { onSuccess: onClose })}
    >
      <div className="card card--quiet stack">
        <p className="meta" style={{ lineHeight: 1.5 }}>
          The crew leader gives you the full price after seeing the work. You pay the leader
          yourself once the work is done. Maritcho doesn&apos;t hold any money, so don&apos;t pay
          for the whole job upfront.
        </p>
        <p className="meta" style={{ lineHeight: 1.5 }}>
          When you book, the crew leader sees your name, phone number and the address, and you see
          their number, so you can plan the work together.
        </p>
      </div>
      <PaymentMethodPicker value={currency} onChange={setCurrency} />
    </ConfirmSheet>
  );
}
