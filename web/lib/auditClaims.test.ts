import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { gapPct } from "./audit";
import { evidence, sealedBattery, snapshotFile, snapshotIndex } from "./data";
import { latestEntry } from "./research";
import { FIGURE_TIERS, FIGURE_TIER_KEYS } from "./tiers";

const WEB_DIR = fileURLToPath(new URL("..", import.meta.url));
const SOURCE_DIRS = ["app", "components", "lib"];

/**
 * Explicit allowlist for hyphen/space "out-of-sample" / "out of sample" outside
 * sentences explaining sealed checks. Kept under 10 entries; every entry must
 * carry a concrete reason.
 */
const OUT_OF_SAMPLE_ALLOWLIST: { file: string; contains: string; reason: string }[] = [
  {
    file: "lib/tiers.ts",
    contains: "/audit#tier-out-of-sample",
    reason: "Existing /audit tier card anchor ID kept stable per URL contract.",
  },
  {
    file: "lib/audit.ts",
    contains: 'export type TierCardId = "sealed" | "out-of-sample"',
    reason: "Existing TierCardId union member backing the #tier-out-of-sample anchor.",
  },
  {
    file: "lib/audit.ts",
    contains: 'id: "out-of-sample",',
    reason: "Existing tier card anchor ID #tier-out-of-sample on /audit.",
  },
];

function walkSourceFiles(dir: string): string[] {
  const out: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      out.push(...walkSourceFiles(full));
    } else if (/\.tsx?$/.test(entry.name) && !/\.test\.tsx?$|\.d\.ts$/.test(entry.name)) {
      out.push(full);
    }
  }
  return out;
}

function relPath(file: string): string {
  return path.relative(WEB_DIR, file).replace(/\\/g, "/");
}

function allSourceFiles(): string[] {
  return SOURCE_DIRS.flatMap((sub) => walkSourceFiles(path.join(WEB_DIR, sub)));
}

test("no source file makes forbidden accuracy claims", () => {
  const files = allSourceFiles();
  assert.ok(files.length > 0);
  const failures: string[] = [];

  for (const file of files) {
    const rel = relPath(file);
    const lines = fs.readFileSync(file, "utf8").split(/\r?\n/);
    lines.forEach((line, index) => {
      const lineNo = index + 1;
      if (/\bconfidence intervals?\b/i.test(line) && !/\bnot (?:a )?(?:[a-z-]+\s+)?confidence intervals?\b/i.test(line)) {
        failures.push(`${rel}:${lineNo}: "${line.trim()}"`);
      }
      if (/\bp-values?\b|\bCBO-verified\b|\bofficial accuracy\b|\bcertified\b/i.test(line)) {
        failures.push(`${rel}:${lineNo}: "${line.trim()}"`);
      }
    });
  }

  assert.deepEqual(failures, [], `Forbidden accuracy claim(s) found:\n${failures.join("\n")}`);
});

test('"out-of-sample" and "out of sample" appear only when explaining sealed checks or in the allowlist', () => {
  assert.ok(OUT_OF_SAMPLE_ALLOWLIST.length < 10, "Keep the allowlist under 10 entries.");
  const files = allSourceFiles();
  const failures: string[] = [];

  for (const file of files) {
    const rel = relPath(file);
    const lines = fs.readFileSync(file, "utf8").split(/\r?\n/);
    lines.forEach((line, index) => {
      if (!/\bout[- ]of[- ]sample\b/i.test(line)) return;
      const context = lines.slice(Math.max(0, index - 2), index + 1);
      if (context.some((l) => /\bsealed\b/i.test(l))) return;
      if (OUT_OF_SAMPLE_ALLOWLIST.some((entry) => entry.file === rel && line.includes(entry.contains))) return;
      failures.push(`${rel}:${index + 1}: "${line.trim()}"`);
    });
  }

  assert.deepEqual(failures, [], `Unexpected "out-of-sample" wording:\n${failures.join("\n")}`);
});

test("headline tier means are never hardcoded as literals in key site pages and libs", () => {
  const ev = evidence();
  const sealed = sealedBattery();
  const rawMeans: number[] = [
    ev.out_of_sample.mean_abs_error,
    ev.calibrated.reconstruction.mean_abs_error,
    ev.calibrated.fitted.mean_abs_error,
    ev.leave_one_out.mean_abs_error,
  ];
  if (sealed && typeof sealed.summary.mean_abs_error === "number") {
    rawMeans.push(sealed.summary.mean_abs_error);
  }
  const literals = [...new Set(rawMeans.map(gapPct))];
  assert.ok(literals.length >= 4);

  const targets = [
    "app/methods/page.tsx",
    "app/about/page.tsx",
    "app/audit/page.tsx",
    "app/page.tsx",
    "lib/home.ts",
    "lib/audit.ts",
  ];
  const failures: string[] = [];

  for (const rel of targets) {
    const lines = fs.readFileSync(path.join(WEB_DIR, rel), "utf8").split(/\r?\n/);
    lines.forEach((line, index) => {
      for (const literal of literals) {
        const pattern = new RegExp(`(?<![0-9.])${literal.replace(".", "\\.")}`);
        if (pattern.test(line)) {
          failures.push(`${rel}:${index + 1}: literal headline figure ${literal}`);
        }
      }
    });
  }

  assert.deepEqual(failures, [], `Hardcoded headline tier mean(s) found:\n${failures.join("\n")}`);
});

test("validation summaries served by /api/v1/validation and evidence() expose no top-level pooled mean", () => {
  const pooledKey = /^(?:overall_|all_|pooled_)?(?:mean|median)_abs_(?:error|percent_difference|pct_error)|^(?:pooled|overall)_/i;

  const evKeys = Object.keys(evidence());
  for (const key of evKeys) {
    assert.doesNotMatch(key, pooledKey, `evidence() has top-level pooled key "${key}"`);
  }

  const latest = latestEntry(snapshotIndex());
  assert.ok(latest, "expected at least one committed snapshot");
  const { data } = snapshotFile(latest);
  assert.ok(data.validation && typeof data.validation === "object", "expected validation summary in latest snapshot");
  for (const key of Object.keys(data.validation)) {
    assert.doesNotMatch(key, pooledKey, `snapshot validation has top-level pooled key "${key}"`);
  }
});

test("all five figure tiers define a non-empty badge, name, description and /audit# href", () => {
  assert.deepEqual([...FIGURE_TIER_KEYS], ["sealed", "out_of_sample", "reconstruction", "fitted", "none"]);
  for (const key of FIGURE_TIER_KEYS) {
    const tier = FIGURE_TIERS[key];
    assert.ok(tier.badge.trim().length > 0, `${key}.badge is empty`);
    assert.ok(tier.name.trim().length > 0, `${key}.name is empty`);
    assert.ok(tier.description.trim().length > 0, `${key}.description is empty`);
    assert.ok(tier.href.startsWith("/audit#"), `${key}.href must start with /audit#, got ${tier.href}`);
  }
  assert.equal(FIGURE_TIERS.out_of_sample.badge, "Option check");
  assert.match(FIGURE_TIERS.out_of_sample.description, /practice set, not a blind test/i);
  assert.match(FIGURE_TIERS.out_of_sample.description, /none of them is a tax cut/i);
  assert.match(FIGURE_TIERS.fitted.description, /says nothing about accuracy/i);
  assert.equal(FIGURE_TIERS.fitted.badge, "Tuned (not a test)");
});
