"use client";

import { Avatar } from "@/components/ui/Avatar";
import { Icon } from "@/components/ui/Icon";
import type { Grade } from "@/core/api/schemas";
import {
  formatLocalPhone,
  formatShortDate,
  gradeLabel,
  isVerifiedGrade,
} from "@/core/format/format";
import { useLocalProfile, type LocalProfile } from "@/core/session/profile-store";
import { useSession } from "@/core/session/SessionProvider";
import { ModeSwitch } from "@/features/accounts/account/ModeSwitch";
import { policeClearanceCopy } from "@/features/accounts/vetting-status";
import { useWorkerVetting } from "@/features/workers/hooks";

type Props = {
  currentGrade: Grade;
  suburb: string;
  preferredCurrency: LocalProfile["preferredCurrency"];
};

/** Who is signed in, their badges, and which side of Maritcho they are using. */
export function IdentityCard({ currentGrade, suburb, preferredCurrency }: Props) {
  const { user } = useSession();
  const profile = useLocalProfile();
  const isWorker = user?.role === "WORKER";
  const vetting = useWorkerVetting(isWorker);
  const displayName = profile.name || user?.display_name || "Your account";
  const displayPhone = formatLocalPhone(user?.phone ?? profile.phone);
  // ADR-010: badges follow the Maritcho team's review, not the upload.
  const hasPoliceClearance = policeClearanceCopy(vetting.data).state === "VERIFIED";

  return (
    <section className="card stack" style={{ gap: 14 }}>
      <div className="row" style={{ gap: 14, alignItems: "center" }}>
        <Avatar
          name={displayName}
          seed={user?.id ?? displayName}
          size="lg"
          isOnline={isWorker ? profile.isAvailable : true}
        />
        <div className="grow">
          <div className="row row--tight">
            <div style={{ fontSize: 18, fontWeight: 700 }}>{displayName}</div>
            {isWorker && isVerifiedGrade(currentGrade) && (
              <span className="text-emerald" style={{ display: "inline-flex" }}>
                <Icon name="shieldCheck" size={18} label="Checked by Maritcho" />
              </span>
            )}
          </div>
          <div className="meta meta--secondary" style={{ marginTop: 2 }}>
            +263 {displayPhone} · {isWorker ? "Finds work" : "Hires help"}
            {user?.created_at ? ` · Joined ${formatShortDate(user.created_at)}` : ""}
          </div>
          <div className="chip-list" style={{ marginTop: 8, gap: 6 }}>
            <span
              className={isWorker && isVerifiedGrade(currentGrade) ? "tag tag--verified" : "tag"}
            >
              {isWorker ? gradeLabel(currentGrade) : "Verified Employer"}
            </span>
            {isWorker && hasPoliceClearance && (
              <span className="tag tag--verified">
                <Icon name="shieldCheck" size={12} />
                Police Cleared
              </span>
            )}
            {suburb.trim() !== "" && (
              <span className="tag">
                <Icon name="pin" size={12} />
                {suburb.trim()}
              </span>
            )}
            {!isWorker && <span className="tag">Pays in {preferredCurrency}</span>}
          </div>
        </div>
      </div>

      <ModeSwitch />
    </section>
  );
}
