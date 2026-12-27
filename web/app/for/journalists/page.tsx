import type { Metadata } from "next";
import Link from "next/link";
import { ABOUT_WHAT_IT_IS_NOT } from "../../../lib/about";
import { manifest } from "../../../lib/data";
import { baselinePhrase, SUPPLY_SIDE_FOR } from "../../../lib/identity";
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
            Current proposals score over {windowText} on the {currentBaseline}. Some proposals sit in an archived group. {ARCHIVED_NOTE}
          </p>
        </div>

        <div className="checkstep">
          <h3>2. The badge</h3>
          <p>
            Each scored figure carries a badge showing how I checked it. I never average the groups together; see the{" "}
            <Link href="/audit">benchmark audit</Link>.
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
            The headline figure is the conventional ten-year estimate: static revenue plus behavior, leaving out
            effects on the size of the economy. The optional view with economic feedback adds short-run demand effects,
            interest costs, and a capital-stock channel for {SUPPLY_SIDE_FOR}; it is not checked against published
            dynamic scores (see <Link href="/methods">Methods</Link>).
          </p>
        </div>

        <div className="checkstep">
          <h3>4. Published estimates</h3>
          <p>
            A proposal page shows the published score I compare it with, the years it covers and a link to the
            document, or says that I found none. Where I have collected several published figures, a strip on the page
            shows each of them. Nothing is rescaled, averaged or ranked.{" "}
            <Link href="/estimates">Published estimates</Link> puts the strips in one list.
          </p>
        </div>
      </section>

      {examples.length ? (
        <section className="reading" aria-labelledby="how-to-quote">
          <h2 id="how-to-quote">How to quote it</h2>
          <p>
            Each proposal page ends with a copyable sentence, a list of what not to say, and a dated link. Examples
            from today&apos;s figures:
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
          Questions about a figure: use the <Link href="/contact">contact page</Link>.
        </p>
      </section>
    </>
  );
}
