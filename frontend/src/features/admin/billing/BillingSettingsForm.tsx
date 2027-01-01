"use client";

import { useState, type FormEvent } from "react";

import { formatLocalPhone, toInternationalPhone } from "@/core/format/format";
import { parseAmount } from "@/core/format/money-input";
import { useSaveBillingSettings, type BillingSettings } from "@/features/admin/api/billing";

type Props = { settings: BillingSettings };

/** The rates, and the number people pay. Saving a number for the first time starts charging. */
export function BillingSettingsForm({ settings }: Props) {
  const save = useSaveBillingSettings();
  const isLive = settings.pay_to_phone !== null;
  const [percent, setPercent] = useState(String(settings.commission_percent));
  const [limit, setLimit] = useState(String(settings.owing_limit));
  const [price, setPrice] = useState(String(settings.premium_price));
  const [phone, setPhone] = useState(
    settings.pay_to_phone === null ? "" : `0${formatLocalPhone(settings.pay_to_phone)}`,
  );
  const [name, setName] = useState(settings.pay_to_name ?? "");
  const [problem, setProblem] = useState<string | null>(null);

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    const commissionPercent = percent.trim() === "0" ? 0 : parseAmount(percent);
    const owingLimit = parseAmount(limit);
    const premiumPrice = parseAmount(price);
    if (commissionPercent === null || owingLimit === null || premiumPrice === null)
      return setProblem("Fill in the commission, the limit and the Premium price.");
    const payTo = phone.trim() === "" ? null : toInternationalPhone(phone);
    if (payTo !== null && !/^\+263\d{9}$/.test(payTo))
      return setProblem("Write the EcoCash number like 077 123 4567.");
    setProblem(null);
    save.mutate({
      commission_percent: commissionPercent,
      owing_limit: owingLimit,
      premium_price: premiumPrice,
      pay_to_phone: payTo,
      pay_to_name: name.trim() === "" ? null : name.trim(),
    });
  }

  const numbers = [
    ["Commission (% of the full price)", percent, setPercent],
    ["No new jobs once a worker owes (US$)", limit, setLimit],
    ["Premium, per month (US$)", price, setPrice],
  ] as const;

  return (
    <form className="card stack" style={{ gap: 14 }} onSubmit={handleSubmit} noValidate>
      <h2 className="section-title">What Maritcho charges</h2>
      {!isLive && (
        <p className="banner banner--amber">
          Nothing is charged yet, and Premium features are open to everyone. Add the EcoCash number
          people should pay to start charging. You can change the number later, but not remove it.
        </p>
      )}
      {numbers.map(([label, value, setValue]) => (
        <label key={label} className="field">
          <span className="field__label">{label}</span>
          <input
            className="input"
            inputMode="decimal"
            maxLength={8}
            value={value}
            onChange={(event) => setValue(event.target.value.replace(/[^\d.]/g, ""))}
          />
        </label>
      ))}
      <label className="field">
        <span className="field__label">EcoCash number people pay</span>
        <input
          className="input"
          inputMode="tel"
          maxLength={20}
          placeholder="077 123 4567"
          value={phone}
          onChange={(event) => setPhone(event.target.value)}
        />
      </label>
      <label className="field">
        <span className="field__label">Name EcoCash shows for that number (optional)</span>
        <input
          className="input"
          maxLength={100}
          value={name}
          onChange={(event) => setName(event.target.value)}
        />
      </label>
      <p className="meta">A new commission rate applies to jobs hired from now on.</p>
      {(problem ?? save.error?.message) && (
        <p className="field-error" role="alert">
          {problem ?? save.error?.message}
        </p>
      )}
      {save.isSuccess && !problem && (
        <p className="meta text-emerald" role="status">
          Saved.
        </p>
      )}
      <button type="submit" className="btn btn--primary" disabled={save.isPending}>
        {save.isPending
          ? "Saving…"
          : !isLive && phone.trim() !== ""
            ? "Save and start charging"
            : "Save"}
      </button>
    </form>
  );
}
