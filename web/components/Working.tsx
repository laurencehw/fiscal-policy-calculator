// "Show the working" panel for preset pages: ten-year arithmetic from static revenue to the final score.
import Link from "next/link";
import { indexParameters, workingIntro, workingSteps } from "@/lib/working";
import type { Derivation, Parameter } from "@/lib/types";

export function Working({
  derivation,
  parameters,
}: {
  derivation?: Derivation | null;
  parameters: readonly Parameter[];
}) {
  if (!derivation) return null;
  const steps = workingSteps(derivation, indexParameters(parameters));
  if (!steps.length) return null;

  return (
    <section className="chart" id="working">
      <h2>Show the working</h2>
      <p className="note">{workingIntro(steps)}</p>
      <ol className="workinglist">
        {steps.map((step) => (
          <li key={step.id}>
            <div className="workingstep">
              <h3>{step.title}</h3>
              {step.formula ? <p className="readout workingeq">{step.formula}</p> : null}
              {step.equation ? (
                <p className="readout workingeq">
                  {step.equation}
                  {step.resultDirection ? (
                    <span className="workingdir"> ({step.resultDirection})</span>
                  ) : null}
                </p>
              ) : null}
              {step.note ? <p className="note">{step.note}</p> : null}
              {step.parameters.length ? (
                <ul className="workingparams">
                  {step.parameters.map((param) => (
                    <li key={param.id}>
                      <Link href={`/parameters#${param.id}`}>
                        {param.name}: {param.display}
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : null}
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
