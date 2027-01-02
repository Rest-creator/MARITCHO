import type { Metadata } from "next";

import { DeleteAccountScreen } from "@/features/accounts/DeleteAccountScreen";

export const metadata: Metadata = {
  title: "Delete your Maritcho account",
  description: "How to delete your Maritcho account, and what is erased.",
};

export default function DeleteAccountPage() {
  return <DeleteAccountScreen />;
}
