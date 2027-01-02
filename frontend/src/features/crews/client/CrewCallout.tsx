import Link from "next/link";

import { Icon } from "@/components/ui/Icon";

/** The way in to crew hire from the client's home and job list. */
export function CrewCallout() {
  return (
    <Link href="/employer/crews/new" className="card row" style={{ gap: 14 }}>
      <span className="text-emerald" style={{ display: "flex" }}>
        <Icon name="users" size={22} />
      </span>
      <div className="grow">
        <div style={{ fontSize: 15, fontWeight: 700 }}>Need more than one person?</div>
        <div className="meta meta--secondary" style={{ marginTop: 2 }}>
          Hire a whole crew for a building site, a farm or a big job.
        </div>
      </div>
      <Icon name="chevronRight" size={18} />
    </Link>
  );
}
