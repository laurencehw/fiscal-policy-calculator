import type { Metadata } from "next";
import { Suspense } from "react";
import { Generations } from "@/components/Generations";
import { HowToRead } from "@/components/HowToRead";
import { READING_AIDS } from "@/lib/readingAids";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Generations",
  description: "Change capital taxes or Social Security and see the long-run economy and who carries the burden, by age.",
  path: "/generations",
});

export default function GenerationsPage() {
  return (
    <>
      <header>
        <span className="eyebrow">Overlapping-generations model · long run</span>
        <h1>Who carries a reform across generations</h1>
        <p className="sentence">
          Change the tax on capital or the size of Social Security. A model of households who work, save and retire
          over a lifetime finds the new long-run economy and the burden on people of each age.
        </p>
        <p className="note warn">
          These are model estimates with a wide uncertainty band. The results rest on long-run parameters (patience,
          how much people work, population growth) that we know only roughly. Read them for direction and approximate
          size, not as point estimates. This model is separate from the ten-year scores on Explore and Tailor.
        </p>
      </header>
      <HowToRead bullets={READING_AIDS.generations} />
      <Suspense>
        <Generations />
      </Suspense>
      <p className="note">
        A 55-period Auerbach-Kotlikoff model (ages 21 to 75) with a Cobb-Douglas economy, solved for each steady state and for the
        75-year path between them. Capital income tax covers corporate and individual taxes together.
      </p>
    </>
  );
}
