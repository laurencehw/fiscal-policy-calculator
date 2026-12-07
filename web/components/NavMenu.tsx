"use client";

import { useEffect, useRef, type MouseEvent as ReactMouseEvent } from "react";
import { usePathname } from "next/navigation";
import { groupOf, type NavGroup } from "@/lib/nav";
import { NavLink } from "./NavLink";

const MENU_GROUP_NAME = "sitenav";

/** A desktop nav disclosure: opens on click/Enter/Space, closes on Escape, outside click/focus, or route change. */
export function NavMenu({ group, alignRight = false }: { group: NavGroup; alignRight?: boolean }) {
  const pathname = usePathname() ?? "";
  const detailsRef = useRef<HTMLDetailsElement>(null);
  const summaryRef = useRef<HTMLElement>(null);
  const isCurrentGroup = groupOf(pathname)?.name === group.name;

  useEffect(() => {
    if (detailsRef.current) detailsRef.current.open = false;
  }, [pathname]);

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      const el = detailsRef.current;
      if (!el || !el.open) return;
      event.preventDefault();
      el.open = false;
      summaryRef.current?.focus();
    }

    function onClick(event: MouseEvent) {
      const el = detailsRef.current;
      if (!el || !el.open) return;
      if (event.target instanceof Node && !el.contains(event.target)) {
        el.open = false;
      }
    }

    function onFocusIn(event: FocusEvent) {
      const el = detailsRef.current;
      if (!el || !el.open) return;
      if (event.target instanceof Node && !el.contains(event.target)) {
        el.open = false;
      }
    }

    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("click", onClick, true);
    document.addEventListener("focusin", onFocusIn);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("click", onClick, true);
      document.removeEventListener("focusin", onFocusIn);
    };
  }, []);

  function handleToggle() {
    const el = detailsRef.current;
    if (!el || !el.open) return;
    // Fallback for browsers that do not support the exclusive <details name="..."> attribute.
    for (const other of document.querySelectorAll<HTMLDetailsElement>(`details.navmenu[name="${MENU_GROUP_NAME}"]`)) {
      if (other !== el && other.open) other.open = false;
    }
  }

  function handlePanelClick(event: ReactMouseEvent<HTMLDivElement>) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
    if (event.target instanceof Element && event.target.closest("a")) {
      if (detailsRef.current) detailsRef.current.open = false;
    }
  }

  return (
    <details
      className={alignRight ? "navmenu navmenu-right" : "navmenu"}
      name={MENU_GROUP_NAME}
      ref={detailsRef}
      onToggle={handleToggle}
    >
      <summary className={isCurrentGroup ? "here" : undefined} ref={summaryRef}>
        <span className="navlabel">{group.name}</span>
        <span className="navcaret" aria-hidden="true" />
      </summary>
      <div className="navpanel" onClick={handlePanelClick}>
        <ul>
          {group.items.map((item) => (
            <li key={item.href}>
              <NavLink href={item.href}>
                <span className="navitem-label">{item.label}</span>
                <span className="navitem-blurb">{item.blurb}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </div>
    </details>
  );
}
