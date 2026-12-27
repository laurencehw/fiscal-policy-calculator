// One small multiple on the Compare page: the annual conventional deficit
// effect, drawn on the server so it shows with JavaScript off. The bars stretch
// with the card and the text keeps its size, because every position is a share
// of the plot. Every multiple on the page gets the same `lo`/`hi`, so equal
// heights are equal dollars.
import type { CompareYear } from "@/lib/compare";
import { money } from "@/lib/format";

function tickText(v: number): string {
  return `${v < 0 ? "-" : ""}$${Math.abs(v).toLocaleString("en-US")}B`;
}

const percent = (share: number) => `${(share * 100).toFixed(2)}%`;

export function CompareChart({
  years,
  lo,
  hi,
  ticks,
  label,
}: {
  years: CompareYear[];
  lo: number;
  hi: number;
  ticks: number[];
  label: string;
}) {
  const span = hi - lo || 1;
  /** How far down the plot a value sits, as a share of its height. */
  const down = (v: number) => (hi - v) / span;
  const slot = 1 / Math.max(1, years.length);
  const labels = ticks.map(tickText);
  const first = years[0]?.year;
  const last = years[years.length - 1]?.year;
  return (
    <div className="smallmultiple" role="img" aria-label={label}>
      <div className="axis" style={{ width: `${Math.max(...labels.map((text) => text.length))}ch` }}>
        {ticks.map((t, i) => (
          <span key={t} style={{ top: percent(down(t)) }}>
            {labels[i]}
          </span>
        ))}
      </div>
      <svg>
        {ticks.map((t) => (
          <line key={t} x1="0" x2="100%" y1={percent(down(t))} y2={percent(down(t))} stroke={t === 0 ? "var(--ink)" : "var(--grid)"} />
        ))}
        {years.map((row, i) => (
          <rect
            key={row.year}
            x={percent((i + 0.14) * slot)}
            y={percent(down(Math.max(row.value, 0)))}
            width={percent(0.72 * slot)}
            height={percent(Math.max(Math.abs(row.value) / span, 0.004))}
            fill={row.value > 0 ? "var(--adds)" : "var(--reduces)"}
          >
            <title>{`FY${row.year}: ${money(row.value)}`}</title>
          </rect>
        ))}
      </svg>
      {first !== undefined ? (
        <p className="years">
          <span>FY{first}</span>
          {last !== first ? <span>FY{last}</span> : null}
        </p>
      ) : null}
    </div>
  );
}
