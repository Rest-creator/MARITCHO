import type { Metadata } from "next";
import type { ReactNode } from "react";

import { AdminGate } from "@/features/admin/shared/AdminGate";

export const metadata: Metadata = { title: "Admin", robots: { index: false, follow: false } };

type Props = { children: ReactNode };

export default function AdminLayout({ children }: Props) {
  return <AdminGate>{children}</AdminGate>;
}
