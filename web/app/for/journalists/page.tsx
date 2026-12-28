import type { Metadata } from "next";
import Link from "next/link";
import { ABOUT_WHAT_IT_IS_NOT } from "../../../lib/about";
import { manifest } from "../../../lib/data";
import { baselinePhrase } from "../../../lib/identity";
import { journalistExamples, journalistTierRows, journalistWhereLinks } from "../../../lib/journalists";
import { ARCHIVED_NOTE, listChipText } from "../../../lib/lawStatus";
import { pageMeta } from "../../../lib/meta";
import { FIGURE_TIERS } from "../../../lib/tiers";

export const metadata: Metadata = pageMeta({
  title: "For journalists",
  description: "What a figure on the Fiscal Policy Calculator is, how to check it, and how to quote it.",
  path: "/for/journalists",
});

export default function ForJournalistsPage() {
  const m = manifest();
  const windowText = m.budget_windows.join(", ");
  const currentBaseline = baselinePhrase(m.baseline_vintages[0]);
  const tiers = journalistTierRows();
  const examples = journalistExamples();
  const whereLinks = journalistWhereLinks();

  return (
    <>
      <header>
        <span className="eyebrow">For journalists</span>
        <h1>Reading and quoting a figure</h1>
        <p className="sentence">
          Use this site to check the size and sign of a proposal&apos;s ten-year cost, see what agencies and research
          groups published for the same proposal, and see why the figures differ. {ABOUT_WHAT_IT_IS_NOT[0].body}
        </p>
      </header>

      <section className="reading" aria-labelledby="four-checks">
        <h2 id="four-checks">Four checks before you quote a figure</h2>

        <div className="checkstep">
          <h3>1. Law and baseline</h3>
          <p>
            Current proposals are scored over {windowText} on the {currentBaseline}. The rest are in an archived group.{" "}
            {ARCHIVED_NOTE}
          </p>
        </div>

        <div className="checkstep">
          <h3>2. The badge</h3>
          <p>
            Each scored figure carries a badge that says how I checked it. The{" "}
            <Link href="/audit">benchmark audit</Link> reports each group on its own and never averages them together.
          </p>
          <div className="tablewrap">
            <table className="sheet words">
              <thead>
                <tr>
                  <th scope="col">Badge</th>
                  <th scope="col">What it means</th>
                </tr>
              </thead>
              <tbody>
                {tiers.map((tier) => (
                  <tr key={tier.key}>
                    <td>
                      <Link href={tier.href} className="tierbadge" data-tier={tier.key}>
                        {tier.badge}
                      </Link>
                    </td>
                    <td>{tier.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="checkstep">
          <h3>3. Conventional versus dynamic</h3>
          <p>
            The headline figure is the conventional ten-year estimate, which counts how people respond to a change but
            leaves out effects on the size of the economy. The optional view with economic feedback adds what a changed
            economy brings in or costs, and interest on the debt. My comparisons leave that view out, and beside
            CBO&apos;s own estimates for three laws it is off by large amounts (see{" "}
            <Link href="/methods#economy-checks">Methods</Link>), so I would not quote it as a score.
          </p>
        </div>

        <div className="checkstep">
          <h3>4. Published estimates</h3>
          <p>
            A proposal page shows the published score I compare it with, the years it covers and a link to the
            document, or says that I found none. Where I have collected several published figures, a chart on the page
            shows each of them. Nothing is rescaled, averaged or ranked.{" "}
            <Link href="/estimates">Published estimates</Link> lists them all in one place.
          </p>
        </div>
      </section>

      {examples.length ? (
        <section className="reading" aria-labelledby="how-to-quote">
          <h2 id="how-to-quote">How to quote it</h2>
          <p>
            Each proposal page has a sentence to copy, a list of what not to say and a dated link. These are examples
            from today&apos;s figures.
          </p>
          <div className="quoteexamples">
            {examples.map((example) => (
              <article key={example.id} className="quoteexample cite">
                <h3>
                  <Link href={`/explore/${example.id}`}>{example.name}</Link>
                  <span
                    className="tierbadge"
                    data-tier={example.tierKey}
                    title={FIGURE_TIERS[example.tierKey].description}
                  >
                    {FIGURE_TIERS[example.tierKey].badge}
                  </span>
                  {example.pre2025Law && example.status ? (
                    <span className="lawchip" data-status={example.status.status}>
                      {listChipText(example.status)}
                    </span>
                  ) : null}
                </h3>
                <span className="tag">To quote this figure</span>
                <p className="quotetext">{example.guide.sentence}</p>
                <span className="tag quotetag">What not to say</span>
                <ul className="quotedonts">
                  {example.guide.donts.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>
        </section>
      ) : null}

      <section className="reading" aria-labelledby="where-to-look">
        <h2 id="where-to-look">Where to look</h2>
        <dl className="scorers">
          {whereLinks.map((item) => (
            <div key={item.href}>
              <dt>
                <Link href={item.href}>{item.label}</Link>
              </dt>
              <dd>
                <p>{item.blurb}</p>
              </dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="reading" aria-labelledby="contact">
        <h2 id="contact">Contact</h2>
        <p>
          If you have a question about a figure, please <Link href="/contact">write to me</Link>.
        </p>
      </section>
    </>
  );
}
