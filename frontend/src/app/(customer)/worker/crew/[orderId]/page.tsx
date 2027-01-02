import type { Metadata } from "next";

import { LeadCrewOrderScreen } from "@/features/crews/worker/LeadCrewOrderScreen";

export const metadata: Metadata = { title: "Crew job" };

type Props = { params: Promise<{ orderId: string }> };

export default async function LeadCrewOrderPage({ params }: Props) {
  const { orderId } = await params;
  return <LeadCrewOrderScreen orderId={orderId} />;
}
