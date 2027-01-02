// The home page for one pair of proposals. "/" renders the default pair at build
// time; "/?vs=<id>" is rewritten (next.config.ts) to /home/<id>, so the swap
// still works as a plain GET form with JavaScript off and every pair is cached.
import Link from "next/link";
import { Compare } from "@/components/Compare";
import { HomeSwap } from "@/components/HomeSwap";
import { KeepYears } from "@/components/KeepYears";
import { isIllustrative, presets } from "@/lib/data";
import { compareHref } from "@/lib/compare";
import { buildPackageHref, compareCards } from "@/lib/compareData";
import {
  AUDIENCE_DOORS,
  homeByline,
  homeCandidates,
  homeChips,
  homeKicker,
  homeSectionParagraphs,
  homeTierNote,
  homeTools,
  trustStrip,
} from "@/lib/home";
import { HOME_HEADLINE } from "@/lib/site";
import { FIGURE_TIERS } from "@/lib/tiers";

export function HomeView({ pair }: { pair: [string, string] }) {
  const proposalCount = presets().length;
  const candidates = homeCandidates();
  const chips = homeChips();
  const swapOptions = candidates.map((c) => ({
    id: c.id,
    // Illustrative says how ready the model is; the group says where its benchmark comes from. Show both.
    label: isIllustrative(c.id) ? `${c.name} (Illustrative)` : c.name,
    group: FIGURE_TIERS[c.tier].name,
  }));
  const trust = trustStrip();
  const byline = homeByline();
  const tools = homeTools();
  return (
    <>
      <header className="wide homeheader">
        <span className="eyebrow">
          <KeepYears text={homeKicker()} />
        </span>
        <h1>{HOME_HEADLINE}</h1>
        <p className="lede">
          I score {proposalCount} federal proposals against CBO&apos;s baseline, show who pays and how the arithmetic
          works, and set each estimate beside the published score where one exists.
        </p>
        <nav className="actions homehero" aria-label="Start here">
          <Link href="/explore" className="button primary">
            Browse {proposalCount} proposals
          </Link>
          <Link href="/build" className="button quiet">
            Build a budget package
          </Link>
          <Link href="/budget">See where the money comes from and goes</Link>
        </nav>
        <form className="homesearch" method="get" action="/explore">
          <label htmlFor="home-search">Find a proposal</label>
          <input id="home-search" type="search" name="q" placeholder="tips, tariffs, SALT, Social Security" />
          <button type="submit">Search</button>
        </form>
        <nav className="homechips" aria-label="Popular proposals and topics">
          {chips.map((chip) => (
            <Link key={chip.href} href={chip.href} className="homechip">
              <span className="homechip-label">{chip.label}</span>
              {chip.kind === "preset" ? (
                <span className={`homechip-fig ${chip.tenYear > 0 ? "adds" : "reduces"}`}>{chip.figure}</span>
              ) : null}
            </Link>
          ))}
        </nav>
      </header>

      <section className="homeexample" id="example" aria-label="Compare two proposals">
        <Compare
          cards={compareCards(pair)}
          buildHref={buildPackageHref(pair)}
          removable={false}
          variant="home"
          head={
            <div className="note hometip">
              <span>Compare two proposals.</span>
              <details className="whytip">
                <summary>Why these two?</summary>
                <p>{homeTierNote(pair)}</p>
              </details>
            </div>
          }
          secondControl={<HomeSwap first={pair[0]} second={pair[1]} options={swapOptions} />}
        />
        <nav className="actions homeactions" aria-label="Compare">
          <Link href={compareHref(pair)} className="primary">
            Compare these, or add a third
          </Link>
        </nav>
        <div className="hometrust">
          <p className="trust">
            {trust.text} <Link href="/audit">See every check</Link> ·{" "}
            <Link href="/data">Frozen data and API</Link>
          </p>
          <p className="homebyline">
            Built by{" "}
            <a href={byline.authorUrl} rel="author">
              {byline.authorName}
            </a>
            , {byline.role}.
            {byline.lastRunDate ? (
              <>
                {" "}
                Last nightly run: <span className="yearspan">{byline.lastRunDate}</span>.
              </>
            ) : null}
          </p>
        </div>
      </section>

      <section className="toolsband" aria-labelledby="tools-head">
        <h2 id="tools-head">Three tools to explore the budget</h2>
        <div className="hometools">
          {tools.map((tool) => (
            <Link key={tool.id} href={tool.href} className="hometool">
              <b className="hometool-title">{tool.title}</b>
              {tool.figure ? (
                <span className="hometool-stat">
                  <span className="hometool-fig">{tool.figure}</span>
                  {tool.unit ? <span className="hometool-unit">{tool.unit}</span> : null}
                </span>
              ) : null}
              <span className="hometool-body">{tool.body}</span>
            </Link>
          ))}
        </div>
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

      <section className="reading">
        <h2>How to read a figure</h2>
        {homeSectionParagraphs().map((text) => (
          <p key={text}>{text}</p>
        ))}
        <p className="note">
          <Link href="/audit#read-a-figure">Three worked examples and how the gaps are read</Link>
        </p>
      </section>
    </>
  );
}
