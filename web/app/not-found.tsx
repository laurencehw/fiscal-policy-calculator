import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Not found" };

export default function NotFound() {
  return (
    <header>
      <h1>Not found</h1>
      <p className="lede">
        That page is not here. The proposals are listed on <Link href="/explore">Explore</Link>, and the menu at the top
        has the other pages.
      </p>
    </header>
  );
}
