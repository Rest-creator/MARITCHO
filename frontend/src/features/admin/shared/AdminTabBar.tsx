import { TabBar, type TabItem } from "@/components/ui/TabBar";

const ADMIN_TABS: readonly TabItem[] = [
  { href: "/admin", label: "Overview", icon: "bars" },
  { href: "/admin/queue", label: "To do", icon: "check" },
  { href: "/admin/users", label: "People", icon: "users", matches: ["/admin/users/"] },
  { href: "/admin/crews", label: "Crews", icon: "briefcase" },
  { href: "/admin/billing", label: "Money", icon: "fileText" },
];

export function AdminTabBar() {
  return <TabBar items={ADMIN_TABS} ariaLabel="Admin navigation" hasAppDownload={false} />;
}
