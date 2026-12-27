// Display helpers. Money is in billions of dollars, deficit convention.

/** "+$4,581.9B", "-$302.2B", or "$1.4T" style when asked. An amount that prints as zero has no sign. */
export function money(billions: number, opts: { trillions?: boolean } = {}): string {
  const sign = billions > 0 ? "+" : billions < 0 ? "-" : "";
  const abs = Math.abs(billions);
  if (opts.trillions && abs >= 1000) {
    return `${sign}$${(abs / 1000).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}T`;
  }
  const size = abs.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  return `${size === "0.0" ? "" : sign}$${size}B`;
}

/** A number with its sign, "+0.12" or "-3", and none when it prints as zero. */
export function signed(value: number, digits: number): string {
  const size = Math.abs(value).toFixed(digits);
  const sign = value > 0 ? "+" : value < 0 ? "-" : "";
  return `${Number(size) === 0 ? "" : sign}${size}`;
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

/** Names a sentence spells out, or that take "the". A name that is not here reads as written. */
const SPOKEN_NAMES: Record<string, string> = {
  CRFB: "the Committee for a Responsible Federal Budget",
  "Committee for a Responsible Federal Budget": "the Committee for a Responsible Federal Budget",
  "Congressional Research Service": "the Congressional Research Service",
  "Joint Committee on Taxation": "the Joint Committee on Taxation",
  "Penn Wharton Budget Model": "the Penn Wharton Budget Model",
  "Tax Policy Center": "the Tax Policy Center",
  "The Budget Lab at Yale": "the Budget Lab at Yale",
  "Yale Budget Lab": "the Yale Budget Lab",
};

/** Each organization behind a source, as a sentence names it: "CBO" and "JCT" for "CBO/JCT (pub. 60557), Option 63". */
export function spokenNames(source: string): string[] {
  return organization(source)
    .split("/")
    .map((name) => name.trim())
    .filter(Boolean)
    .map((name) => SPOKEN_NAMES[name] ?? name);
}

/**
 * Who published a figure, for use inside a sentence: "CBO and JCT", "the Tax Policy
 * Center". The document is left out; tags, table rows and links carry it.
 */
export function spokenSource(source: string): string {
  return listOf(spokenNames(source));
}

/** "CBO's", "the Tax Policy Center's". A word that ends in s takes the apostrophe alone; initials do not. */
export function possessive(name: string): string {
  return name.endsWith("s") ? `${name}'` : `${name}'s`;
}

/** The same words with a capital first letter, to start a sentence. */
export function capitalized(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** The same words with a small first letter, to continue a sentence. */
export function uncapitalized(text: string): string {
  return text.charAt(0).toLowerCase() + text.slice(1);
}

/** Where each sentence of a text ends. The stops in "sec.", "vs." and "U.S." are not ends. */
export function sentenceEnds(text: string): number[] {
  const ends: number[] = [];
  const re = /[.!?]\s+(?=[A-Z])/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(text))) {
    const end = m.index + 1;
    if (!/\b(sec|vs|no|U\.S|e\.g|i\.e)\.$/i.test(text.slice(0, end))) ends.push(end);
  }
  return [...ends, text.length];
}

/**
 * The whole sentences that fit in `max` characters. A first sentence that is too
 * long ends at a word, and not at a figure, whose unit may be the next word.
 */
export function wholeSentences(text: string, max: number): string {
  const fits = sentenceEnds(text).filter((end) => end <= max);
  if (fits.length) return text.slice(0, fits[fits.length - 1]);
  const words = text.slice(0, text.lastIndexOf(" ", max - 1)).split(" ");
  while (words.length > 1 && /\d/.test(words[words.length - 1])) words.pop();
  return `${words.join(" ").replace(/[,;:]$/, "")}\u2026`;
}

/** What a deficit-convention figure means, in words. */
export function direction(billions: number): string {
  if (billions > 0) return "adds to the deficit";
  if (billions < 0) return "reduces the deficit";
  return "leaves the deficit unchanged";
}

/** A percentage, with no minus sign on one that rounds to zero. */
export function pct(value: number, digits = 1): string {
  const text = value.toFixed(digits);
  return `${Number(text) === 0 ? text.replace("-", "") : text}%`;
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
