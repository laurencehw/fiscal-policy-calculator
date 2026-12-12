// Build's exports: the package as a CSV and as a picture. Both are drawn from
// the selected estimate (packageEstimate.ts), so the total a reader copies is
// the total the page leads with, under the same name, with the same caveats
// (outside review, 12 Dec 2026, task 02). A total copied into a memo travels
// without the page around it.
import { money, shortLabel } from "./format";
import { basisName, estimateNotes, type PackageEstimate } from "./packageEstimate";
import type { BuildRow } from "./types";

/** The sentence a list-price export opens with. */
export const PACKAGE_EXCLUSION =
  "Sum of standalone published scores, each on its source's own window. The sum does not adjust for interactions between the policies.";

function cell(value: string | number | null | undefined): string {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

const r1 = (x: number) => Math.round(x * 10) / 10;

const lowerFirst = (text: string) => text.charAt(0).toLowerCase() + text.slice(1);

/**
 * The package as CSV. Comment lines first: the selected total and its name, the
 * sentences that travel with it, units, and where the link lives. Then one row per
 * ticked policy (list price, its source and status, the calculator's score, and
 * whether the row is in the selected total), the selected total, and the other
 * basis's total labeled as such. Totals are summed unrounded and rounded once.
 */
export function packageCsv(
  rows: BuildRow[],
  estimate: PackageEstimate,
  calculator: Record<string, number>,
  opts: { link: string; dated: string; notes?: string[] },
): string {
  const e = estimate;
  const shown = new Set([...e.counted, ...e.selected]);
  const list = rows.filter((r) => shown.has(r.build_id));
  const inTotal = new Set(e.covered);
  const lines = [
    `# ${basisName(e)}: ${money(r1(e.value))}. Basis: ${e.basis}. Producer: ${e.producer}. Window: ${e.window}. Baseline: ${e.baseline}. Law: ${e.legalStatus}.`,
    ...estimateNotes(e).map((n) => `# ${n}`),
    ...(opts.notes ?? []).map((n) => `# ${n}`),
    "# Billions of dollars over ten years. Positive increases the deficit, negative reduces it.",
    `# ${opts.dated ? `Figures dated ${opts.dated}. ` : ""}${opts.link}`,
    "build_id,policy,list_price_ten_year,list_source,source_date,source_status,calculator_conventional_ten_year,in_selected_total",
  ];
  for (const r of list) {
    const calc = calculator[r.build_id];
    const status = r.cbo_published === false ? "unpublished" : "published";
    lines.push(
      [
        r.build_id,
        shortLabel(r.label),
        r.score,
        r.source,
        r.source_date,
        status,
        typeof calc === "number" ? r1(calc) : null,
        inTotal.has(r.build_id) ? "yes" : "no",
      ]
        .map(cell)
        .join(","),
    );
  }
  for (const o of e.interactions) {
    lines.push(["interaction", `Measured overlap: ${o.a} and ${o.b}`, "", "", "", "calculator", r1(o.billions), "yes"].map(cell).join(","));
  }
  lines.push(["selected_total", basisName(e), "", "", "", e.basis, r1(e.value), ""].map(cell).join(","));
  if (e.other) {
    lines.push(["other_total", `${basisName({ ...e, ...e.other, subtotal: false })} (not the selected total)`, "", "", "", e.other.basis, r1(e.other.value), ""].map(cell).join(","));
  }
  return lines.join("\n") + "\n";
}

export type PackageChartColors = { ink: string; muted: string; rule: string; adds: string; reduces: string; paper: string };

function esc(text: string): string {
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

/**
 * The package's contributions as a self-contained SVG: one row per component of
 * the selected total, a bar from a shared zero, the figure, then that total under
 * its own name. Colours come in as values, so the drawing does not depend on the
 * page's stylesheet.
 */
export function packageSvg(
  estimate: PackageEstimate,
  width: number,
  colors: PackageChartColors,
): { svg: string; width: number; height: number } {
  const items = [
    ...estimate.components.map((c) => ({ label: c.label, amount: c.amount })),
    ...estimate.interactions.map((o) => ({ label: "Measured overlap", amount: o.billions })),
  ];
  const sum = estimate.value;
  const scale = Math.max(1, ...items.map((r) => Math.abs(r.amount)));
  const rowH = 34;
  const pad = 8;
  const half = (width - 2 * pad) / 2;
  const mid = pad + half;
  const parts: string[] = [];
  items.forEach((r, i) => {
    const y = pad + i * rowH;
    const w = (Math.abs(r.amount) / scale) * half;
    const x = r.amount > 0 ? mid : mid - w;
    const color = r.amount > 0 ? colors.adds : colors.reduces;
    parts.push(
      `<text x="${pad}" y="${y + 12}" font-family="sans-serif" font-size="12" fill="${colors.ink}">${esc(r.label)}</text>`,
      `<text x="${width - pad}" y="${y + 12}" text-anchor="end" font-family="sans-serif" font-size="12" fill="${color}">${esc(money(r.amount))}</text>`,
      `<rect x="${x.toFixed(1)}" y="${y + 18}" width="${Math.max(1, w).toFixed(1)}" height="8" fill="${color}"/>`,
    );
  });
  const axisBottom = pad + items.length * rowH;
  parts.push(`<line x1="${mid}" y1="${pad}" x2="${mid}" y2="${axisBottom}" stroke="${colors.rule}" stroke-width="1"/>`);
  const totalY = axisBottom + 22;
  parts.push(
    `<line x1="${pad}" y1="${axisBottom + 4}" x2="${width - pad}" y2="${axisBottom + 4}" stroke="${colors.ink}" stroke-width="1"/>`,
    `<text x="${pad}" y="${totalY}" font-family="Georgia, serif" font-size="15" fill="${colors.ink}">${esc(basisName(estimate))}</text>`,
    `<text x="${width - pad}" y="${totalY}" text-anchor="end" font-family="Georgia, serif" font-size="15" fill="${sum > 0 ? colors.adds : sum < 0 ? colors.reduces : colors.ink}">${esc(money(sum))}</text>`,
  );
  let height = totalY + pad;
  if (estimate.other) {
    const y = totalY + 20;
    parts.push(
      `<text x="${pad}" y="${y}" font-family="sans-serif" font-size="12" fill="${colors.muted}">${esc(`Not the total above: ${lowerFirst(basisName({ ...estimate, ...estimate.other, subtotal: false }))} ${money(estimate.other.value)}`)}</text>`,
    );
    height = y + pad;
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"><rect width="${width}" height="${height}" fill="${colors.paper}"/>${parts.join("")}</svg>`;
  return { svg, width, height };
}
