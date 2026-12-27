import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

function channel(hex: string, shift: number): number {
  const raw = parseInt(hex.slice(1 + shift, 3 + shift), 16) / 255;
  return raw <= 0.04045 ? raw / 12.92 : ((raw + 0.055) / 1.055) ** 2.4;
}

function luminance(hex: string): number {
  return 0.2126 * channel(hex, 0) + 0.7152 * channel(hex, 2) + 0.0722 * channel(hex, 4);
}

export function contrast(a: string, b: string): number {
  const hi = Math.max(luminance(a), luminance(b));
  const lo = Math.min(luminance(a), luminance(b));
  return (hi + 0.05) / (lo + 0.05);
}

const CSS = fs.readFileSync(new URL("../app/globals.css", import.meta.url), "utf8");

/** The colors a block of the stylesheet sets, by token name. */
function tokens(opens: string): Record<string, string> {
  const start = CSS.indexOf(opens);
  assert.ok(start >= 0, `the stylesheet has a block that opens with ${opens}`);
  const block = CSS.slice(start, CSS.indexOf("}", start));
  return Object.fromEntries([...block.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})/g)].map(([, name, hex]) => [name, hex.toLowerCase()]));
}

const THEMES = {
  light: tokens(":root {"),
  "dark, by the device": tokens(':root:not([data-theme="light"]) {'),
  "dark, by the switch": tokens(':root[data-theme="dark"] {'),
};

test("the light-mode rust clears 4.5:1 on the paper at figure size", () => {
  const { paper, s2 } = THEMES.light;
  const ratio = contrast(s2, paper);
  assert.ok(ratio >= 4.5, `${s2} on ${paper} is ${ratio.toFixed(2)}:1`);
  assert.equal(paper, "#fbfaf6");
  // The previous token was 4.36:1. Dark mode keeps its own rust.
  assert.equal(THEMES["dark, by the device"].s2, "#ef8a62");
});

test("every color that sets text clears 4.5:1 in both themes, and the edge of a field 3:1", () => {
  for (const [theme, colors] of Object.entries(THEMES)) {
    for (const ground of ["paper", "surface"]) {
      for (const [name, least] of [["ink", 4.5], ["muted", 4.5], ["accent", 4.5], ["good", 4.5], ["warn", 4.5], ["s1", 4.5], ["s2", 4.5], ["field", 3]] as const) {
        const ratio = contrast(colors[name], colors[ground]);
        assert.ok(ratio >= least, `${theme}: --${name} ${colors[name]} on --${ground} ${colors[ground]} is ${ratio.toFixed(2)}:1, under ${least}:1`);
      }
    }
  }
});

test("dark mode is the same whether the device or the switch asks for it", () => {
  assert.deepEqual(THEMES["dark, by the switch"], THEMES["dark, by the device"]);
});
