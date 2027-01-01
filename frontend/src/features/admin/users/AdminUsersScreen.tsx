"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";

import { Avatar } from "@/components/ui/Avatar";
import { Icon } from "@/components/ui/Icon";
import { Screen } from "@/components/ui/Screen";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/States";
import { useDebouncedValue } from "@/core/hooks/useDebouncedValue";
import {
  formatCount,
  formatFullDate,
  plural,
  userTypeLabel,
} from "@/features/admin/shared/admin-format";
import { AdminTabBar } from "@/features/admin/shared/AdminTabBar";
import {
  useAdminUsers,
  USERS_PER_PAGE,
  type UserFilters,
  type UserStatusFilter,
  type UserTypeFilter,
} from "@/features/admin/api/users";

const TYPES: readonly { value: UserTypeFilter; label: string }[] = [
  { value: "", label: "Everyone" },
  { value: "HIRING", label: "Hiring" },
  { value: "WORKING", label: "Finding work" },
  { value: "STAFF", label: "Staff" },
];
const STATUSES: readonly { value: UserStatusFilter; label: string }[] = [
  { value: "", label: "Any status" },
  { value: "ACTIVE", label: "Active" },
  { value: "FROZEN", label: "Frozen" },
];

/** The filters in the address; anything unknown is ignored. */
export function filtersFrom(params: Pick<URLSearchParams, "get">): UserFilters {
  const offset = Number(params.get("offset"));
  return {
    q: (params.get("q") ?? "").slice(0, 100),
    type: TYPES.find((item) => item.value === params.get("type"))?.value ?? "",
    status: STATUSES.find((item) => item.value === params.get("status"))?.value ?? "",
    offset: Number.isInteger(offset) && offset > 0 ? offset : 0,
  };
}

/** Everyone with an account: find a person, then open them to see more or freeze them. */
export function AdminUsersScreen() {
  const searchParams = useSearchParams();
  const [filters, setFilters] = useState<UserFilters>(() => filtersFrom(searchParams));
  const q = useDebouncedValue(filters.q, 300);
  const applied: UserFilters = { ...filters, q };
  const users = useAdminUsers(applied);
  const { type, status, offset } = filters;

  // Kept in the address, so coming back from a person returns to the same list.
  useEffect(() => {
    const params = new URLSearchParams();
    if (q !== "") params.set("q", q);
    if (type !== "") params.set("type", type);
    if (status !== "") params.set("status", status);
    if (offset > 0) params.set("offset", String(offset));
    const search = params.toString();
    window.history.replaceState(null, "", `/admin/users${search === "" ? "" : `?${search}`}`);
  }, [q, type, status, offset]);

  function change(patch: Partial<UserFilters>): void {
    setFilters((current) => ({ ...current, offset: 0, ...patch }));
  }

  const total = users.data?.total ?? 0;
  const lastShown = Math.min(total, offset + USERS_PER_PAGE);

  return (
    <Screen hasTabBar glow="plain">
      <div>
        <div className="eyebrow">Admin</div>
        <h1 className="title title--page">People</h1>
      </div>

      <label className="search">
        <Icon name="search" />
        <input
          type="search"
          placeholder="Name or phone number"
          aria-label="Search people"
          value={filters.q}
          maxLength={100}
          onChange={(event) => change({ q: event.target.value })}
        />
      </label>
      <div className="chip-list" role="group" aria-label="Show">
        {TYPES.map((item) => (
          <button
            key={item.value}
            type="button"
            className="filter-chip"
            aria-pressed={type === item.value}
            onClick={() => change({ type: item.value })}
          >
            {item.label}
          </button>
        ))}
      </div>
      <div className="chip-list" role="group" aria-label="Status">
        {STATUSES.map((item) => (
          <button
            key={item.value}
            type="button"
            className="filter-chip"
            aria-pressed={status === item.value}
            onClick={() => change({ status: item.value })}
          >
            {item.label}
          </button>
        ))}
      </div>

      {users.isPending && <Skeleton height={72} count={5} />}
      {users.isError && (
        <ErrorState message={users.error.message} onRetry={() => void users.refetch()} />
      )}
      {users.data && (
        <>
          <p className="meta" aria-live="polite">
            {total > USERS_PER_PAGE && lastShown > offset
              ? `${formatCount(offset + 1)} to ${formatCount(lastShown)} of ${formatCount(total)} people`
              : plural(total, "person", "people")}
          </p>
          {users.data.users.length === 0 ? (
            <EmptyState title="Nobody matches" icon="users">
              Try another name or number, or clear the filters.
            </EmptyState>
          ) : (
            <ul
              className="stack admin-people"
              style={{ opacity: users.isPlaceholderData ? 0.6 : 1 }}
            >
              {users.data.users.map((user) => (
                <li key={user.id}>
                  <Link href={`/admin/users/${user.id}`} className="list-row">
                    <Avatar name={user.display_name ?? "?"} seed={user.id} />
                    <span className="grow">
                      <span className="truncate strong" style={{ display: "block" }}>
                        {user.display_name ?? "No name yet"}
                      </span>
                      <span className="meta" style={{ display: "block" }}>
                        {user.phone} · {userTypeLabel(user.roles)}
                        {user.home_suburb ? ` · ${user.home_suburb}` : ""}
                      </span>
                      <span className="meta" style={{ display: "block" }}>
                        {user.created_at ? `Joined ${formatFullDate(user.created_at)} · ` : ""}
                        {formatCount(user.jobs_posted)} posted, {formatCount(user.jobs_won)} won
                      </span>
                    </span>
                    {user.frozen_at !== null && <span className="badge badge--danger">Frozen</span>}
                    <Icon name="chevronRight" size={18} />
                  </Link>
                </li>
              ))}
            </ul>
          )}
          {total > USERS_PER_PAGE && (
            <div className="btn-grid">
              <button
                type="button"
                className="btn"
                disabled={offset === 0}
                onClick={() => change({ offset: Math.max(0, offset - USERS_PER_PAGE) })}
              >
                Newer
              </button>
              <button
                type="button"
                className="btn"
                disabled={lastShown >= total}
                onClick={() => change({ offset: offset + USERS_PER_PAGE })}
              >
                Older
              </button>
            </div>
          )}
        </>
      )}
      <AdminTabBar />
    </Screen>
  );
}
