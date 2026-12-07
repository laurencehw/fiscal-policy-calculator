import { Fragment } from "react";
import Link from "next/link";
import { splitSitePaths } from "@/lib/classroom";

/** Render classroom prose with internal site paths linked and all other text unchanged. */
export function ClassroomText({ text }: { text: string }) {
  const parts = splitSitePaths(text);
  return (
    <>
      {parts.map((part, i) =>
        part.href ? (
          <Link key={i} href={part.href}>
            {part.text}
          </Link>
        ) : (
          <Fragment key={i}>{part.text}</Fragment>
        ),
      )}
    </>
  );
}
