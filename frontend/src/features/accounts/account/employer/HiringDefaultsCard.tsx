"use client";

import { useState } from "react";

import { updateProfile, useLocalProfile, type LocalProfile } from "@/core/session/profile-store";
import { SuburbField } from "@/features/accounts/account/SuburbField";
import type { SuburbDraft } from "@/features/accounts/account/use-suburb-draft";
import { useUpdateUserProfile } from "@/features/workers/hooks";

type Currency = LocalProfile["preferredCurrency"];

type Props = {
  suburb: SuburbDraft;
  preferredCurrency: Currency;
  onCurrencyChange: (currency: Currency) => void;
};

/** Where the client's jobs usually are and how they pay (ADR-002, ADR-004). */
export function HiringDefaultsCard({ suburb, preferredCurrency, onCurrencyChange }: Props) {
  const profile = useLocalProfile();
  // Keep an earlier choice on the list so it can be seen and changed.
  const currencies: Currency[] = [...new Set<Currency>(["USD", "ECOCASH", preferredCurrency])];
  const updateServerProfile = useUpdateUserProfile();
  const [defaultAddress, setDefaultAddress] = useState(profile.lastAddress);
  const [defaultLandmark, setDefaultLandmark] = useState(profile.defaultLandmark);
  const [locationFeedback, setLocationFeedback] = useState<string | null>(null);

  function handleSaveEmployerDefaults(): void {
    const typedSuburb = suburb.draft.trim();
    const cleanSuburb = suburb.known;
    updateProfile({
      homeSuburb: cleanSuburb ?? typedSuburb,
      lastSuburb: cleanSuburb ?? typedSuburb,
      lastAddress: defaultAddress.trim(),
      defaultLandmark: defaultLandmark.trim(),
      preferredCurrency,
    });
    if (cleanSuburb !== null) {
      updateServerProfile.mutate({ home_suburb: cleanSuburb });
    }
    setLocationFeedback("Default job location and payment preferences saved.");
  }

  return (
    <section className="card stack" style={{ gap: 14 }} aria-labelledby="acc-employer-defaults">
      <div>
        <h2 id="acc-employer-defaults" style={{ fontSize: 15, fontWeight: 700 }}>
          Saved job location &amp; payment defaults
        </h2>
        <div className="meta meta--secondary" style={{ marginTop: 2 }}>
          Prefills where your jobs are located and ranks nearby workers around your suburb
        </div>
      </div>

      <SuburbField
        id="acc-employer-suburb"
        label="Default suburb (type or pick)"
        suburb={suburb}
        onEdit={() => setLocationFeedback(null)}
        onMessage={setLocationFeedback}
      />

      <div className="field">
        <label htmlFor="acc-default-address" className="field__label">
          Default house number or street
        </label>
        <input
          id="acc-default-address"
          className="input"
          placeholder="e.g. 1428 Nkulumane 12"
          value={defaultAddress}
          maxLength={500}
          onChange={(event) => {
            setDefaultAddress(event.target.value);
            setLocationFeedback(null);
          }}
        />
      </div>

      <div className="field">
        <label htmlFor="acc-default-landmark" className="field__label">
          Default landmark directions (shared only with hired worker)
        </label>
        <input
          id="acc-default-landmark"
          className="input"
          placeholder="e.g. Green gate opposite the clinic"
          value={defaultLandmark}
          maxLength={300}
          onChange={(event) => {
            setDefaultLandmark(event.target.value);
            setLocationFeedback(null);
          }}
        />
      </div>

      <div className="field">
        <span className="field__label">How you usually pay workers</span>
        <div
          className="segmented segmented--choice"
          role="group"
          aria-label="How you usually pay workers"
          style={{ marginTop: 6 }}
        >
          {currencies.map((curr) => (
            <button
              key={curr}
              type="button"
              className="segmented__tab"
              aria-pressed={preferredCurrency === curr}
              onClick={() => {
                onCurrencyChange(curr);
                setLocationFeedback(null);
              }}
            >
              {curr === "USD" ? "Cash (USD)" : curr === "ECOCASH" ? "EcoCash" : "ZWG"}
            </button>
          ))}
        </div>
      </div>

      <button type="button" className="btn btn--soft" onClick={handleSaveEmployerDefaults}>
        Save hiring defaults
      </button>
      {locationFeedback && (
        <p className="meta text-emerald" role="status">
          {locationFeedback}
        </p>
      )}
    </section>
  );
}
