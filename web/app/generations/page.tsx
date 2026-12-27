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

const METHODS_URL =
  "https://github.com/laurencehw/fiscal-policy-calculator/blob/main/docs/METHODOLOGY.md#overlapping-generations-model";

// tests/test_olg.py holds the figures typed below to the model's own.
export default function GenerationsPage() {
  return (
    <>
      <header className="wide">
        <span className="eyebrow">Overlapping-generations model · long run</span>
        <h1>Who carries a reform across generations</h1>
        <p className="sentence">
          Change the tax on capital or the size of Social Security. A model of households who work, save and retire
          over a lifetime finds the new long-run economy and the burden on people of each age.
        </p>
        <p className="note warn">
          These are model estimates with wide uncertainty. They rest on how patient people are, how readily they put off
          spending and how much capital the economy holds, all of which are known only roughly. Read them for direction
          and rough size. This model is separate from the ten-year scores on Explore and Tailor.
        </p>
      </header>
      <HowToRead bullets={READING_AIDS.generations} />
      <Suspense>
        <Generations />
      </Suspense>
      <section className="reading">
        <h2>Where the model starts</h2>
        <p>
          Before any change, capital is worth three times a year&apos;s GDP, the government owes 99% of GDP and buys 17.5%
          of it, and a retired person gets 40% of the average wage. Those are close to today&apos;s figures for the
          United States. The 30% tax on capital income, growth of 2% a year and how readily people put off spending are my
          assumptions.
        </p>
        <p>
          The last of these matters most for the size of the results. If people put off spending half as readily as I
          assume, the tax on capital hardly moves GDP. In every variation I tried, generations to come still lose from a
          lower tax on capital and gain from a higher one.
        </p>
      </section>
      <section className="reading">
        <h2>What the model leaves out</h2>
        <ul>
          <li>Hours of work are fixed, so a higher tax on wages does not change how much people work.</li>
          <li>
            No change is paid for by borrowing. The debt grows 2% a year whatever you choose, and the tax on wages is set
            each year to keep it on that path.
          </li>
          <li>
            Savings earn one return, in capital or in government debt. That makes the debt expensive. The model&apos;s
            government pays 6.6% of GDP in interest, where{" "}
            <a href="https://www.cbo.gov/publication/62105">CBO</a> projects 3.3% in 2026 and 4.6% in 2036.
          </li>
          <li>
            Everyone lives to 75 and leaves nothing behind. Each generation has one kind of household, so the results say
            nothing about rich and poor within a generation.
          </li>
          <li>All savings stay in the country, and none come from abroad.</li>
        </ul>
      </section>
      <p className="note">
        This is an Auerbach-Kotlikoff model of 55 generations (ages 21 to 75) with a Cobb-Douglas economy, solved for the
        long run and for the 75 years on the way there. The{" "}
        <a href={METHODS_URL}>methodology notes</a> list its inputs, their sources and how far the results move with each
        assumption.
      </p>
    </>
  );
}
