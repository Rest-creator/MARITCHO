import type { Metadata } from "next";

import { ClientCrewOrderScreen } from "@/features/crews/client/ClientCrewOrderScreen";

export const metadata: Metadata = { title: "Your crew" };

type Props = { params: Promise<{ orderId: string }> };

export default async function ClientCrewOrderPage({ params }: Props) {
  const { orderId } = await params;
  return <ClientCrewOrderScreen orderId={orderId} />;
}
