import Link from "next/link";
import type { SyllabusLink, SyllabusRow } from "@/lib/syllabus";

function LinkCell({ links }: { links: SyllabusLink[] }) {
  if (links.length === 0) {
    return <span className="syllabusnone">None yet</span>;
  }
  return (
    <ul className="syllabuslinks">
      {links.map((link) => (
        <li key={link.href}>
          <Link href={link.href}>{link.label}</Link>
        </li>
      ))}
    </ul>
  );
}

export function SyllabusMap({ rows }: { rows: SyllabusRow[] }) {
  return (
    <details className="whytip syllabus">
      <summary>Map to your syllabus</summary>
      <p>
        Standard course topics, with the problem sets and pages of this site that fit each. A problem set can run on a
        simpler model than the page beside it, and then its text says so.
      </p>
      <div className="tablewrap">
        <table className="sheet words stack syllabustable">
          <caption className="sr-only">Map to your syllabus</caption>
          <thead>
            <tr>
              <th scope="col">Topic</th>
              <th scope="col">Problem sets</th>
              <th scope="col">Pages to use in class</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <td>{row.topic}</td>
                <td data-label="Problem sets">
                  <LinkCell links={row.sets} />
                </td>
                <td data-label="Pages">
                  <LinkCell links={row.tools} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
