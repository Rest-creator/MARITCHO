import { Suspense } from "react";

import { AdminQueueScreen } from "@/features/admin/queue/AdminQueueScreen";

export default function AdminQueuePage() {
  return (
    <Suspense>
      <AdminQueueScreen />
    </Suspense>
  );
}
