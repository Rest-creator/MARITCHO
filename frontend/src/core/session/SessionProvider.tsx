"use client";

import { createContext, use, useEffect, useMemo, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { ApiError } from "@/core/api/http";
import { userSchema, type User } from "@/core/api/schemas";
import { queryKeys } from "@/core/query/keys";
import { UNAUTHORIZED_EVENT } from "@/core/query/query-client";
import { clampTravelKm } from "@/core/format/travel";
import {
  clearProfile,
  readProfile,
  updateProfile,
  useLocalProfile,
} from "@/core/session/profile-store";

export type SignInRole = "BUYER" | "WORKER";

export interface SignInInput {
  phone: string;
  password: string;
}

export interface SignUpInput {
  phone: string;
  password: string;
  name: string;
  role: SignInRole;
}

type SessionRequest = ({ mode: "signup" } & SignUpInput) | ({ mode: "signin" } & SignInInput);

interface SessionValue {
  user: User | null;
  isLoading: boolean;
  signUp: (input: SignUpInput) => Promise<User>;
  signIn: (input: SignInInput) => Promise<User>;
  isSigningIn: boolean;
  signInError: string | null;
  /** Sign out, then go to `redirectTo` (the welcome screen by default). */
  signOut: (redirectTo?: string) => Promise<void>;
}

const SessionContext = createContext<SessionValue | null>(null);

async function readJson(response: Response): Promise<unknown> {
  return response.json().catch(() => null);
}

function detailOf(payload: unknown, fallback: string): string {
  if (typeof payload === "object" && payload !== null && "detail" in payload) {
    const detail = (payload as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
  }
  return fallback;
}

async function fetchSession(): Promise<User | null> {
  const response = await fetch("/api/session", { credentials: "same-origin" }).catch(() => {
    throw new ApiError("You're offline.", 0);
  });
  if (response.status === 401) {
    return null;
  }
  if (!response.ok) {
    throw new ApiError("Could not check your sign-in", response.status);
  }
  return userSchema.nullable().parse(await readJson(response));
}

async function postSession(input: SessionRequest): Promise<User> {
  const response = await fetch("/api/session", {
    method: "POST",
    credentials: "same-origin",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(input),
  }).catch(() => {
    throw new ApiError("You're offline. Connect to sign in.", 0);
  });
  const payload = await readJson(response);
  if (!response.ok) {
    throw new ApiError(detailOf(payload, "Sign-in failed. Please try again."), response.status);
  }
  return userSchema.parse(payload);
}

/** Where each role lands after signing in. */
export function homeFor(role: User["role"]): string {
  if (role === "OPS") return "/admin";
  return role === "WORKER" ? "/worker" : "/employer";
}

type Props = { children: ReactNode };

export function SessionProvider({ children }: Props) {
  const queryClient = useQueryClient();
  const router = useRouter();
  const localProfile = useLocalProfile();

  const session = useQuery({
    queryKey: queryKeys.session,
    queryFn: fetchSession,
    staleTime: 0,
    refetchOnMount: "always",
  });

  useEffect(() => {
    const user = session.data;
    // `session.data` can be one render behind a sign-out; the cache is not.
    if (!user || !queryClient.getQueryData(queryKeys.session)) return;
    if (user.role === "BUYER") {
      queryClient.removeQueries({ queryKey: queryKeys.assignedJobs });
      queryClient.removeQueries({ queryKey: queryKeys.openJobs });
      queryClient.removeQueries({ queryKey: queryKeys.myOffers });
      queryClient.removeQueries({ queryKey: queryKeys.workerWorkScreen });
      queryClient.removeQueries({ queryKey: queryKeys.workerHomeScreen });
    } else if (user.role === "WORKER") {
      queryClient.removeQueries({ queryKey: queryKeys.myJobs });
    }
    const patch: Parameters<typeof updateProfile>[0] = {};
    if (localProfile.phone === "" && user.phone) patch.phone = user.phone;
    if (localProfile.name === "" && user.display_name) patch.name = user.display_name;
    if (typeof user.is_available === "boolean" && user.is_available !== localProfile.isAvailable) {
      patch.isAvailable = user.is_available;
    }
    // The account is the source of truth for reach (it filters jobs on Home),
    // so a value saved on another device — or before the old 25 km cap was
    // lifted — replaces this phone's copy.
    if (typeof user.travel_km === "number" && user.travel_km !== localProfile.travelKm) {
      patch.travelKm = clampTravelKm(user.travel_km);
    }
    if (localProfile.homeSuburb === "" && user.home_suburb) {
      patch.homeSuburb = user.home_suburb;
    }
    if (localProfile.nextOfKinPhone === "" && user.next_of_kin_phone) {
      patch.nextOfKinPhone = user.next_of_kin_phone;
    }
    if (Object.keys(patch).length > 0) {
      updateProfile(patch);
    }
  }, [session.data, localProfile, queryClient]);

  const signInMutation = useMutation({
    mutationFn: postSession,
    meta: { isSignIn: true },
    onSuccess: (user) => {
      // After an expired session, someone else may be signing in on this device.
      const lastPhone = readProfile().phone;
      if (lastPhone !== "" && lastPhone !== user.phone) clearProfile();
      queryClient.clear();
      queryClient.setQueryData(queryKeys.session, user);
    },
  });

  useEffect(() => {
    function handleUnauthorized(): void {
      queryClient.setQueryData(queryKeys.session, null);
      router.replace("/signup?expired=1");
    }
    window.addEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
  }, [queryClient, router]);

  const {
    mutateAsync: authenticate,
    isPending: isSigningIn,
    error: signInFailure,
  } = signInMutation;

  const value = useMemo<SessionValue>(
    () => ({
      user: session.data ?? null,
      // A `null` still being re-checked is not yet a reason to send anyone to sign-up.
      isLoading: session.isPending || (session.data === null && session.isFetching),
      signUp: (input: SignUpInput) => authenticate({ mode: "signup", ...input }),
      signIn: (input: SignInInput) => authenticate({ mode: "signin", ...input }),
      isSigningIn,
      signInError: signInFailure instanceof Error ? signInFailure.message : null,
      signOut: async (redirectTo: string = "/") => {
        await fetch("/api/session", { method: "DELETE", credentials: "same-origin" }).catch(
          () => undefined,
        );
        queryClient.clear();
        queryClient.setQueryData(queryKeys.session, null);
        clearProfile();
        router.replace(redirectTo);
      },
    }),
    [
      session.data,
      session.isPending,
      session.isFetching,
      authenticate,
      isSigningIn,
      signInFailure,
      queryClient,
      router,
    ],
  );

  return <SessionContext value={value}>{children}</SessionContext>;
}

export function useSession(): SessionValue {
  const value = use(SessionContext);
  if (value === null) {
    throw new Error("useSession must be used inside <SessionProvider>");
  }
  return value;
}
