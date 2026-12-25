import { gapPct } from "@/lib/audit";
import { capitalized, money } from "@/lib/format";
import { pluralClass } from "@/lib/takeaway";
import type { Evidence } from "@/lib/types";
import { CLASS_STYLE, FRAME, bandPolygon, domain, points, scaler, ticks } from "@/lib/scatter";

const tickLabel = (v: number) => (v >= 1000 ? `$${v / 1000}T` : `$${v}B`);

/**
 * Each option check, the calculator's score beside the published one, on log scales. Server-rendered SVG.
 * `names` gives each row's name, which the report itself does not carry.
 */
export default function OutOfSampleScatter({ ev, names }: { ev: Evidence; names: Record<string, string> }) {
  const rows = ev.out_of_sample_rows;
  const dom = domain(rows);
  const s = scaler(dom);
  const pts = points(rows, dom);
  const [lo, hi] = dom;
  const bottom = FRAME.height - FRAME.bottom;
  const right = FRAME.width - FRAME.right;
  const label = (slug: string) => capitalized(pluralClass(ev.out_of_sample_classes[slug]?.label ?? slug));
  return (
    <figure className="oosscatter">
      <svg
        viewBox={`0 0 ${FRAME.width} ${FRAME.height}`}
        role="img"
        aria-labelledby="oos-scatter-title oos-scatter-desc"
        style={{ width: "100%", height: "auto", maxWidth: FRAME.width }}
      >
        <title id="oos-scatter-title">{`The calculator's score beside the published score for ${rows.length} option checks`}</title>
        <desc id="oos-scatter-desc">
          {`Both axes show the size of a ten-year score on a log scale. On the diagonal the two scores are equal. ${ev.out_of_sample.within_15pct} of ${rows.length} sit inside the inner band (within 15%) and ${ev.out_of_sample.within_25pct} inside the outer band (within 25%).`}
        </desc>
        <polygon points={bandPolygon(dom, 0.25)} fill="var(--grid)" opacity={0.6} />
        <polygon points={bandPolygon(dom, 0.15)} fill="var(--grid)" />
        {ticks(dom).map((t) => (
          <g key={t} fontSize={11} fill="var(--muted)" fontFamily="var(--label)">
            <line x1={s.x(t)} x2={s.x(t)} y1={FRAME.top} y2={bottom} stroke="var(--rule)" strokeWidth={0.5} />
            <line x1={FRAME.left} x2={right} y1={s.y(t)} y2={s.y(t)} stroke="var(--rule)" strokeWidth={0.5} />
            <text x={s.x(t)} y={bottom + 16} textAnchor="middle">
              {tickLabel(t)}
            </text>
            <text x={FRAME.left - 6} y={s.y(t) + 4} textAnchor="end">
              {tickLabel(t)}
            </text>
          </g>
        ))}
        <line x1={s.x(lo)} y1={s.y(lo)} x2={s.x(hi)} y2={s.y(hi)} stroke="var(--muted)" strokeDasharray="4 3" />
        <text
          x={(FRAME.left + right) / 2}
          y={FRAME.height - 6}
          textAnchor="middle"
          fontSize={12}
          fill="var(--muted)"
          fontFamily="var(--label)"
        >
          Size of the published score, ten years
        </text>
        <text
          transform={`translate(12 ${(FRAME.top + bottom) / 2}) rotate(-90)`}
          textAnchor="middle"
          fontSize={12}
          fill="var(--muted)"
          fontFamily="var(--label)"
        >
          Size of the calculator&apos;s score, ten years
        </text>
        {pts.map((p) => {
          const st = CLASS_STYLE[p.class] ?? { color: "var(--muted)", shape: "circle" as const };
          const tip = `${names[p.policy_id] ?? p.policy_id}: calculator ${money(p.model)}, published ${money(p.published)}, ${gapPct(p.error)} apart`;
          return st.shape === "square" ? (
            <rect
              key={p.policy_id}
              x={p.cx - 4}
              y={p.cy - 4}
              width={8}
              height={8}
              fill={st.hollow ? "var(--paper)" : st.color}
              stroke={st.color}
              strokeWidth={1.5}
            >
              <title>{tip}</title>
            </rect>
          ) : (
            <circle
              key={p.policy_id}
              cx={p.cx}
              cy={p.cy}
              r={4.5}
              fill={st.color}
              fillOpacity={0.85}
              stroke="var(--paper)"
              strokeWidth={0.75}
            >
              <title>{tip}</title>
            </circle>
          );
        })}
      </svg>
      <figcaption>
        <ul className="oosscatter-key">
          {Object.entries(CLASS_STYLE)
            .filter(([slug]) => ev.out_of_sample_classes[slug])
            .map(([slug, st]) => (
              <li key={slug}>
                <svg width={12} height={12} aria-hidden="true">
                  {st.shape === "square" ? (
                    <rect x={2} y={2} width={8} height={8} fill={st.hollow ? "none" : st.color} stroke={st.color} strokeWidth={1.5} />
                  ) : (
                    <circle cx={6} cy={6} r={4.5} fill={st.color} />
                  )}
                </svg>
                {label(slug)} ({ev.out_of_sample_classes[slug].n})
              </li>
            ))}
        </ul>
        <p className="source">
          On the dashed line the two scores are equal. The shaded bands show gaps within 15% (darker) and within 25%.
          I registered each option before I first scored it. Source: the calculator&apos;s validation report.
        </p>
      </figcaption>
    </figure>
  );
}
