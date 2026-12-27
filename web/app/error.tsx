"use client";

import { CONTACT_EMAIL } from "@/lib/site";

/** Takes the place of a page whose code failed in the browser. The menu and the footer stay. */
export default function PageError({ reset }: { reset: () => void }) {
  return (
    <header>
      <h1>This page stopped working</h1>
      <p className="lede">
        Something in it failed while your browser was showing it. If it happens again, please email me the page&apos;s
        address at <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>.
      </p>
      <div className="buttons">
        <button type="button" onClick={reset}>
          Try again
        </button>
      </div>
    </header>
  );
}
