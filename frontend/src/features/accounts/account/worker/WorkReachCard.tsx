"use client";

import { useState } from "react";

import { Switch } from "@/components/ui/Switch";
import {
  MAX_TRAVEL_KM,
  MIN_TRAVEL_KM,
  TRAVEL_MEANS_OPTIONS,
  clampTravelKm,
} from "@/core/format/travel";
import { updateProfile, useLocalProfile } from "@/core/session/profile-store";
import { useSession } from "@/core/session/SessionProvider";
import { SuburbField } from "@/features/accounts/account/SuburbField";
import type { SuburbDraft } from "@/features/accounts/account/use-suburb-draft";
import {
  useRegisterServiceArea,
  useServiceAreas,
  useUpdateUserProfile,
} from "@/features/workers/hooks";

type Props = { suburb: SuburbDraft };

/** Whether the worker can be booked now, and how far they go for work. */
export function WorkReachCard({ suburb }: Props) {
  const { user } = useSession();
  const profile = useLocalProfile();
  const serviceAreas = useServiceAreas();
  const registerServiceArea = useRegisterServiceArea();
  const updateServerProfile = useUpdateUserProfile();
  const [travelDraft, setTravelDraft] = useState<number | null>(null);
  const travelKm: number = clampTravelKm(travelDraft ?? user?.travel_km ?? profile.travelKm);
  const [travelMeans, setTravelMeans] = useState(
    serviceAreas.data?.[0]?.travel_means || profile.travelMeans || "Kombi / bus",
  );
  const [locationFeedback, setLocationFeedback] = useState<string | null>(null);

  function handleSaveWorkerReach(): void {
    const cleanSuburb = suburb.known;
    updateProfile({
      travelKm,
      homeSuburb: cleanSuburb ?? suburb.draft.trim(),
      travelMeans,
    });
    updateServerProfile.mutate({
      travel_km: travelKm,
      ...(cleanSuburb !== null ? { home_suburb: cleanSuburb } : {}),
    });
    if (cleanSuburb !== null) {
      const alreadyRegistered = (serviceAreas.data ?? []).some(
        (area) =>
          area.suburb.toLowerCase() === cleanSuburb.toLowerCase() &&
          (area.travel_means ?? "") === travelMeans,
      );
      if (!alreadyRegistered) {
        registerServiceArea.mutate({ suburb: cleanSuburb, travel_means: travelMeans });
      }
    }
    setLocationFeedback(
      cleanSuburb !== null || suburb.draft.trim() === ""
        ? "Work reach and suburb saved."
        : "Work reach saved. Pick a suburb from the list so clients nearby can find you.",
    );
  }

  return (
    <section className="card stack" style={{ gap: 14 }} aria-labelledby="acc-reach-title">
      <div className="row row--between">
        <div>
          <h2 id="acc-reach-title" style={{ fontSize: 15, fontWeight: 700 }}>
            Availability &amp; travel reach
          </h2>
          <div className="meta meta--secondary" style={{ marginTop: 2 }}>
            Control when clients can book you and how far you travel
          </div>
        </div>
        <Switch
          isOn={profile.isAvailable}
          label="Available for work"
          onToggle={(next) => {
            updateProfile({ isAvailable: next });
            updateServerProfile.mutate({ is_available: next });
          }}
        />
      </div>

      <div className="field">
        <div className="row row--between">
          <label htmlFor="acc-travel-km" className="field__label">
            Maximum travel distance
          </label>
          <span className="text-amber" style={{ fontSize: 14, fontWeight: 700 }}>
            {travelKm} km
          </span>
        </div>
        <input
          id="acc-travel-km"
          className="range"
          type="range"
          min={MIN_TRAVEL_KM}
          max={MAX_TRAVEL_KM}
          value={travelKm}
          aria-valuetext={`${travelKm} kilometres`}
          onChange={(event) => {
            setTravelDraft(clampTravelKm(Number(event.target.value)));
            setLocationFeedback(null);
          }}
        />
      </div>

      <SuburbField
        id="acc-suburb-input"
        label="Home suburb (type or pick)"
        suburb={suburb}
        onEdit={() => setLocationFeedback(null)}
        onMessage={setLocationFeedback}
      />

      <div className="field">
        <span className="field__label">How you travel to jobs</span>
        <div className="chip-list" style={{ marginTop: 6, gap: 6 }}>
          {TRAVEL_MEANS_OPTIONS.map((mode) => (
            <button
              key={mode}
              type="button"
              className={travelMeans === mode ? "tag tag--verified" : "tag"}
              onClick={() => {
                setTravelMeans(mode);
                setLocationFeedback(null);
              }}
            >
              {mode}
            </button>
          ))}
        </div>
      </div>

      <button type="button" className="btn btn--soft" onClick={handleSaveWorkerReach}>
        Save work reach
      </button>
      {locationFeedback && (
        <p className="meta text-emerald" role="status">
          {locationFeedback}
        </p>
      )}
    </section>
  );
}
