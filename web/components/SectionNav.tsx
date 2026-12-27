"use client";
// The links to a long page's sections, with the section being read marked. They are a row that stays at the top of
// the screen once it is reached. On a narrow screen the row is one line that slides sideways. With `side`, for a page
// that is read, they are a list beside the text wherever the screen has room for both.
import { useEffect, useRef, useState } from "react";
import { currentSection, parentSection, type JumpLink } from "@/lib/sectionNav";

/** Slide the row, or the list, until the link stands in the middle of it. */
function center(nav: HTMLElement, link: HTMLElement) {
  if (nav.scrollWidth > nav.clientWidth) nav.scrollTo({ left: link.offsetLeft - (nav.clientWidth - link.offsetWidth) / 2 });
  if (nav.scrollHeight > nav.clientHeight) nav.scrollTo({ top: link.offsetTop - (nav.clientHeight - link.offsetHeight) / 2 });
}

/** Whether the links are set as the list beside the text, which covers nothing, and not as the row. */
function isList(nav: HTMLElement): boolean {
  return getComputedStyle(nav).flexDirection === "column";
}

export function SectionNav({ links, side = false }: { links: readonly JumpLink[]; side?: boolean }) {
  const ref = useRef<HTMLElement>(null);
  const [current, setCurrent] = useState<number | null>(null);
  const parent = parentSection(links, current);

  useEffect(() => {
    let frame = 0;
    const read = () => {
      frame = 0;
      const nav = ref.current;
      const under = (nav && !isList(nav) ? nav.getBoundingClientRect().height : 0) + 80;
      const tops = links.map(({ href }) => document.getElementById(href.slice(1))?.getBoundingClientRect().top ?? null);
      const atEnd = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
      setCurrent(currentSection(tops, under, atEnd));
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(read);
    };
    read();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    // A part that opens or closes moves the ones after it, and the page does not scroll.
    document.addEventListener("toggle", onScroll, true);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      document.removeEventListener("toggle", onScroll, true);
    };
  }, [links]);

  // Keep the marked link in view, along the row or down the list. Above the first section, go back to the start.
  useEffect(() => {
    const nav = ref.current;
    const marks = nav?.querySelectorAll<HTMLElement>("[aria-current], .within");
    const link = [...(marks ?? [])].findLast((mark) => mark.offsetParent !== null);
    if (nav && link) center(nav, link);
    else nav?.scrollTo({ left: 0, top: 0 });
  }, [current]);

  const nav = (
    <nav aria-label="On this page" className="jumpnav sectionnav noprint" ref={ref}>
      {side ? (
        <span className="navtitle" aria-hidden="true">
          On this page
        </span>
      ) : null}
      {links.map((link, index) => (
        <a
          key={link.href}
          href={link.href}
          className={link.sub ? "sub" : index === parent ? "within" : undefined}
          aria-current={index === current ? "location" : undefined}
          onFocus={(event) => ref.current && center(ref.current, event.currentTarget)}
        >
          {link.label}
        </a>
      ))}
    </nav>
  );
  return side ? <div className="sectionside">{nav}</div> : nav;
}
