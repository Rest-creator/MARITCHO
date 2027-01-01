import { useMemo, useState } from "react";

import { findNearestSuburb, mergeSuburbs } from "@/core/format/suburbs";
import { useLocalProfile } from "@/core/session/profile-store";
import { useSession } from "@/core/session/SessionProvider";
import { useServiceAreas, useSuburbs } from "@/features/workers/hooks";

export interface SuburbDraft {
  /** What is in the box now, saved or not. */
  draft: string;
  setDraft: (value: string) => void;
  /** Every suburb the person can pick. */
  options: string[];
  /** The suburb as the server spells it, or null for a write-in it would refuse (422). */
  known: string | null;
  isLocating: boolean;
  /** Fill the box from the phone's location; `report` gets what to tell the person. */
  locate: (report: (message: string) => void) => void;
}

/** The home suburb being edited, shared by the account header and its form. */
export function useSuburbDraft(): SuburbDraft {
  const { user } = useSession();
  const profile = useLocalProfile();
  const serviceAreas = useServiceAreas(user?.role === "WORKER");
  const suburbs = useSuburbs();
  const [override, setOverride] = useState<string | null>(null);
  const [isLocating, setIsLocating] = useState(false);
  const options = useMemo(() => mergeSuburbs(suburbs.data), [suburbs.data]);

  const saved =
    user?.home_suburb ||
    profile.homeSuburb ||
    serviceAreas.data?.[0]?.suburb ||
    profile.lastSuburb ||
    "";
  const draft = override ?? saved;
  const wanted = draft.trim().toLowerCase();

  function locate(report: (message: string) => void): void {
    if (typeof navigator === "undefined" || !("geolocation" in navigator)) {
      report("Location isn't available on this device. Type or pick your suburb.");
      return;
    }
    setIsLocating(true);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        const nearest = findNearestSuburb(coords.latitude, coords.longitude, suburbs.data);
        setOverride(nearest.suburb);
        setIsLocating(false);
        report(`Detected nearest suburb: ${nearest.suburb} (${nearest.distanceKm} km).`);
      },
      () => {
        setIsLocating(false);
        report("Could not get your location. Check location permission or type your suburb.");
      },
      { enableHighAccuracy: true, timeout: 10_000, maximumAge: 60_000 },
    );
  }

  return {
    draft,
    setDraft: setOverride,
    options,
    known: options.find((item) => item.toLowerCase() === wanted) ?? null,
    isLocating,
    locate,
  };
}
