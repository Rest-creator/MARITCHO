import type { Metadata } from "next";

import { AdminBillingScreen } from "@/features/admin/billing/AdminBillingScreen";

export const metadata: Metadata = { title: "Money" };

export default function AdminBillingPage() {
  return <AdminBillingScreen />;
}
