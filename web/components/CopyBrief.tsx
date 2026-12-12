"use client";
// A button that copies a prepared paragraph (Build's brief) or a link.
import { useFlash } from "@/components/ChartActions";
import { copyText } from "@/lib/pngdraw";

export function CopyButton({ text, label }: { text: string; label: string }) {
  const [note, flash] = useFlash();
  return (
    <>
      <button type="button" onClick={() => void copyText(text).then(() => flash("Copied"))}>
        {note || label}
      </button>
      <span className="sr-only" aria-live="polite">
        {note}
      </span>
    </>
  );
}
