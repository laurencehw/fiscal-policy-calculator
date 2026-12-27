"use client";

import Link from "next/link";
import type { ReactNode } from "react";

// Set by a press of "Add" or "Remove", and read by the Compare page that it opens.
let changed = false;

/** Whether the reader came here by adding or removing a proposal. Asking once clears it. */
export function takeChange(): boolean {
  const was = changed;
  changed = false;
  return was;
}

/** A link that opens the comparison with one proposal more or less. */
export function ChangeLink({ href, onPress, children }: { href: string; onPress?: () => void; children: ReactNode }) {
  return (
    <Link
      href={href}
      onClick={() => {
        changed = true;
        onPress?.();
      }}
    >
      {children}
    </Link>
  );
}
