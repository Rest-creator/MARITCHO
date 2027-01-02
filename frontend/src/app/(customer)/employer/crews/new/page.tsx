import type { Metadata } from "next";

import { RequestCrewScreen } from "@/features/crews/client/RequestCrewScreen";

export const metadata: Metadata = { title: "Hire a crew" };

export default function RequestCrewPage() {
  return <RequestCrewScreen />;
}
