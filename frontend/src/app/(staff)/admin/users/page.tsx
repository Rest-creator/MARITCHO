import { Suspense } from "react";

import { AdminUsersScreen } from "@/features/admin/users/AdminUsersScreen";

export default function AdminUsersPage() {
  return (
    <Suspense>
      <AdminUsersScreen />
    </Suspense>
  );
}
