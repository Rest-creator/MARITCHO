import { Suspense } from "react";

import { AdminQueueScreen } from "@/features/admin/AdminQueueScreen";

export default function AdminQueuePage() {
  return (
    <Suspense>
      <AdminQueueScreen />
    </Suspense>
  );
}
