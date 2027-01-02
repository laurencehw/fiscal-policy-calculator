import type { Metadata } from "next";
import { StateExplorer } from "@/components/StateExplorer";
import { HowToRead } from "@/components/HowToRead";
import { statesData } from "@/lib/data";
import { READING_AIDS } from "@/lib/readingAids";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "States",
  description: "Federal and state income tax together for the ten largest states, and what lifting the SALT cap would mean in each.",
  path: "/states",
});

export default function StatesPage() {
  const data = statesData();
  return (
    <>
      <header className="wide">
        <span className="eyebrow">Ten largest states · {data.year} law</span>
        <h1>Federal and state taxes together</h1>
        <p className="sentence">
          See how much income tax a household pays to Washington and to its state at each level of income, and what
          lifting the cap on the state and local tax (SALT) deduction would do in each state.
        </p>
      </header>
      <HowToRead bullets={READING_AIDS.states({ stateCount: data.states.length })} />
      <StateExplorer data={data} />
      <p className="note">
        These figures are approximations. The states&apos; tax rates, brackets and deductions are those of tax year{" "}
        {data.year}, from Tax Foundation&apos;s tables, the Ohio Revised Code and California&apos;s Franchise Tax Board.
        Median household incomes are the Census Bureau&apos;s. The income-tax curves leave out local income, property and
        sales taxes. The SALT figures use the state and local tax deductions that each state&apos;s filers claimed, by
        income class (IRS Statistics of Income, tax year 2022), at tax-year-2022 amounts.
      </p>
    </>
  );
}
