import { Fragment } from "react";
import { glossary } from "@/lib/data";
import { isTermRef, resolveTermRef, type ReadingBullet } from "@/lib/readingAids";
import { TermDecoder } from "@/components/TermDecoder";

export function HowToRead({ bullets }: { bullets: readonly ReadingBullet[] }) {
  if (!bullets.length) return null;
  const file = glossary();
  return (
    <details className="howtoread">
      <summary>How to read this page</summary>
      <ul>
        {bullets.map((bullet, bulletIndex) => (
          <li key={bulletIndex}>
            {bullet.map((part, partIndex) => {
              if (!isTermRef(part)) {
                return <Fragment key={partIndex}>{part}</Fragment>;
              }
              const resolved = resolveTermRef(part, file);
              if (!resolved) {
                return <Fragment key={partIndex}>{part.text}</Fragment>;
              }
              return (
                <TermDecoder
                  key={partIndex}
                  text={resolved.text}
                  definition={resolved.definition}
                  href={resolved.href}
                />
              );
            })}
          </li>
        ))}
      </ul>
    </details>
  );
}
