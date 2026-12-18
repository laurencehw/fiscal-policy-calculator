import { test } from "node:test";
import assert from "node:assert/strict";
import {
  FOOT_LINE,
  PNG_PAD,
  SLIDE_FOOT_LINE,
  SLIDE_HEIGHT,
  SLIDE_PAD,
  SLIDE_TITLE_LINE,
  SLIDE_WIDTH,
  TITLE_LINE,
  pngFileName,
  pngLayout,
  pngText,
  slideLayout,
  wrapText,
} from "./chartpng";
import { estimateIdentity, identityLine } from "./identity";

const credibility = {
  own_row_tier: "out_of_sample",
  own_row_tier_label: "Out-of-sample prediction",
  n_tier1_rows: 11,
  limitations: [],
} as never;

test("a downloaded chart's footer is the long tag: producer, window and baseline", () => {
  const identity = estimateIdentity(
    { budget_window: "FY2026-2035", baseline_vintage: "February 2026", credibility },
    "model",
  );
  const text = pngText("Top rate 39.6%", identityLine(identity), "Fiscal Policy Calculator, fiscal.lwilsesamson.com/explore/top-rate-39-6");
  assert.equal(text.title, "Top rate 39.6%");
  const footer = text.footer.join(" ");
  assert.match(footer, /This calculator/);
  assert.match(footer, /FY2026-2035/);
  assert.match(footer, /CBO Feb 2026 baseline/);
  // The fixture keeps the label older exports carry; the tag reads the tier key, not that label.
  assert.match(footer, /Option check/);
  assert.doesNotMatch(footer, /Out-of-sample/);
  assert.match(footer, /fiscal\.lwilsesamson\.com/);
});

test("the caption wraps instead of running off a phone", () => {
  const lines = wrapText("one two three four", 8, (sample) => sample.length);
  assert.deepEqual(lines, ["one two", "three", "four"]);
});

test("the header and footer are sized from the wrapped lines, not a fixed count", () => {
  const measure = (sample: string) => sample.length * 10;
  const short = pngLayout(pngText("Short", "One line", ""), 600, 200, measure, measure);
  assert.equal(short.titleLines.length, 1);
  assert.equal(short.header, 2 * PNG_PAD + TITLE_LINE);
  assert.equal(short.footer, 2 * PNG_PAD + FOOT_LINE);
  assert.equal(short.height, short.header + 200 + short.footer);
  // At phone width the same words wrap, and the canvas grows with them.
  const long = "A long proposal title that will not fit on one line of a phone-width chart";
  const narrow = pngLayout(pngText(long, "This calculator · conventional · FY2026-2035 · CBO Feb 2026 baseline", "site"), 200, 200, measure, measure);
  assert.ok(narrow.titleLines.length > 2);
  assert.equal(narrow.header, 2 * PNG_PAD + narrow.titleLines.length * TITLE_LINE);
  assert.equal(narrow.footer, 2 * PNG_PAD + narrow.footLines.length * FOOT_LINE);
  for (const line of [...narrow.titleLines, ...narrow.footLines]) {
    assert.ok(measure(line) <= 200 - 2 * PNG_PAD || !line.includes(" "), line);
  }
});

test("a file name never comes out empty", () => {
  assert.equal(pngFileName("Top rate: 39.6%"), "top-rate-39-6.png");
  assert.equal(pngFileName("!!!"), "chart.png");
});

test("slideLayout uses a 1920x1080 canvas with larger fonts and keeps chart and footer inside", () => {
  const measureTitle = (sample: string) => sample.length * 24;
  const measureFoot = (sample: string) => sample.length * 13;
  const text = pngText(
    "Top rate 39.6%",
    "This calculator · conventional · FY2026-2035 · CBO Feb 2026 baseline · Option check",
    "Fiscal Policy Calculator, fiscal.lwilsesamson.com/explore/top-rate-39-6",
  );
  const layout = slideLayout(text, 880, 260, measureTitle, measureFoot);

  assert.equal(layout.width, 1920);
  assert.equal(layout.height, 1080);
  assert.equal(layout.width, SLIDE_WIDTH);
  assert.equal(layout.height, SLIDE_HEIGHT);
  assert.ok(SLIDE_TITLE_LINE > TITLE_LINE);
  assert.ok(SLIDE_FOOT_LINE > FOOT_LINE);

  // Chart box stays inside margins and between title and footer.
  assert.ok(layout.chartX >= layout.pad);
  assert.ok(layout.chartX + layout.chartWidth <= layout.width - layout.pad);
  const lastTitleBaseline = layout.titleY + (layout.titleLines.length - 1) * layout.titleLine;
  assert.ok(layout.chartY > lastTitleBaseline);
  assert.ok(layout.chartY + layout.chartHeight < layout.footY);

  // Footer stays inside the 1920x1080 canvas.
  assert.ok(layout.footLines.length >= 2);
  const lastFootBaseline = layout.footY + (layout.footLines.length - 1) * layout.footLine;
  assert.ok(lastFootBaseline < layout.height);
  assert.ok(lastFootBaseline <= layout.height - SLIDE_PAD);
});

test("slideLayout wraps long titles within the canvas width without pushing footer off canvas", () => {
  const measureTitle = (sample: string) => sample.length * 26;
  const measureFoot = (sample: string) => sample.length * 14;
  const longTitle =
    "A very long proposal title about repealing the state and local tax deduction cap and extending individual rates over the ten-year budget window";
  const text = pngText(
    longTitle,
    "This calculator · conventional · FY2026-2035 · CBO Feb 2026 baseline · Real-policy check",
    "Fiscal Policy Calculator, fiscal.lwilsesamson.com/explore/salt-cap-repeal",
  );
  const layout = slideLayout(text, 600, 260, measureTitle, measureFoot);
  const maxWidth = layout.width - 2 * layout.pad;

  assert.ok(layout.titleLines.length >= 2);
  for (const line of layout.titleLines) {
    assert.ok(measureTitle(line) <= maxWidth || !line.includes(" "), line);
  }
  for (const line of layout.footLines) {
    assert.ok(measureFoot(line) <= maxWidth || !line.includes(" "), line);
  }

  const lastTitleBaseline = layout.titleY + (layout.titleLines.length - 1) * layout.titleLine;
  const lastFootBaseline = layout.footY + (layout.footLines.length - 1) * layout.footLine;
  assert.ok(layout.chartY > lastTitleBaseline);
  assert.ok(layout.chartY + layout.chartHeight < layout.footY);
  assert.ok(lastFootBaseline < layout.height);
});
