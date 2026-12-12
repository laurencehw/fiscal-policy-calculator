// The home page for one pair of proposals. "/" renders the default pair at build
// time; "/?vs=<id>" is rewritten (next.config.ts) to /home/<id>, so the swap
// still works as a plain GET form with JavaScript off and every pair is cached.
import Link from "next/link";
import { Compare } from "@/components/Compare";
import { HomeSwap } from "@/components/HomeSwap";
import { isIllustrative, presets } from "@/lib/data";
import { compareHref } from "@/lib/compare";
import { buildPackageHref, compareCards } from "@/lib/compareData";
import {
  AUDIENCE_DOORS,
  homeCandidates,
  homeKicker,
  homeRowLine,
  homeSectionParagraphs,
  homeTierNote,
  STARTING_POINTS,
  trustStrip,
  workedRows,
} from "@/lib/home";
import { HOME_HEADLINE } from "@/lib/site";
import { FIGURE_TIERS } from "@/lib/tiers";

export function HomeView({ pair }: { pair: [string, string] }) {
  const rows = workedRows();
  const proposalCount = presets().length;
  const candidates = homeCandidates();
  const swapOptions = candidates.map((c) => ({
    id: c.id,
    // Illustrative says how ready the model is; the group says where its benchmark comes from. Show both.
    label: isIllustrative(c.id) ? `${c.name} (Illustrative)` : c.name,
    group: FIGURE_TIERS[c.tier].name,
  }));
  const trust = trustStrip();
  return (
    <>
      <header className="homeheader">
        <span className="eyebrow">{homeKicker()}</span>
        <h1>{HOME_HEADLINE}</h1>
        <p className="lede">
          Pick one of {proposalCount} U.S. tax and spending proposals and see what it would add to or cut from the
          federal deficit over ten years. Each page shows the year-by-year working. Where a published score exists,
          it sits beside this calculator&apos;s figure so you can see how close they are.
        </p>
        <nav className="actions homehero" aria-label="Start here">
          <Link href="/explore" className="button primary">
            Explore {proposalCount} proposals
          </Link>
          <Link href="/build">Build a package</Link>
          <Link href="/tailor">Score your own rate change</Link>
        </nav>
      </header>

      <section className="homeexample" id="example" aria-label="Two proposals compared">
        <div className="homeexamplehead">
          <div className="note hometip">
            <span>Two proposals side by side.</span>
            <details className="whytip">
              <summary>Why these two?</summary>
              <p>{homeTierNote(pair)}</p>
            </details>
          </div>
          <HomeSwap first={pair[0]} second={pair[1]} options={swapOptions} />
        </div>
        <Compare cards={compareCards(pair)} buildHref={buildPackageHref(pair)} />
        <p className="trust">
          {trust.text} <Link href="/audit">See every check</Link> ·{" "}
          <Link href="/data">Frozen data and API</Link>
        </p>
        <nav className="actions homeactions" aria-label="Compare">
          <Link href={compareHref(pair)} className="primary">
            Compare these, or add a third
          </Link>
        </nav>
      </section>

      <section className="audienceband" aria-labelledby="audience-head">
        <h2 id="audience-head">Start with what you need</h2>
        <div className="audience">
          {AUDIENCE_DOORS.map((door) => (
            <div key={door.who} className="audiencecard">
              <b>{door.who}</b>
              <p>{door.body}</p>
              <div className="audiencelinks">
                {door.links.map((link) => (
                  <Link key={link.label} href={link.href}>
                    {link.label}
                  </Link>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="startsband" aria-labelledby="starts-head">
        <h2 id="starts-head">Or start from a question</h2>
        <div className="starts">
          {STARTING_POINTS.map((start) => (
            <Link key={start.href} href={start.href} className="door">
              <b>{start.question}</b>
              <span>{start.answer}</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="reading">
        <h2>How to read a figure</h2>
        {homeSectionParagraphs().map((text) => (
          <p key={text}>{text}</p>
        ))}
        <ul>
          {rows.map((row) => (
            <li key={row.id}>
              <Link href={row.href}>{row.name}</Link>
              {homeRowLine(row).slice(row.name.length)}
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
