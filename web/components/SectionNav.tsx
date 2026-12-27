"use client";
// The links to a long page's sections. The row stays at the top of the screen once it is reached and marks
// the section being read. On a narrow screen it is one line that slides sideways, and it keeps the marked link in view.
import { useEffect, useRef, useState } from "react";
import { currentSection } from "@/lib/sectionNav";
import type { JumpLink } from "@/lib/scoreparts";

export function SectionNav({ links }: { links: readonly JumpLink[] }) {
  const nav = useRef<HTMLElement>(null);
  const [current, setCurrent] = useState<string | null>(null);

  useEffect(() => {
    let frame = 0;
    const read = () => {
      frame = 0;
      const under = (nav.current?.getBoundingClientRect().height ?? 0) + 80;
      const tops = links.map(({ href }) => document.getElementById(href.slice(1))?.getBoundingClientRect().top ?? null);
      const atEnd = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
      const at = currentSection(tops, under, atEnd);
      setCurrent(at === null ? null : links[at].href);
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(read);
    };
    read();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [links]);

  useEffect(() => {
    const row = nav.current;
    const link = row?.querySelector<HTMLElement>("[aria-current]");
    if (!row || !link || row.scrollWidth <= row.clientWidth) return;
    row.scrollTo({ left: link.offsetLeft - (row.clientWidth - link.offsetWidth) / 2 });
  }, [current]);

  return (
    <nav aria-label="On this page" className="jumpnav sectionnav" ref={nav}>
      {links.map((link) => (
        <a key={link.href} href={link.href} aria-current={link.href === current ? "location" : undefined}>
          {link.label}
        </a>
      ))}
    </nav>
  );
}
