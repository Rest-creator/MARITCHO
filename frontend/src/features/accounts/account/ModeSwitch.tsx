"use client";

import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { queryKeys } from "@/core/query/keys";
import { hasBothSides } from "@/core/session/roles";
import { homeFor, useSession, type SignInRole } from "@/core/session/SessionProvider";
import { useUpdateUserProfile } from "@/features/workers/hooks";

/** One account hires and finds work (WEB-011); this picks the side in use. */
export function ModeSwitch() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { user } = useSession();
  const updateServerProfile = useUpdateUserProfile();
  const [isSwitchingRole, setIsSwitchingRole] = useState(false);
  const isWorker = user?.role === "WORKER";

  async function handleRoleSwitch(targetRole: SignInRole): Promise<void> {
    if (!user || user.role === targetRole || isSwitchingRole) return;
    setIsSwitchingRole(true);
    try {
      const updated = await updateServerProfile.mutateAsync({ role: targetRole });
      queryClient.setQueryData(queryKeys.session, updated);
      router.replace(homeFor(targetRole));
    } catch {
      setIsSwitchingRole(false);
    }
  }

  return (
    <div
      className="stack"
      style={{
        gap: 6,
        paddingTop: 10,
        borderTop: "1px solid var(--line)",
      }}
    >
      <div className="row row--between">
        <span className="meta meta--secondary" style={{ fontSize: 12, fontWeight: 600 }}>
          Use Maritcho right now to
        </span>
        {isSwitchingRole && <span className="meta">Switching…</span>}
      </div>
      <p className="meta" style={{ lineHeight: 1.45 }}>
        {hasBothSides(user)
          ? "This account hires and finds work. Switching keeps both profiles, jobs and messages."
          : "One account can do both. Switching sets up the other side and keeps everything you have now."}
      </p>
      <div className="segmented segmented--choice" role="group" aria-label="Account mode">
        <button
          type="button"
          className="segmented__tab"
          aria-pressed={!isWorker}
          disabled={isSwitchingRole}
          onClick={() => void handleRoleSwitch("BUYER")}
        >
          Hire help (Employer)
        </button>
        <button
          type="button"
          className="segmented__tab"
          aria-pressed={isWorker}
          disabled={isSwitchingRole}
          onClick={() => void handleRoleSwitch("WORKER")}
        >
          Find work (Worker)
        </button>
      </div>
    </div>
  );
}
