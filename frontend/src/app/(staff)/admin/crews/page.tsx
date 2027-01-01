import type { Metadata } from "next";

import { AdminCrewsScreen } from "@/features/admin/crews/AdminCrewsScreen";

export const metadata: Metadata = { title: "Crews" };

export default function AdminCrewsPage() {
  return <AdminCrewsScreen />;
}
