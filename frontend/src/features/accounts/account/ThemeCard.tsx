"use client";

import { Icon } from "@/components/ui/Icon";
import { updateProfile, useLocalProfile } from "@/core/session/profile-store";

/** Dark or light, saved on this phone. */
export function ThemeCard() {
  const profile = useLocalProfile();
  return (
    <section className="card stack" style={{ gap: 10 }} aria-labelledby="acc-theme-title">
      <div>
        <h2 id="acc-theme-title" style={{ fontSize: 15, fontWeight: 700 }}>
          Theme &amp; appearance
        </h2>
        <div className="meta meta--secondary" style={{ marginTop: 2 }}>
          Choose between our default Royal Indigo dark theme and the White &amp; Blue light theme
        </div>
      </div>
      <div className="segmented segmented--choice" role="group" aria-label="Theme">
        <button
          type="button"
          className="segmented__tab row"
          style={{ justifyContent: "center", gap: 6 }}
          aria-pressed={profile.theme !== "light"}
          onClick={() => updateProfile({ theme: "dark" })}
        >
          <Icon name="moon" size={15} />
          Dark (Default)
        </button>
        <button
          type="button"
          className="segmented__tab row"
          style={{ justifyContent: "center", gap: 6 }}
          aria-pressed={profile.theme === "light"}
          onClick={() => updateProfile({ theme: "light" })}
        >
          <Icon name="sun" size={15} />
          White &amp; Blue
        </button>
      </div>
    </section>
  );
}
