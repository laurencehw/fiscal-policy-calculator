"use client";
// A table that is wider than its place slides sideways, and so does a block of code. The keyboard has to be able to
// reach it, or its last columns stay out of reach. Chrome and Firefox see to that themselves. Safari needs to be told,
// and a screen reader needs a name for what it has reached.
import { usePathname } from "next/navigation";
import { useEffect } from "react";

function nameOf(box: HTMLElement): string {
  const caption = box.querySelector("caption")?.textContent;
  const heading = box.closest("details, section")?.querySelector("summary, h2, h3")?.textContent;
  return `${(caption || heading || "Table").trim()}, slides sideways`;
}

function mark() {
  for (const box of document.querySelectorAll<HTMLElement>("main :is(.tablewrap, .tablescroll, pre.codeblock)")) {
    const slides = box.scrollWidth > box.clientWidth + 1 && getComputedStyle(box).overflowX !== "visible";
    if (slides === box.hasAttribute("tabindex")) continue;
    if (slides) {
      box.tabIndex = 0;
      box.setAttribute("role", "group");
      box.setAttribute("aria-label", nameOf(box));
    } else {
      for (const name of ["tabindex", "role", "aria-label"]) box.removeAttribute(name);
    }
  }
}

export function SlidingTables() {
  const path = usePathname();
  useEffect(() => {
    let frame = 0;
    const later = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(mark);
    };
    later();
    // A table comes into being, a fold opens, or the window changes.
    const watch = new MutationObserver(later);
    const main = document.getElementById("main");
    if (main) watch.observe(main, { childList: true, subtree: true });
    window.addEventListener("resize", later);
    document.addEventListener("toggle", later, true);
    return () => {
      cancelAnimationFrame(frame);
      watch.disconnect();
      window.removeEventListener("resize", later);
      document.removeEventListener("toggle", later, true);
    };
  }, [path]);
  return null;
}
