/**
 * Cache keys for staff data. They all start with "admin": shouldPersistQuery
 * uses that to keep other people's details out of the device's storage.
 */
export const adminKeys = {
  all: ["admin"] as const,
  allAnalytics: ["admin", "analytics"] as const,
  analytics: (days: number) => ["admin", "analytics", days] as const,
  allUsers: ["admin", "users"] as const,
  users: (filters: Record<string, string | number>) => ["admin", "users", filters] as const,
  user: (userId: string) => ["admin", "user", userId] as const,
  queue: (name: "documents" | "reports" | "reviews" | "disputes") =>
    ["admin", "queue", name] as const,
  reportsAbout: (userId: string) => ["admin", "reports-about", userId] as const,
  billing: ["admin", "billing"] as const,
  personBilling: (userId: string) => ["admin", "billing", userId] as const,
  crewOrders: ["admin", "crew-orders"] as const,
};
