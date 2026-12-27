"use client";
// A link can lead to something inside a part of a page that is folded away, such as a proposal's row on Audit. This
// opens that part and goes to the row. A browser does so by itself only for an address that it loads, and an older
// one not at all.
import { usePathname } from "next/navigation";
import { useEffect } from "react";

function showTarget() {
  const id = window.location.hash.slice(1);
  const target = id ? document.getElementById(id) : null;
  let opened = false;
  for (let fold = target?.closest("details"); fold; fold = fold.parentElement?.closest("details")) {
    if (!fold.open) {
      fold.open = true;
      opened = true;
    }
  }
  if (opened) target?.scrollIntoView();
}

export function OpenTarget() {
  const path = usePathname();
  useEffect(() => {
    showTarget();
    window.addEventListener("hashchange", showTarget);
    return () => window.removeEventListener("hashchange", showTarget);
  }, [path]);
  return null;
}
