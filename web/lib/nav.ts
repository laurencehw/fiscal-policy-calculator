// The site's sections in five groups: a direct link for Classroom, menus for
// Explore, Tools, Models, and Audit & Data. The header, the phone menu, the
// footer and the sitemap all read this file.

export type NavItem = { href: string; label: string; blurb: string };
export type NavGroup = { name: string; href?: string; items: NavItem[] };
export type FooterLink = { href: string; label: string };

export const NAV_GROUPS: NavGroup[] = [
  {
    name: "Explore",
    items: [
      { href: "/explore", label: "Explore", blurb: "Every proposal, with its ten-year score beside a published one where it exists." },
      { href: "/budget", label: "Budget anatomy", blurb: "One year of federal revenues, outlays and borrowing, and what drives the debt." },
    ],
  },
  {
    name: "Tools",
    items: [
      { href: "/build", label: "Build", blurb: "Put policies together, or start from your values, and see the package total." },
      { href: "/compare", label: "Compare", blurb: "Up to three proposals side by side, year by year on one axis, with their published scores." },
      { href: "/tailor", label: "Tailor", blurb: "Set your own income, capital gains or corporate tax rate change and score it." },
      { href: "/ask", label: "Ask", blurb: "Ask a budget question. The answer uses these scores and cites its sources." },
    ],
  },
  {
    name: "Models",
    items: [
      { href: "/social-security", label: "Social Security", blurb: "Pick reforms from SSA's actuaries and see how far they go toward 75-year solvency." },
      { href: "/states", label: "States", blurb: "Federal and state income tax together in the ten largest states." },
      { href: "/generations", label: "Generations", blurb: "What capital taxes and Social Security do to the economy in the long run, and to people born in different years." },
      { href: "/tracker", label: "Bill tracker", blurb: "What CBO says bills in Congress would do to the deficit, from its own documents." },
    ],
  },
  {
    name: "Classroom",
    href: "/classroom",
    items: [
      { href: "/classroom", label: "Classroom", blurb: "Public finance problem sets that check your answers against the model." },
    ],
  },
  {
    name: "Audit & Data",
    items: [
      { href: "/methods", label: "Methods", blurb: "How a policy is scored and the parameters behind it." },
      { href: "/parameters", label: "Parameters", blurb: "Every elasticity, multiplier and share the calculator runs on, with its source." },
      { href: "/glossary", label: "Glossary", blurb: "Plain definitions of the budget-scoring and public-finance terms used on this site." },
      { href: "/audit", label: "Audit", blurb: "How far the scores are from published ones, group by group, with every comparison listed." },
      { href: "/estimates", label: "Published estimates", blurb: "What agencies and research groups published for the same proposals, beside this calculator's own figure." },
      { href: "/data", label: "Data and API", blurb: "Frozen snapshots of every scored figure, a read-only JSON API, and how to cite the calculator." },
      { href: "/changes", label: "What changed", blurb: "Every correction to the site, and the scores, bills and baselines that changed in the last thirty days." },
      { href: "/about", label: "About", blurb: "Who made this and how to read its numbers." },
    ],
  },
];

export const NAV_ITEMS: NavItem[] = NAV_GROUPS.flatMap((group) => group.items);

export const FOOTER_LINKS: FooterLink[] = [
  { href: "/for/journalists", label: "For journalists" },
  { href: "/contact", label: "Contact" },
  { href: "/privacy", label: "Privacy" },
];

/** Return the nav group that owns pathname (exact match or parent route), or null. */
export function groupOf(pathname: string): NavGroup | null {
  return (
    NAV_GROUPS.find((group) =>
      group.items.some((item) => pathname === item.href || pathname.startsWith(`${item.href}/`)),
    ) ?? null
  );
}
