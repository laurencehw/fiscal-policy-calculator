import { test } from "node:test";
import assert from "node:assert/strict";
import {
  ARCHIVED_AREA,
  baselineEyebrow,
  baselineGapNote,
  chipText,
  chipWorthy,
  currentLawFigure,
  currentLawLine,
  isArchived,
  listChipText,
  scoredAgainst,
} from "./lawStatus";
import { buildCatalog, preset, presets, presetsByArea } from "./data";
import type { LawStatus } from "./types";

const superseded: LawStatus = { status: "superseded", label: "Superseded by later law", note: "n", pre_2025_law: true, as_of: "2026-11-17" };
const proposed: LawStatus = { status: "proposed", label: "Proposed — not enacted", note: "n", pre_2025_law: false, as_of: "2026-11-17" };

test("a superseded preset is never labeled with the current baseline", () => {
  const line = baselineEyebrow("FY2026-2035", "February 2026", superseded);
  assert.match(line, /^Archived proposal · FY2026-2035/);
  assert.match(line, /pre-2025 law/);
  assert.match(line, /not the CBO February 2026 baseline/);
  assert.equal(baselineEyebrow("FY2026-2035", "February 2026", proposed), "FY2026-2035 · CBO February 2026 baseline");
  assert.equal(baselineEyebrow("FY2026-2035", "February 2026", null), "FY2026-2035 · CBO February 2026 baseline");
});

test("an archived score that starts from an older law names that law", () => {
  const law = "the law before the 2022 Inflation Reduction Act";
  const older: LawStatus = { ...superseded, status: "partially", scored_against: law };
  assert.equal(scoredAgainst(older), law);
  assert.equal(scoredAgainst(superseded), "pre-2025 law");
  assert.equal(
    baselineEyebrow("FY2026-2035", "February 2026", older),
    `Archived proposal · FY2026-2035 · scored against ${law}, not the CBO February 2026 baseline`,
  );
  assert.equal(chipText(older), "Scored against an older law");
  const note = baselineGapNote(older, "February 2026")!;
  assert.match(note, /^This score is measured against the law before the 2022 Inflation Reduction Act\./);
  // The July 2025 law did not touch that funding, so the note cannot name it.
  assert.doesNotMatch(note, /119-21|tariffs/);
  assert.match(baselineGapNote(superseded, "February 2026")!, /P\.L\. 119-21/);
});

test("lists chip every status but a live proposal's", () => {
  assert.equal(chipWorthy(superseded), true);
  assert.equal(chipWorthy(proposed), false);
  assert.equal(chipWorthy(null), false);
  assert.equal(chipText(superseded), "Superseded by P.L. 119-21");
  assert.equal(chipText({ ...superseded, status: "partially" }), "Scored against pre-2025 law");
  assert.equal(chipText({ ...superseded, status: "enacted", pre_2025_law: false }), "Already law");
  const made: LawStatus = { ...proposed, status: "hypothetical", label: "Hypothetical" };
  assert.equal(chipWorthy(made), true);
  assert.equal(chipText(made), "Hypothetical");
});

test("a list marks an archived proposal nobody enacted by the law its score starts from", () => {
  const archived: LawStatus = { ...proposed, pre_2025_law: true };
  assert.equal(chipWorthy(archived), true);
  assert.equal(listChipText(archived), "Scored against pre-2025 law");
  // Its own page still says where the proposal stands.
  assert.equal(chipText(archived), "Proposed, not enacted");
  assert.equal(listChipText(superseded), chipText(superseded));
  for (const info of presets()) {
    if (isArchived(info.status)) assert.equal(chipWorthy(info.status), true, info.id);
  }
});

test("every proposal says where it stands, and a note does not repeat its chip", () => {
  for (const info of presets()) {
    assert.ok(info.status?.note, info.id);
    const chip = chipText(info.status!);
    assert.notEqual(chip, info.status!.status, info.id);
    if (chip === "Proposed, not enacted") assert.doesNotMatch(info.status!.note, /not enacted/i, info.id);
  }
});

test("a partial status not tied to the 2025 law does not name it", () => {
  const tariff: LawStatus = { status: "partially", label: "Partly overtaken since proposed", note: "executive order", pre_2025_law: false, as_of: "2026-11-17" };
  assert.doesNotMatch(chipText(tariff), /119-21/);
});

const answer = (kind: "already_law" | "same_as" | "not_computed", same_as: string | null = null) => ({
  kind,
  billions: kind === "already_law" ? 0 : null,
  same_as,
  already_ended_billions: null,
  reason: "r",
  source: "s",
  url: "u",
});

test("a pre-2025-law preset's current-law figure follows its kind", () => {
  const lookup = (id: string) => (id === "salt-cap-repeal" ? 740.3 : null);
  assert.equal(currentLawFigure({ ...superseded, current_law: answer("already_law") }, lookup), 0);
  assert.equal(currentLawFigure({ ...superseded, current_law: answer("same_as", "salt-cap-repeal") }, lookup), 740.3);
  assert.equal(currentLawFigure({ ...superseded, current_law: answer("not_computed") }, lookup), null);
  assert.equal(currentLawFigure({ ...proposed, current_law: answer("already_law") }, lookup), null);
  assert.equal(currentLawLine({ ...superseded, current_law: answer("already_law") }, 0), "$0 on current law: already law");
  assert.equal(currentLawLine({ ...superseded, current_law: answer("not_computed") }, null), "Not scored on current law");
  assert.equal(currentLawLine(proposed, null), null);
});

test("every exported pre-2025-law preset has a current-law answer, and no-SALT-cap TCJA reads the SALT repeal score", () => {
  const read = (id: string) => preset(id)?.conventional.ten_year_deficit_impact ?? null;
  const pre = presets().filter((info) => info.status?.pre_2025_law);
  assert.ok(pre.length >= 12);
  for (const info of pre) assert.ok(info.status?.current_law, info.id);
  const noCap = presets().find((info) => info.id === "tcja-extension-no-salt-cap");
  assert.equal(currentLawFigure(noCap?.status, read), read("salt-cap-repeal"));
  const full = presets().find((info) => info.id === "tcja-full-extension");
  assert.equal(currentLawFigure(full?.status, read), 0);
});

test("the seventeen archived presets sit in their own group, last on Explore and Build", () => {
  const groups = presetsByArea();
  const last = groups[groups.length - 1];
  assert.equal(last.area, ARCHIVED_AREA);
  const archivedIds = last.presets.map((p) => p.id).sort();
  const flagged = presets().filter((p) => isArchived(p.status)).map((p) => p.id).sort();
  assert.deepEqual(archivedIds, flagged);
  assert.equal(flagged.length, 17);
  // No archived preset appears in any other group.
  for (const group of groups.slice(0, -1)) {
    for (const p of group.presets) assert.equal(isArchived(p.status), false, p.id);
  }
  // Build: every archived catalog row carries the archived area, and nothing else does.
  for (const row of buildCatalog()) assert.equal(row.area === ARCHIVED_AREA, isArchived(row.status), row.build_id);
});

test("archiving is presentation only: an archived preset keeps its page and its stored score", () => {
  for (const info of presets().filter((p) => isArchived(p.status))) {
    assert.equal(typeof preset(info.id)?.conventional.ten_year_deficit_impact, "number", info.id);
  }
});
