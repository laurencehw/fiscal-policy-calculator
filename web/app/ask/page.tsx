import type { Metadata } from "next";
import { Suspense } from "react";
import { Ask } from "@/components/Ask";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Ask",
  description: "Ask a question about the federal budget or a tax or spending policy. Answers use this calculator's scores and cite their sources.",
  path: "/ask",
});

export default function AskPage() {
  return (
    <>
      <header>
        <span className="eyebrow">Ask · answers by Claude, grounded in this calculator</span>
        <h1>Ask about the budget</h1>
        <p className="sentence">
          Ask about the deficit, a tax or spending proposal, or a score on this site. The assistant can run the
          calculator, read CBO&apos;s baseline and curated sources, and search a short list of official sites. It cites
          what it uses.
        </p>
        <p className="note">
          Answers come from an AI model and can be wrong. Follow the citations before relying on one. The
          assistant&apos;s scores are the calculator&apos;s own estimates, not CBO&apos;s or JCT&apos;s. There is a
          daily limit per visitor and a daily budget for the whole site. This site sends your questions to Anthropic to
          answer and does not store them.
        </p>
      </header>
      <Suspense>
        <Ask />
      </Suspense>
    </>
  );
}
