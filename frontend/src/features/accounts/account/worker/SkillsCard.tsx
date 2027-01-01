"use client";

import Link from "next/link";

import { Icon } from "@/components/ui/Icon";
import { tradeIcon, tradeLabel } from "@/core/format/trades";
import { useSkills } from "@/features/workers/hooks";

/** The trades clients can hire this worker for. */
export function SkillsCard() {
  const skills = useSkills();
  return (
    <section className="card stack" style={{ gap: 10 }}>
      <div className="row row--between">
        <div style={{ fontSize: 15, fontWeight: 700 }}>Registered skills &amp; areas</div>
        <span className="meta">{(skills.data ?? []).length} trades</span>
      </div>
      {(skills.data ?? []).length > 0 ? (
        <div className="chip-list" style={{ gap: 6 }}>
          {(skills.data ?? []).map((skill) => (
            <span key={skill.id} className="tag">
              <Icon name={tradeIcon(skill.trade)} size={13} />
              {tradeLabel(skill.trade)}
            </span>
          ))}
        </div>
      ) : (
        <p className="meta meta--secondary">
          No trades added yet. Add your skills so clients nearby can hire you.
        </p>
      )}

      <Link href="/worker/skills" className="list-row" style={{ marginTop: 4 }}>
        <div className="icon-tile icon-tile--emerald">
          <Icon name="briefcase" />
        </div>
        <div className="grow">
          <div style={{ fontWeight: 700 }}>Skills &amp; travel distance</div>
          <div className="meta">Change what work you’re shown</div>
        </div>
        <Icon name="chevronRight" strokeWidth={2} />
      </Link>
    </section>
  );
}
