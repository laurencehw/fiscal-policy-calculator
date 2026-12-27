// Verified descriptions of peer scoring organizations and how this site relates to them.
// No React or Node imports, so node:test can import and check every string directly.

export type PeerScorer = {
  id: string;
  name: string;
  url: string;
  role: string;
  relation: string;
  goThere: string;
  source_urls: string[];
  verified_date: string;
};

export const SCORERS_INTRO =
  "I do not compete with CBO, JCT or the teams that build full policy models. I use their published scores as benchmarks and try to show why they differ. Where another organization's model is built for your question, go there directly.";

export const PEER_SCORERS: readonly PeerScorer[] = [
  {
    id: "cbo",
    name: "Congressional Budget Office",
    url: "https://www.cbo.gov/",
    role: "Congress's nonpartisan budget office, set up by the Congressional Budget Act of 1974. It publishes baseline budget and economic projections, cost estimates for legislation and budget options.",
    relation:
      "CBO's baseline is the one every figure here is measured against, and its scores are among the published ones I check against.",
    goThere: "For the official cost estimate of a bill, and for the baseline itself.",
    source_urls: ["https://www.cbo.gov/about/overview", "https://www.cbo.gov/about/products"],
    verified_date: "2026-12-07",
  },
  {
    id: "jct",
    name: "Joint Committee on Taxation",
    url: "https://www.jct.gov/",
    role: "A nonpartisan committee of Congress, established under the Revenue Act of 1926. Its staff prepare the official revenue estimates of all tax legislation that Congress considers.",
    relation: "JCT's estimates are among the published scores I check against, including many of the option checks.",
    goThere: "For the official revenue estimate of a tax bill.",
    source_urls: ["https://www.jct.gov/about-us/overview/"],
    verified_date: "2026-12-07",
  },
  {
    id: "treasury-ota",
    name: "U.S. Treasury, Office of Tax Analysis",
    url: "https://home.treasury.gov/policy-issues/tax-policy/office-of-tax-analysis",
    role: "The Office of Tax Analysis analyzes the effects of existing tax law and of alternative tax programs, and publishes Treasury's estimates of how the tax burden is distributed.",
    relation:
      "Several scores are checked against Treasury's published estimates of the administration's revenue proposals.",
    goThere: "For the administration's own revenue estimates and Treasury's distribution tables.",
    source_urls: ["https://home.treasury.gov/policy-issues/tax-policy/office-of-tax-analysis"],
    verified_date: "2026-12-07",
  },
  {
    id: "tpc",
    name: "Urban-Brookings Tax Policy Center",
    url: "https://taxpolicycenter.org/",
    role: "The Tax Policy Center says it is best known for its microsimulation model, which estimates how a proposal would affect people at different income levels and ages, and with or without children at home.",
    relation:
      "I do not run the Tax Policy Center's model. The static microsimulation pilot on some proposal pages is my own: it scores a single year with no behavioral response.",
    goThere: "For distributional analysis by income, age and family type.",
    source_urls: ["https://taxpolicycenter.org/about-tax-policy-center"],
    verified_date: "2026-12-07",
  },
  {
    id: "pwbm",
    name: "Penn Wharton Budget Model",
    url: "https://budgetmodel.wharton.upenn.edu/",
    role: "The Penn Wharton Budget Model describes its method as combining the real-world detail of reduced-form models with a structural model of how households and businesses change their decisions under a new policy.",
    relation: "Penn Wharton estimates are among the published scores I check against.",
    goThere: "For analysis in which household and business decisions respond to the policy.",
    source_urls: ["https://budgetmodel.wharton.upenn.edu/model/"],
    verified_date: "2026-12-07",
  },
  {
    id: "tax-foundation",
    name: "Tax Foundation",
    url: "https://taxfoundation.org/",
    role: "The Tax Foundation maintains a general equilibrium model, Taxes and Growth, which produces conventional and dynamic revenue estimates, estimates of effects on output, wages and the capital stock, and distributional estimates.",
    relation: "Tax Foundation estimates are among the published scores I check against, including for tariffs.",
    goThere: "For dynamic estimates with effects on output, wages and the capital stock.",
    source_urls: ["https://taxfoundation.org/research/all/federal/general-equilibrium-model/"],
    verified_date: "2026-12-07",
  },
  {
    id: "policyengine",
    name: "PolicyEngine",
    url: "https://www.policyengine.org/us",
    role: "PolicyEngine describes itself as free, open-source tax and benefit analysis, with policy reforms modeled across all 50 states.",
    relation: "I do not use PolicyEngine's model or its figures.",
    goThere: "For reforms to state taxes and to benefit programs.",
    source_urls: ["https://www.policyengine.org/us"],
    verified_date: "2026-12-07",
  },
  {
    id: "crfb",
    name: "Committee for a Responsible Federal Budget",
    url: "https://www.crfb.org/",
    role: "A nonpartisan, non-profit organization committed to educating the public on issues with significant fiscal policy impact.",
    relation: "Some published figures I check against are taken from its publications.",
    goThere: "For analysis of the whole budget and the national debt.",
    source_urls: ["https://www.crfb.org/about-us"],
    verified_date: "2026-12-07",
  },
  {
    id: "budget-lab",
    name: "The Budget Lab at Yale",
    url: "https://budgetlab.yale.edu/",
    role: "A non-partisan policy research center that analyzes federal policy proposals and makes the code behind its analysis public.",
    relation:
      "Its estimates are beside two of my pages, the one on the tariffs of April 2025 and the one on the Millionaires Surtax Act. The Audit page also sets the calculator beside its Tax-Simulator.",
    goThere: "For analysis of long-term effects on the economy, the income distribution and recipients.",
    source_urls: ["https://budgetlab.yale.edu/about"],
    verified_date: "2026-12-07",
  },
];

/** The latest verified_date among the peer scorer entries. */
export function scorersVerifiedOn(entries: readonly PeerScorer[] = PEER_SCORERS): string {
  let latest = "";
  for (const entry of entries) {
    if (entry.verified_date > latest) latest = entry.verified_date;
  }
  return latest;
}
