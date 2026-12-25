import Link from "next/link";
import { gapPct } from "@/lib/audit";
import { pluralClass } from "@/lib/takeaway";
import type { MethodModule } from "@/lib/types";

const REPO_BLOB_BASE = "https://github.com/laurencehw/fiscal-policy-calculator/blob";

/** What stands in for a source where a number is my own choice. The Parameters page, linked from its name, says more. */
const ASSUMED = "My assumption";

type Props = {
  modules: readonly MethodModule[];
  sourceCommit?: string | null;
};

export function ModuleReference({ modules, sourceCommit }: Props) {
  const ref = sourceCommit && sourceCommit.trim() ? sourceCommit.trim() : "main";

  return (
    <section id="module-reference">
      <h2>Module reference</h2>
      <p>
        Each module below lists what it computes, the parameters it reads, its option checks, its shortcuts, and where
        its code lives.
      </p>

      <nav aria-label="Engine modules" className="jumpnav">
        {modules.map((mod) => (
          <a key={mod.id} href={`#ref-${mod.id}`}>
            {mod.title}
          </a>
        ))}
      </nav>

      <div className="methodcards">
        {modules.map((mod) => (
          <article key={mod.id} id={`ref-${mod.id}`} className="methodcard">
            <h3>{mod.title}</h3>
            <p>{mod.summary}</p>

            {mod.equations.length > 0 ? (
              <div className="methodeqs">
                {mod.equations.map((eq) => (
                  <div key={`${mod.id}-${eq.source_symbol}-${eq.text}`} className="methodeqitem">
                    <pre className="methodeq">
                      <code>{eq.text}</code>
                    </pre>
                    <p className="note">{eq.where}</p>
                  </div>
                ))}
              </div>
            ) : null}

            {mod.parameters.length > 0 ? (
              <div className="tablescroll">
                <table className="sheet words">
                  <thead>
                    <tr>
                      <th scope="col">Parameter</th>
                      <th scope="col">Value</th>
                      <th scope="col">Source</th>
                    </tr>
                  </thead>
                  <tbody>
                    {mod.parameters.map((param) => (
                      <tr key={param.id}>
                        <td>
                          <Link href={`/parameters#${param.id}`}>{param.name}</Link>
                        </td>
                        <td>{param.display}</td>
                        <td>{param.source || ASSUMED}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}

            {mod.validation.length > 0 ? (
              <div className="methodval">
                {mod.validation.map((item) => (
                  <p key={item.key} className="note">
                    <b>Option checks:</b> {pluralClass(item.label)}, {item.n} {item.n === 1 ? "case" : "cases"},{" "}
                    {gapPct(item.mean_abs_error)} average gap.
                  </p>
                ))}
              </div>
            ) : (
              <p className="note">
                No <Link href="/audit">option-check group</Link> covers this module yet.
              </p>
            )}

            {mod.shortcuts.length > 0 ? (
              <ul className="methodshortcuts">
                {mod.shortcuts.map((shortcut) => (
                  <li key={shortcut}>{shortcut}</li>
                ))}
              </ul>
            ) : null}

            <div className="actions">
              <a href={`${REPO_BLOB_BASE}/${ref}/${mod.source_file}`}>Source code</a>
              <Link href={`/explore/${mod.worked_example}#working`}>See a worked example</Link>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
