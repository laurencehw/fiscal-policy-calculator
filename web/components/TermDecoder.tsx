"use client";

import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";

export function TermDecoder({
  text,
  definition,
  href,
}: {
  text: string;
  definition: string;
  href: string;
}) {
  const [open, setOpen] = useState(false);
  const defId = useId();
  const wrapperRef = useRef<HTMLSpanElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      setOpen(false);
      if (wrapperRef.current?.contains(document.activeElement)) {
        buttonRef.current?.focus();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open]);

  return (
    <span className="termdecoder" ref={wrapperRef}>
      <button
        ref={buttonRef}
        type="button"
        className="termbtn"
        aria-expanded={open}
        aria-controls={defId}
        onClick={() => setOpen((was) => !was)}
      >
        {text}
      </button>
      <span id={defId} className="termdef" hidden={!open}>
        {" "}
        ({definition} <Link href={href}>Glossary</Link>)
      </span>
    </span>
  );
}
