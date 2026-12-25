// Display helpers. Money is in billions of dollars, deficit convention.

/** "+$4,581.9B", "-$302.2B", or "$1.4T" style when asked. Zero prints without a sign. */
export function money(billions: number, opts: { trillions?: boolean } = {}): string {
  const sign = billions > 0 ? "+" : billions < 0 ? "-" : "";
  const abs = Math.abs(billions);
  if (opts.trillions && abs >= 1000) {
    return `${sign}$${(abs / 1000).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}T`;
  }
  return `${sign}$${abs.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}B`;
}

/** "a $103.7B", "an $84.8B": the amount with the article it takes when read aloud. */
export function withArticle(amount: string): string {
  const first = amount.replace(/^[+-]?\$/, "").match(/^\d+/)?.[0] ?? "";
  return `${first.startsWith("8") || first === "11" || first === "18" ? "an" : "a"} ${amount}`;
}

/** "CBO" for "CBO, Options 2027-2036, Option 10" and "Tax Foundation" for "Tax Foundation (Options 3.0)". */
export function organization(source: string): string {
  return source.split(/[,(]/)[0].trim();
}

/** What a deficit-convention figure means, in words. */
export function direction(billions: number): string {
  if (billions > 0) return "adds to the deficit";
  if (billions < 0) return "reduces the deficit";
  return "leaves the deficit unchanged";
}

export function pct(value: number, digits = 1): string {
  return `${value.toFixed(digits)}%`;
}

/**
 * Preset labels come from the Streamlit app: a leading emoji, Markdown-escaped
 * dollar signs, and sometimes a quoted figure in brackets. Keep the words.
 */
export function cleanLabel(label: string): string {
  return label
    .replace(/\\\$/g, "$")
    .replace(/^[^\p{L}\p{N}$]+/u, "")
    .trim();
}

/**
 * A preset description as plain text. The Streamlit app renders Markdown, so the
 * shared descriptions may carry **bold**, *italics* or a status emoji; the site
 * prints them as plain sentences.
 */
export function plainDescription(text: string): string {
  return cleanLabel(text)
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/(^|[^*\w])\*([^*\s][^*]*?)\*(?=[^*\w]|$)/g, "$1$2")
    .replace(/\p{Extended_Pictographic}\uFE0F?\s?/gu, "")
    .replace(/\s{2,}/g, " ")
    .trim();
}

/** The same label without its bracketed figure, for headings. */
export function shortLabel(label: string): string {
  return cleanLabel(label).replace(/\s*\([^)]*\$[^)]*\)\s*$/, "").trim();
}

/** Clean preset name, preferring the exported display_name when present. */
export function presetDisplayName(preset: { name: string; display_name?: string | null }): string {
  const clean = preset.display_name?.trim();
  return clean ? clean : shortLabel(preset.name);
}

/** Whole dollars with a sign, for per-return amounts: "+$28,273", "-$1,274", "$0". */
export function dollars(value: number): string {
  const rounded = Math.round(value);
  const sign = rounded > 0 ? "+" : rounded < 0 ? "-" : "";
  return `${sign}$${Math.abs(rounded).toLocaleString("en-US")}`;
}

/** "A", "A and B", "A, B and C". */
export function listOf(items: readonly string[]): string {
  if (items.length <= 2) return items.join(" and ");
  return `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;
}
