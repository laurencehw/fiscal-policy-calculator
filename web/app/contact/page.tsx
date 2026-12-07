import type { Metadata } from "next";
import Link from "next/link";
import { contactParagraphs } from "@/lib/legal";
import { CONTACT_EMAIL, REPO_URL } from "@/lib/site";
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
          <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>
        </p>
      </header>
      <section className="reading">
        {contactParagraphs().map((text) => (
          <p key={text}>{text}</p>
        ))}
        <p>
          The project is described on <Link href="/about">About</Link>. Questions sent through{" "}
          <Link href="/ask">Ask</Link> are covered on <Link href="/privacy">Privacy</Link>.
        </p>
      </section>
      <section className="reading" aria-labelledby="reporting-an-error">
        <h2 id="reporting-an-error">Reporting an error</h2>
        <p>
          To report a wrong figure, source, sign or caveat, email{" "}
          <a href={`mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent("[Error]")}`}>{CONTACT_EMAIL}</a> with
          subject &ldquo;[Error]&rdquo;, or{" "}
          <a href={`${REPO_URL}/issues/new?template=error_report.md`}>
            open a GitHub issue using the error report template
          </a>
          . Please include the page URL, the snapshot id if the page shows one, the figure, and the source you are
          comparing it against.
        </p>
        <p>
          I maintain this site alone alongside teaching. A verified error is fixed in a new commit and logged in the{" "}
          <Link href="/changes#corrections">errata record</Link>.
        </p>
      </section>
    </>
  );
}
