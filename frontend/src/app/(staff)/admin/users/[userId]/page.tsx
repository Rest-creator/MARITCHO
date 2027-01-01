import { AdminUserScreen } from "@/features/admin/users/AdminUserScreen";

type Props = { params: Promise<{ userId: string }> };

export default async function AdminUserPage({ params }: Props) {
  const { userId } = await params;
  return <AdminUserScreen userId={userId} />;
}
