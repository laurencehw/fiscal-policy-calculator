// Presets Tailor can score as a rate and a threshold. tests/test_tailor_shapes.py
// sends each one through the scoring route and compares the answer with the
// preset's own score, so a shape that stops reproducing its page fails there.
import { toQuery, type TailorInput } from "./tailor";

export const TAILOR_SHAPES: Record<string, TailorInput> = {
  "top-rate-39-6": { kind: "income", rate: 2.6, who: 400_000, duration: 10, dynamic: false },
  "middle-class-rate-cut-2pp": { kind: "income", rate: -2, who: 50_000, duration: 10, dynamic: false },
  "across-the-board-rate-cut-5pp": { kind: "income", rate: -5, who: 0, duration: 10, dynamic: false },
  "top-rate-45": { kind: "income", rate: 8, who: 609_350, duration: 10, dynamic: false },
  "corporate-28pct": { kind: "corporate", rate: 7, who: 0, duration: 10, dynamic: false },
};

/** True when Tailor's rate form reproduces this preset's ten-year figure. */
export function adjustable(presetId: string): boolean {
  return Object.prototype.hasOwnProperty.call(TAILOR_SHAPES, presetId);
}

export function tailorHref(presetId: string): string | null {
  const shape = TAILOR_SHAPES[presetId];
  return shape ? `/tailor?${toQuery(shape)}` : null;
}

/**
 * The preset a Tailor request reproduces, if any: same kind, rate, threshold and
 * duration (the dynamic switch does not change the policy). Tailor uses it to
 * show the preset's published score instead of saying none is on file.
 */
export function matchingPreset(input: Pick<TailorInput, "kind" | "rate" | "who" | "duration">): string | null {
  for (const [id, shape] of Object.entries(TAILOR_SHAPES)) {
    if (
      shape.kind === input.kind &&
      Math.abs(shape.rate - input.rate) < 1e-9 &&
      shape.who === input.who &&
      shape.duration === input.duration
    ) {
      return id;
    }
  }
  return null;
}
