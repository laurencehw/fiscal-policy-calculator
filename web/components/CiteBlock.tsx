"use client";
// A citation a reader can copy, built from the same identity as the figure's tag,
// plus the same reference as a BibTeX or RIS file for a reference manager.
import Link from "next/link";
import { useFlash } from "@/components/ChartActions";
import { copyText, saveBlob } from "@/lib/pngdraw";
import type { QuoteGuide } from "@/lib/quoting";
import type { Citation } from "@/lib/share";

export function CiteBlock({
  cite,
  label = "Cite as",
  id,
  guide,
}: {
  cite: Citation;
  label?: string;
  id?: string;
  guide?: QuoteGuide;
}) {
  const [note, flash] = useFlash();
  const [quoteNote, flashQuote] = useFlash();
  function download(body: string, extension: "bib" | "ris", type: string) {
    saveBlob(new Blob([body], { type: `${type};charset=utf-8` }), `${cite.fileStem}.${extension}`);
  }
  return (
    <div className="cite" id={id}>
      <span className="tag">{label}</span>
      <p className="citetext">{cite.text}</p>
      <p className="citeactions">
        <button type="button" onClick={() => void copyText(cite.text).then(() => flash("Copied"))}>
          {note || "Copy citation"}
        </button>
        <button type="button" onClick={() => download(cite.bibtex, "bib", "application/x-bibtex")}>
          BibTeX
        </button>
        <button type="button" onClick={() => download(cite.ris, "ris", "application/x-research-info-systems")}>
          RIS
        </button>
      </p>
      {guide ? (
        <>
          <span className="tag quotetag">To quote this figure</span>
          <p className="quotetext">{guide.sentence}</p>
          <p className="citeactions">
            <button type="button" onClick={() => void copyText(guide.sentence).then(() => flashQuote("Copied"))}>
              {quoteNote || "Copy sentence"}
            </button>
          </p>
          <span className="tag quotetag">What not to say</span>
          <ul className="quotedonts">
            {guide.donts.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
          <p className="quotemore">
            <Link href="/for/journalists">More on quoting figures</Link>
          </p>
        </>
      ) : null}
      <span className="sr-only" aria-live="polite">
        {note || quoteNote}
      </span>
    </div>
  );
}
