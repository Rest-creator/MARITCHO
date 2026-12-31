import { TabBar, type TabItem } from "@/components/ui/TabBar";

const ADMIN_TABS: readonly TabItem[] = [
  { href: "/admin", label: "Overview", icon: "bars" },
  { href: "/admin/users", label: "People", icon: "users", matches: ["/admin/users/"] },
];

export function AdminTabBar() {
  return <TabBar items={ADMIN_TABS} ariaLabel="Admin navigation" hasAppDownload={false} />;
}
