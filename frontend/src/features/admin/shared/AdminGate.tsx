"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";

import { Screen } from "@/components/ui/Screen";
import { Skeleton } from "@/components/ui/States";
import { canActAs } from "@/core/session/roles";
import { homeFor, useSession } from "@/core/session/SessionProvider";

type Props = { children: ReactNode };

/** Staff only. This just picks the page: the backend checks the role on every request. */
export function AdminGate({ children }: Props) {
  const { user, isLoading } = useSession();
  const router = useRouter();
  const isStaff = canActAs(user, "OPS");

  useEffect(() => {
    if (isLoading || isStaff) return;
    router.replace(user === null ? "/signup?mode=login&next=/admin" : homeFor(user.role));
  }, [isLoading, isStaff, user, router]);

  if (!isStaff) {
    return (
      <Screen glow="plain">
        <Skeleton height={56} />
        <Skeleton height={140} count={3} />
      </Screen>
    );
  }
  return <>{children}</>;
}
