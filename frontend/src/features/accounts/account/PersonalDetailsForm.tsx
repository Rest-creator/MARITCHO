"use client";

import { useState, type FormEvent } from "react";

import { formatLocalPhone, toInternationalPhone } from "@/core/format/format";
import { updateProfile, useLocalProfile } from "@/core/session/profile-store";
import { useSession } from "@/core/session/SessionProvider";
import { useUpdateUserProfile } from "@/features/workers/hooks";

/** Name, emergency contact and, for workers, a short summary of their trade. */
export function PersonalDetailsForm() {
  const { user } = useSession();
  const profile = useLocalProfile();
  const updateServerProfile = useUpdateUserProfile();
  const isWorker = user?.role === "WORKER";
  const [nameDraft, setNameDraft] = useState<string | null>(null);
  const name = nameDraft ?? (profile.name || user?.display_name || "");
  const [nextOfKinPhoneDraft, setNextOfKinPhoneDraft] = useState<string | null>(null);
  const nextOfKinPhone =
    nextOfKinPhoneDraft ?? formatLocalPhone(user?.next_of_kin_phone ?? profile.nextOfKinPhone);
  const [bio, setBio] = useState(profile.bio);
  const [profileFeedback, setProfileFeedback] = useState<string | null>(null);
  const isPersonalUnchanged =
    name.trim() === (profile.name || user?.display_name || "") &&
    nextOfKinPhone.trim() === formatLocalPhone(user?.next_of_kin_phone ?? profile.nextOfKinPhone) &&
    bio.trim() === profile.bio;

  function handleSavePersonalDetails(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    const trimmedName = name.trim();
    const trimmedKin = nextOfKinPhone.trim();
    const formattedKin = trimmedKin !== "" ? toInternationalPhone(trimmedKin) : "";

    updateProfile({
      name: trimmedName,
      nextOfKinPhone: formattedKin,
      bio: bio.trim(),
    });

    const patch: { display_name?: string; next_of_kin_phone?: string } = {};
    if (trimmedName !== "") {
      patch.display_name = trimmedName;
    }
    patch.next_of_kin_phone = formattedKin;
    updateServerProfile.mutate(patch);
    setProfileFeedback("Saved to your account and this phone.");
  }

  return (
    <form className="card stack" style={{ gap: 12 }} onSubmit={handleSavePersonalDetails}>
      <div>
        <h2 style={{ fontSize: 15, fontWeight: 700 }}>Personal &amp; safety details</h2>
        <div className="meta meta--secondary" style={{ marginTop: 2 }}>
          Your display name and emergency contact on Maritcho
        </div>
      </div>

      <div className="field">
        <label htmlFor="acc-name" className="field__label">
          Name shown in the app
        </label>
        <input
          id="acc-name"
          className="input"
          value={name}
          maxLength={80}
          onChange={(event) => {
            setNameDraft(event.target.value);
            setProfileFeedback(null);
          }}
        />
      </div>

      <div className="field">
        <label htmlFor="acc-kin-phone" className="field__label">
          Next of kin / emergency phone (+263)
        </label>
        <input
          id="acc-kin-phone"
          className="input"
          placeholder="e.g. 077 200 0111"
          value={nextOfKinPhone}
          maxLength={20}
          onChange={(event) => {
            setNextOfKinPhoneDraft(event.target.value);
            setProfileFeedback(null);
          }}
        />
      </div>

      {isWorker && (
        <div className="field">
          <label htmlFor="acc-bio" className="field__label">
            Short trade summary (specialty &amp; tools)
          </label>
          <input
            id="acc-bio"
            className="input"
            placeholder="e.g. Geysers, solar inverters, borehole pumps"
            value={bio}
            maxLength={240}
            onChange={(event) => {
              setBio(event.target.value);
              setProfileFeedback(null);
            }}
          />
        </div>
      )}

      <button type="submit" className="btn btn--soft" disabled={isPersonalUnchanged}>
        Save details
      </button>
      {profileFeedback ? (
        <p className="meta text-emerald" role="status">
          {profileFeedback}
        </p>
      ) : (
        <p className="meta">Saved on this phone and synced to your Maritcho account.</p>
      )}
    </form>
  );
}
