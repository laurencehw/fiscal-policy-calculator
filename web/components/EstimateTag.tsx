import Link from "next/link";
import { KeepYears } from "@/components/KeepYears";
import { lineBesideBadge, shortProducer, tierBadge, type EstimateIdentity } from "@/lib/identity";

/** One line naming who produced a figure, with its tier badge. `short` is the table-cell form. */
export function EstimateTag({
  identity,
  short = false,
  link = true,
}: {
  identity: EstimateIdentity;
  short?: boolean;
  link?: boolean;
}) {
  const line = lineBesideBadge(identity);
  const badge = tierBadge(identity);
  if (!short) {
    return (
      <span className="tag estimatetag" data-kind={identity.kind} data-producer={identity.producer}>
        {badge ? (
          <>
            {link ? (
              <Link href={badge.href} className="tierbadge" data-tier={badge.key} title={badge.title}>
                {badge.label}
              </Link>
            ) : (
              <span className="tierbadge" data-tier={badge.key} title={badge.title}>
                {badge.label}
              </span>
            )}{" "}
          </>
        ) : null}
        <KeepYears text={line} />
      </span>
    );
  }
  const shortTitle = badge ? `${line}. ${badge.title}` : line;
  return (
    <span className="tag estimatetag short" title={shortTitle} data-kind={identity.kind} data-producer={identity.producer}>
      <span className="sr-only">
        {line}
        {badge ? `. ${badge.title}` : ""}
      </span>
      {shortProducer(identity)}
      {badge ? (
        <>
          {" "}
          <span className="tierbadge" data-tier={badge.key} title={badge.title}>
            {badge.label}
          </span>
        </>
      ) : null}
    </span>
  );
}
