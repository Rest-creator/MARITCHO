import Link from "next/link";

type Props = { id?: string; name: string | null; phone: string; role?: string };

/** Who to deal with: a link to their page and a number to tap and call. */
export function PersonLine({ id, name, phone, role }: Props) {
  const shownName = name ?? "No name yet";
  return (
    <div className="row row--between">
      <div className="grow">
        {role !== undefined && <div className="meta">{role}</div>}
        {id === undefined ? (
          <span className="strong">{shownName}</span>
        ) : (
          <Link href={`/admin/users/${id}`} className="strong admin-name">
            {shownName}
          </Link>
        )}
      </div>
      <a href={`tel:${phone}`} className="text-link">
        {phone}
      </a>
    </div>
  );
}
