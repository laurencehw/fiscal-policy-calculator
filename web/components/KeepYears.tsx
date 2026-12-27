// Text in which a range of years, such as FY2026-2035, stays on one line. A browser may break a line after any hyphen,
// and on a phone that leaves "2035" alone under half of the figures.
const YEARS = /((?:FY)?\d{4}-(?:FY)?\d{4})/;

export function KeepYears({ text }: { text: string }) {
  return text.split(YEARS).map((part, index) =>
    index % 2 ? (
      <span className="yearspan" key={index}>
        {part}
      </span>
    ) : (
      part
    ),
  );
}
