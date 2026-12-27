import type { Metadata } from "next";
import Link from "next/link";
import { contactParagraphs } from "@/lib/legal";
import { AUTHOR_URL, CONTACT_EMAIL, REPO_URL } from "@/lib/site";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Contact",
  description: "How to write to the person who maintains the Fiscal Policy Calculator.",
  path: "/contact",
});

export default function Contact() {
  return (
    <>
      <header>
        <span className="eyebrow">Contact</span>
        <h1>Get in touch</h1>
        <p className="lede">
          Email <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>.
        </p>
      </header>
      <section className="reading">
        {contactParagraphs().map((text) => (
          <p key={text}>{text}</p>
        ))}
        <p>
          <Link href="/about">About</Link> describes the project, and <Link href="/privacy">Privacy</Link> covers
          questions sent through <Link href="/ask">Ask</Link>. The code and the record of checks are on{" "}
          <a href={REPO_URL}>GitHub</a>, and my other work is on <a href={AUTHOR_URL}>my own site</a>.
        </p>
      </section>
      <section className="reading" aria-labelledby="reporting-an-error">
        <h2 id="reporting-an-error">Reporting an error</h2>
        <p>
          To report a wrong figure, source, sign or caveat, email{" "}
          <a href={`mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent("[Error]")}`}>{CONTACT_EMAIL}</a> with
          the subject &ldquo;[Error]&rdquo;, or{" "}
          <a href={`${REPO_URL}/issues/new?template=error_report.md`}>
            open a GitHub issue with the error report template
          </a>
          . Please include the page&apos;s address, its snapshot id if it shows one, the figure, and the source you
          compared it with.
        </p>
        <p>
          I fix every error that I can verify, and I log it in the{" "}
          <Link href="/changes#corrections">list of corrections</Link>.
        </p>
      </section>
    </>
  );
}
