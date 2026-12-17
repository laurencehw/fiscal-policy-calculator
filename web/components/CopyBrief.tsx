"use client";
// A button that copies a prepared paragraph (Build's brief) or a link.
import { useFlash } from "@/components/ChartActions";
import { copyText, saveBlob } from "@/lib/pngdraw";

export function CopyButton({ text, label, className }: { text: string; label: string; className?: string }) {
  const [note, flash] = useFlash();
  return (
    <>
      <button type="button" className={className} onClick={() => void copyText(text).then(() => flash("Copied"))}>
        {note || label}
      </button>
      <span className="sr-only" aria-live="polite">
        {note}
      </span>
    </>
  );
}

/** A button that saves prepared text as a file (the reporter export). */
export function DownloadText({ text, file, label }: { text: string; file: string; label: string }) {
  return (
    <button type="button" onClick={() => saveBlob(new Blob([text], { type: "text/plain;charset=utf-8" }), file)}>
      {label}
    </button>
  );
}
