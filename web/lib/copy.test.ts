import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { presets } from "./data";

const WEB_DIR = fileURLToPath(new URL("..", import.meta.url));
const SOURCE_DIRS = ["app", "components", "lib"];

/**
 * Conservative list of unambiguous British spellings.
 * Keep this list in sync with tests/test_copy_spelling.py.
 * Deliberately excludes words that are valid US forms or context-dependent
 * ("license", "practice", "advisor", "de minimis", "cancellation", "totally", "analyses").
 */
const BRITISH_WORDS = new Set([
  // -our / -or
  "behaviour",
  "behaviours",
  "behavioural",
  "labour",
  "labours",
  "favour",
  "favours",
  "favoured",
  "favouring",
  "favourable",
  "unfavourable",
  "colour",
  "colours",
  "coloured",
  "neighbour",
  "neighbours",
  "neighbourhood",
  "neighbourhoods",
  "honour",
  "honours",
  "honoured",
  "honouring",
  "harbour",
  "harbours",
  // -ise / -ize
  "specialise",
  "specialises",
  "specialised",
  "specialising",
  "recognise",
  "recognises",
  "recognised",
  "recognising",
  "organise",
  "organises",
  "organised",
  "organising",
  "organisation",
  "organisations",
  "summarise",
  "summarises",
  "summarised",
  "summarising",
  "normalise",
  "normalises",
  "normalised",
  "normalising",
  "standardise",
  "standardises",
  "standardised",
  "standardising",
  "prioritise",
  "prioritises",
  "prioritised",
  "prioritising",
  "utilise",
  "utilises",
  "utilised",
  "utilising",
  "utilisation",
  "realise",
  "realises",
  "realised",
  "realising",
  "unrealised",
  "characterise",
  "characterises",
  "characterised",
  "characterising",
  "characterisation",
  "categorise",
  "categorises",
  "categorised",
  "categorising",
  "penalise",
  "penalises",
  "penalised",
  "penalising",
  "itemise",
  "itemises",
  "itemised",
  "itemising",
  "itemiser",
  "itemisers",
  "itemisation",
  "modernise",
  "modernises",
  "modernised",
  "modernising",
  "modernisation",
  "subsidise",
  "subsidises",
  "subsidised",
  "subsidising",
  "capitalise",
  "capitalises",
  "capitalised",
  "capitalising",
  "capitalisation",
  "authorise",
  "authorises",
  "authorised",
  "authorising",
  "parameterise",
  "parameterises",
  "parameterised",
  "parameterising",
  "parameterisation",
  "optimise",
  "optimises",
  "optimised",
  "optimising",
  "optimisation",
  "minimise",
  "minimises",
  "minimised",
  "minimising",
  "maximise",
  "maximises",
  "maximised",
  "maximising",
  "stabilise",
  "stabilises",
  "stabilised",
  "stabilising",
  "equalise",
  "equalises",
  "equalised",
  "equalising",
  "finalise",
  "finalises",
  "finalised",
  "finalising",
  // -lled / -lling / -ller
  "modelled",
  "modelling",
  "modeller",
  "modellers",
  "unmodelled",
  "labelled",
  "labelling",
  "relabelled",
  "relabelling",
  "mislabelled",
  "cancelled",
  "cancelling",
  "travelled",
  "travelling",
  "totalling",
  "totalled",
  // Other unambiguous British forms
  "centre",
  "centres",
  "centred",
  "centring",
  "licence",
  "licences",
  "defence",
  "defences",
  "programme",
  "programmes",
  "judgement",
  "judgements",
  "analyse",
  "analysed",
  "analysing",
  "ageing",
  "grey",
  "greys",
  "artefact",
  "artefacts",
  "aluminium",
  "analogue",
  "analogues",
  "enrol",
  "enrols",
  "enrolment",
  "enrolments",
]);

/**
 * Exact tokens that must stay in web source code, each with a one-line reason.
 */
const ALLOWED_TOKENS: Record<string, string> = {
  "aria-labelledby": "Standard HTML/ARIA attribute name.",
  unmodelled: "Compared pair-kind enum value matching fiscal_model/package_interactions.py.",
};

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

function stripComments(source: string): string {
  // Replace block comments with spaces while keeping newlines intact for line reporting.
  const withoutBlock = source.replace(/\/\*[\s\S]*?\*\//g, (match) => match.replace(/[^\n]/g, " "));
  // Strip line comments preceded by start-of-line or delimiter whitespace, preserving https:// URLs.
  return withoutBlock.replace(/(^|[\s;{])\/\/[^\n]*/gm, "$1");
}

function stripUrls(line: string): string {
  return line.replace(/https?:\/\/[^\s"'`<>)]+/g, " ");
}

test("web source files use US spelling", () => {
  const files = SOURCE_DIRS.flatMap((sub) => walkSourceFiles(path.join(WEB_DIR, sub)));
  assert.ok(files.length > 0);
  const failures: string[] = [];

  for (const file of files) {
    const rel = path.relative(WEB_DIR, file).replace(/\\/g, "/");
    const stripped = stripComments(fs.readFileSync(file, "utf8"));
    const lines = stripped.split(/\r?\n/);

    lines.forEach((rawLine, index) => {
      const line = stripUrls(rawLine);
      const tokens = line.match(/[A-Za-z][A-Za-z0-9_-]*/g);
      if (!tokens) return;
      for (const token of tokens) {
        const lower = token.toLowerCase();
        if (Object.prototype.hasOwnProperty.call(ALLOWED_TOKENS, lower)) continue;
        for (const part of lower.split(/[-_]+/)) {
          if (BRITISH_WORDS.has(part)) {
            failures.push(`${rel}:${index + 1}: "${token}"`);
            break;
          }
        }
      }
    });
  }

  assert.deepEqual(failures, [], `British spelling(s) found in web source:\n${failures.join("\n")}`);
});

/** Every aria attribute the pages may use. The standard keeps its own spelling, "labelledby" included. */
const ARIA_ATTRIBUTES = new Set(
  ("atomic busy checked colcount colindex colspan controls current describedby description details disabled " +
    "errormessage expanded haspopup hidden invalid keyshortcuts label labelledby level live modal multiline " +
    "multiselectable orientation owns placeholder posinset pressed readonly relevant required roledescription " +
    "rowcount rowindex rowspan selected setsize sort valuemax valuemin valuenow valuetext activedescendant autocomplete")
    .split(" "),
);

test("aria attributes are spelled the way the standard spells them", () => {
  // A misspelled one does nothing and nothing says so. The switch to US spelling had turned one into
  // "aria-labeledby", so Build's exports lost their name for a screen reader.
  const failures: string[] = [];
  for (const file of ["app", "components"].flatMap((sub) => walkSourceFiles(path.join(WEB_DIR, sub)))) {
    const source = stripComments(fs.readFileSync(file, "utf8"));
    for (const [attribute, name] of source.matchAll(/\baria-([a-z]+)/g)) {
      if (!ARIA_ATTRIBUTES.has(name)) failures.push(`${path.relative(WEB_DIR, file)}: ${attribute}`);
    }
  }
  assert.deepEqual(failures, []);
});

test("exported preset display_name fields, when present, have no emoji or bracketed dollar figure", () => {
  const list = presets();
  assert.ok(list.length > 0);
  const emojiRe = /\p{Extended_Pictographic}|\uFE0E|\uFE0F/u;
  const bracketDollarRe = /\([^)]*\$[^)]*\)/;

  for (const info of list) {
    if (info.display_name === undefined) continue;
    assert.ok(info.display_name.trim().length > 0, `${info.id}: empty display_name`);
    assert.doesNotMatch(info.display_name, emojiRe, `${info.id}: emoji in display_name "${info.display_name}"`);
    assert.doesNotMatch(
      info.display_name,
      bracketDollarRe,
      `${info.id}: bracketed dollar figure in display_name "${info.display_name}"`,
    );
    assert.ok(!info.display_name.includes("\\$"), `${info.id}: escaped dollar in display_name "${info.display_name}"`);
  }
});
