import { formatCount } from "@/features/admin/shared/admin-format";

export interface BarItem {
  key: string;
  label: string;
  value: number;
  note?: string;
}

type Props = { items: readonly BarItem[]; label: string };

/** Horizontal bars from one baseline, each with its number beside it. */
export function BarList({ items, label }: Props) {
  const top = Math.max(1, ...items.map((item) => item.value));
  return (
    <ul className="bar-list" aria-label={label}>
      {items.map((item) => (
        <li key={item.key}>
          <div className="row row--between row--baseline">
            <span className="bar-list__label">{item.label}</span>
            <span className="bar-list__value">{formatCount(item.value)}</span>
          </div>
          <div className="bar-list__track" aria-hidden="true">
            {item.value > 0 && (
              <div className="bar-list__bar" style={{ width: `${(item.value / top) * 100}%` }} />
            )}
          </div>
          {item.note !== undefined && <div className="meta">{item.note}</div>}
        </li>
      ))}
    </ul>
  );
}
