import type { Metadata } from "next";
import Link from "next/link";
import { glossary, parameters } from "@/lib/data";
import {
  BENCHMARK_TIERS_GROUP,
  benchmarkTierEntries,
  groupAnchor,
  groupGlossaryEntries,
  indexGlossaryParameters,
  parameterSourceNote,
  relatedLabel,
  resolveGlossaryParameters,
} from "@/lib/glossary";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Glossary",
  description:
    "Plain definitions of the budget-scoring and public-finance terms this site uses, with the values the calculator runs on.",
  path: "/glossary",
});

export default function GlossaryPage() {
  const file = glossary();
  const sections = groupGlossaryEntries(file);
  const parametersById = indexGlossaryParameters(parameters());
  const tiers = benchmarkTierEntries();
  const tiersGroupId = groupAnchor(BENCHMARK_TIERS_GROUP);
  const jumpGroups = [
    ...sections.map((section) => ({ id: section.id, label: section.group })),
    { id: tiersGroupId, label: BENCHMARK_TIERS_GROUP },
  ];

  return (
    <>
      <header>
        <span className="eyebrow">Audit &amp; Data</span>
        <h1>Glossary</h1>
        <p className="sentence">
          Plain definitions of the budget-scoring and public-finance terms this site uses, with the values the
          calculator runs on.
        </p>
      </header>

      <nav aria-label="Glossary groups" className="jumpnav">
        {jumpGroups.map((group) => (
          <a key={group.id} href={`#${group.id}`}>
            {group.label}
          </a>
        ))}
      </nav>

      {sections.map((section) => (
        <section key={section.id} id={section.id} className="reading glossary-group">
          <h2>{section.group}</h2>
          <dl className="scorers glossary-list">
            {section.entries.map((entry) => {
              const resolvedParams = resolveGlossaryParameters(entry, parametersById);
              return (
                <div key={entry.id} id={entry.id}>
                  <dt>{entry.term}</dt>
                  <dd>
                    <p>{entry.short_def}</p>
                    {entry.plain_explanation ? <p className="note">{entry.plain_explanation}</p> : null}
                    {resolvedParams.length === 1 ? (
                      <p className="glossary-meta">
                        Value used:{" "}
                        <Link href={resolvedParams[0].href}>{resolvedParams[0].display}</Link>
                        {parameterSourceNote(resolvedParams[0])}
                      </p>
                    ) : resolvedParams.length > 1 ? (
                      <div className="glossary-meta">
                        <span>Values used:</span>
                        <ul className="glossary-params">
                          {resolvedParams.map((param) => (
                            <li key={param.id}>
                              <Link href={param.href}>
                                {param.name}: {param.display}
                              </Link>
                              {parameterSourceNote(param)}
                            </li>
                          ))}
                        </ul>
                      </div>
                    ) : null}
                    <p className="glossary-meta">
                      Used on:{" "}
                      {entry.related.map((href, index) => (
                        <span key={href}>
                          {index > 0 ? ", " : ""}
                          <Link href={href}>{relatedLabel(href)}</Link>
                        </span>
                      ))}
                    </p>
                  </dd>
                </div>
              );
            })}
          </dl>
        </section>
      ))}

      <section id={tiersGroupId} className="reading glossary-group">
        <h2>{BENCHMARK_TIERS_GROUP}</h2>
        <p className="note">
          How I check each scored figure. Each group stays separate and is never averaged with the others.
        </p>
        <dl className="scorers glossary-list">
          {tiers.map((tier) => (
            <div key={tier.anchor} id={tier.anchor}>
              <dt>
                {tier.name}
                {tier.technical ? <span className="glossary-tech"> ({tier.technical})</span> : null}
              </dt>
              <dd>
                <p>{tier.description}</p>
                <p className="glossary-meta">
                  Used on: <Link href={tier.href}>Audit</Link>
                </p>
              </dd>
            </div>
          ))}
        </dl>
      </section>
    </>
  );
}
