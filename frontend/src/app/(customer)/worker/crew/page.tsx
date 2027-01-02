import type { Metadata } from "next";

import { MyCrewScreen } from "@/features/crews/worker/MyCrewScreen";

export const metadata: Metadata = { title: "My crew" };

export default function MyCrewPage() {
  return <MyCrewScreen />;
}
