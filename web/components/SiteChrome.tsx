// Site nav and footer, in Balance of Power's layout.
import Link from "next/link";
import { AUTHOR_URL, REPO_URL } from "@/lib/site";
import { FOOTER_LINKS, NAV_GROUPS } from "@/lib/nav";
import { MobileMenu } from "./MobileMenu";
import { NavLink } from "./NavLink";
import { NavMenu } from "./NavMenu";
import { OpenTarget } from "./OpenTarget";
import { PolicyStrip } from "./PolicyStrip";
import { SlidingTables } from "./SlidingTables";
import { ThemeToggle } from "./ThemeToggle";

const [EXPLORE, TOOLS, MODELS, CLASSROOM, AUDIT_DATA] = NAV_GROUPS;
const FOOTER_COLUMNS = [
  { name: TOOLS.name, items: [...EXPLORE.items, ...TOOLS.items, ...CLASSROOM.items] },
  { name: MODELS.name, items: MODELS.items },
  { name: AUDIT_DATA.name, items: [...AUDIT_DATA.items, ...FOOTER_LINKS] },
];

export function SiteChrome({ children }: { children: React.ReactNode }) {
  return (
    <div className="wrap">
      <a className="skip" href="#main">
        Skip to content
      </a>
      <PolicyStrip />
      <nav className="site noprint" aria-label="Site">
        <div className="siterow">
          <Link href="/" className="wordmark">
            Fiscal Policy Calculator
          </Link>
          <div className="topmeta">
            <div className="navgroups">
              {NAV_GROUPS.map((group, index) =>
                group.href ? (
                  <NavLink key={group.name} href={group.href}>
                    {group.name}
                  </NavLink>
                ) : (
                  <NavMenu key={group.name} group={group} alignRight={index === NAV_GROUPS.length - 1} />
                ),
              )}
            </div>
            <ThemeToggle />
          </div>
        </div>
        <MobileMenu />
      </nav>
      <main id="main" className="main">
        {children}
      </main>
      <OpenTarget />
      <SlidingTables />
      <footer className="noprint">
        <p>
          Budget figures are ten-year estimates from the calculator&apos;s Python engine, computed nightly, unless a
          page says otherwise (Social Security and Generations look further ahead). Where an agency or research
          group has published a score for the same policy, the page shows it and how far apart the two are.
          Where I set a figure from a published score, a close match is not a test, and the page says so.
        </p>
        <p>
          A personal, non-commercial project by{" "}
          <a href={AUTHOR_URL} rel="author">
            Laurence Wilse-Samson
          </a>
          , not affiliated with any employer. Code and methods: <a href={REPO_URL}>GitHub</a>.
        </p>
        <nav aria-label="Footer" className="footnav">
          {FOOTER_COLUMNS.map((column) => (
            <div key={column.name} className="footcol">
              <span className="eyebrow">{column.name}</span>
              <ul>
                {column.items.map((item) => (
                  <li key={item.href}>
                    <Link href={item.href}>{item.label}</Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>
      </footer>
    </div>
  );
}
