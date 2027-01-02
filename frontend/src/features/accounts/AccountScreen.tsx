"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";

import { Celebration } from "@/components/ui/Celebration";
import { Icon } from "@/components/ui/Icon";
import { Screen } from "@/components/ui/Screen";
import type { Grade } from "@/core/api/schemas";
import { gradeLabel } from "@/core/format/format";
import { updateProfile, useLocalProfile } from "@/core/session/profile-store";
import { useSession } from "@/core/session/SessionProvider";
import { HiringDefaultsCard } from "@/features/accounts/account/employer/HiringDefaultsCard";
import { HiringOverviewCard } from "@/features/accounts/account/employer/HiringOverviewCard";
import { IdentityCard } from "@/features/accounts/account/IdentityCard";
import { PersonalDetailsForm } from "@/features/accounts/account/PersonalDetailsForm";
import { ThemeCard } from "@/features/accounts/account/ThemeCard";
import { useSuburbDraft } from "@/features/accounts/account/use-suburb-draft";
import { GRADE_ORDER } from "@/features/accounts/account/worker/grade-tiers";
import { SkillsCard } from "@/features/accounts/account/worker/SkillsCard";
import { StandingCard } from "@/features/accounts/account/worker/StandingCard";
import { VettingCard } from "@/features/accounts/account/worker/VettingCard";
import { WorkReachCard } from "@/features/accounts/account/worker/WorkReachCard";
import { CommissionCard } from "@/features/billing/CommissionCard";
import { PremiumCard } from "@/features/billing/PremiumCard";
import { BlockedPeopleCard } from "@/features/safety/BlockedPeopleCard";
import { useStanding, useWorkerVetting } from "@/features/workers/hooks";

type Props = { tabBar: ReactNode };

/** The account page: each section is its own file under `account/`. */
export function AccountScreen({ tabBar }: Props) {
  const { user, signOut } = useSession();
  const profile = useLocalProfile();
  const isWorker = user?.role === "WORKER";
  const standing = useStanding(isWorker);
  const vetting = useWorkerVetting(isWorker);
  const suburb = useSuburbDraft();
  const [preferredCurrency, setPreferredCurrency] = useState(profile.preferredCurrency);

  const currentGrade: Grade = vetting.data?.grade ?? standing.data?.grade ?? "REGISTERED";
  // Only once the server has confirmed the tier, and only for a tier this phone hasn't celebrated.
  const gradeToCelebrate: Grade | null =
    isWorker &&
    vetting.isSuccess &&
    GRADE_ORDER[currentGrade] > GRADE_ORDER[profile.celebratedGrade]
      ? currentGrade
      : null;

  return (
    <Screen glow={isWorker ? "worker" : "employer"} hasTabBar>
      <header className="topbar topbar--split">
        <div>
          <div className="meta" style={{ fontSize: 13 }}>
            Maritcho account
          </div>
          <h1 className="title title--page">{isWorker ? "My profile" : "Account"}</h1>
        </div>
        {isWorker && user?.id && (
          <Link href={`/employer/workers/${user.id}`} className="btn btn--sm btn--soft">
            <Icon name="user" size={15} />
            Public view
          </Link>
        )}
      </header>

      <IdentityCard
        currentGrade={currentGrade}
        suburb={suburb.draft}
        preferredCurrency={preferredCurrency}
      />

      {isWorker ? (
        <>
          <StandingCard />
          <CommissionCard />
          <WorkReachCard suburb={suburb} />
          <VettingCard currentGrade={currentGrade} />
          <SkillsCard />
        </>
      ) : (
        <>
          <HiringOverviewCard preferredCurrency={preferredCurrency} />
          <PremiumCard />
          <HiringDefaultsCard
            suburb={suburb}
            preferredCurrency={preferredCurrency}
            onCurrencyChange={setPreferredCurrency}
          />
        </>
      )}

      <PersonalDetailsForm />
      <BlockedPeopleCard />
      <ThemeCard />

      {/* Legal & Sign Out */}
      <section className="card stack" style={{ gap: 8 }}>
        <div className="row row--between meta">
          <Link href="/terms" className="text-link">
            Terms and Conditions
          </Link>
          <Link href="/privacy" className="text-link">
            Privacy Policy
          </Link>
        </div>
        <button type="button" className="btn btn--block" onClick={() => void signOut()}>
          <Icon name="logout" size={18} />
          Sign out
        </button>
        <Link href="/delete-account" className="text-link" style={{ alignSelf: "center" }}>
          Delete my account
        </Link>
      </section>

      {gradeToCelebrate !== null && (
        <Celebration
          title={`You're now ${gradeLabel(gradeToCelebrate)}`}
          detail="Clients nearby see your new badge, and higher tiers are shown first."
          onDone={() => updateProfile({ celebratedGrade: gradeToCelebrate })}
        />
      )}

      {tabBar}
    </Screen>
  );
}
