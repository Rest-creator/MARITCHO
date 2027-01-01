"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { BackButton } from "@/components/ui/BackButton";
import { Icon } from "@/components/ui/Icon";
import { Screen } from "@/components/ui/Screen";
import { mergeSuburbs, resolveSuburbForJob } from "@/core/format/suburbs";
import { describeWithSkill, tradeIcon, type SkillOption } from "@/core/format/trades";
import { useDictation } from "@/core/media/use-dictation";
import { updateProfile, useLocalProfile } from "@/core/session/profile-store";
import { PremiumNotice } from "@/features/billing/PremiumNotice";
import { MAX_CREW, MIN_CREW, parseCrewSize } from "@/features/crews/crew-helpers";
import { useRequestCrew } from "@/features/crews/hooks";
import { LocationSheet, type JobLocation } from "@/features/jobs/LocationSheet";
import { TradePickerSheet } from "@/features/jobs/TradePickerSheet";
import { useSuburbs } from "@/features/workers/hooks";

const DESCRIPTION_LIMIT = 300;
const SIZES: readonly number[] = [2, 3, 5, 10];

/** Ask for several workers of one trade at a site. */
export function RequestCrewScreen() {
  const router = useRouter();
  const profile = useLocalProfile();
  const suburbs = useSuburbs();
  const request = useRequestCrew();
  const [skill, setSkill] = useState<SkillOption | null>(null);
  const [size, setSize] = useState("3");
  const [description, setDescription] = useState("");
  const [location, setLocation] = useState<JobLocation>({
    suburb: profile.lastSuburb || profile.homeSuburb,
    address: profile.lastAddress,
    landmark: profile.defaultLandmark,
  });
  const [openSheet, setOpenSheet] = useState<"trade" | "location" | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const dictation = useDictation((text) =>
    setDescription((current) => `${current} ${text}`.trim().slice(0, DESCRIPTION_LIMIT)),
  );

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    const workers = parseCrewSize(size);
    if (skill === null) return setProblem("Pick what kind of workers you need.");
    if (workers === null) return setProblem(`Ask for between ${MIN_CREW} and ${MAX_CREW} workers.`);
    if (description.trim().length < 5) return setProblem("Say a few words about the work.");
    if (location.suburb.trim() === "" || location.address.trim() === "")
      return setProblem("Tell us where the work is.");
    const place = resolveSuburbForJob(
      location.suburb,
      location.address,
      mergeSuburbs(suburbs.data),
    );
    if (!place.isKnownSuburb)
      return setProblem(
        `We don't recognize "${location.suburb}" as a suburb. Pick one from the list.`,
      );
    setProblem(null);
    updateProfile({ lastSuburb: location.suburb, lastAddress: location.address });
    request.mutate(
      {
        trade: skill.trade,
        workers_needed: workers,
        suburb: place.suburb,
        address: place.address,
        problem_description: describeWithSkill(skill, description),
        ...(location.landmark === "" ? {} : { landmark_narrative: location.landmark }),
        ...(typeof location.latitude === "number" && typeof location.longitude === "number"
          ? { latitude: location.latitude, longitude: location.longitude }
          : {}),
      },
      { onSuccess: (order) => router.replace(`/employer/crews/${order.id}`) },
    );
  }

  const errorText = problem ?? request.error?.message;

  return (
    <Screen>
      <form className="stack" style={{ flex: 1, gap: 12 }} onSubmit={handleSubmit} noValidate>
        <div className="topbar">
          <BackButton fallbackHref="/employer" />
          <h1 className="title">Hire a crew</h1>
        </div>

        <PremiumNotice>
          You can ask now and see which crews are free, but booking one is part of Premium.
        </PremiumNotice>

        <button type="button" className="list-row" onClick={() => setOpenSheet("trade")}>
          <div className="icon-tile icon-tile--amber">
            <Icon name={skill ? tradeIcon(skill.trade) : "search"} />
          </div>
          <span className="grow" style={{ textAlign: "left" }}>
            <span className="label">What kind of workers?</span>
            <span className="strong" style={{ display: "block" }}>
              {skill?.label ?? "Pick a skill"}
            </span>
          </span>
          <Icon name="chevronRight" size={18} />
        </button>

        <div className="card card--compact stack" style={{ gap: 10 }}>
          <label htmlFor="crew-size" className="label">
            How many workers?
          </label>
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            {SIZES.map((option) => (
              <button
                key={option}
                type="button"
                className="filter-chip"
                aria-pressed={size === String(option)}
                onClick={() => setSize(String(option))}
              >
                {option}
              </button>
            ))}
            <input
              id="crew-size"
              className="input"
              style={{ width: 96 }}
              inputMode="numeric"
              maxLength={4}
              value={size}
              onChange={(event) => setSize(event.target.value.replace(/\D/g, ""))}
            />
          </div>
        </div>

        <div className="card card--compact stack" style={{ gap: 10 }}>
          <label htmlFor="crew-work" className="label">
            What is the work?
          </label>
          <textarea
            id="crew-work"
            className="textarea"
            rows={4}
            maxLength={DESCRIPTION_LIMIT}
            placeholder="e.g. Build a boundary wall, about 60 metres. Bricks are on site."
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
          {dictation.isSupported && (
            <button
              type="button"
              className="btn btn--soft btn--sm"
              aria-pressed={dictation.isListening}
              onClick={dictation.isListening ? dictation.stop : dictation.start}
            >
              <Icon name={dictation.isListening ? "stop" : "mic"} size={16} />
              {dictation.isListening ? "Stop listening" : "Say it instead"}
            </button>
          )}
        </div>

        <button type="button" className="list-row" onClick={() => setOpenSheet("location")}>
          <div className="icon-tile icon-tile--emerald">
            <Icon name="pin" />
          </div>
          <span className="grow" style={{ textAlign: "left" }}>
            <span className="label">Where is the work?</span>
            <span className="strong" style={{ display: "block" }}>
              {location.address === ""
                ? "Add the address"
                : [location.address, location.suburb].filter(Boolean).join(", ")}
            </span>
          </span>
          <Icon name="chevronRight" size={18} />
        </button>

        {errorText && (
          <p className="field-error" role="alert">
            {errorText}
          </p>
        )}
        <div className="spacer" />
        <button type="submit" className="btn btn--primary btn--cta" disabled={request.isPending}>
          {request.isPending ? "Looking…" : "Find a crew"}
        </button>
      </form>

      {openSheet === "trade" && (
        <TradePickerSheet
          isOpen
          selectedId={skill?.id ?? null}
          onClose={() => setOpenSheet(null)}
          onSelect={setSkill}
        />
      )}
      {openSheet === "location" && (
        <LocationSheet
          isOpen
          value={location}
          onClose={() => setOpenSheet(null)}
          onSave={setLocation}
        />
      )}
    </Screen>
  );
}
