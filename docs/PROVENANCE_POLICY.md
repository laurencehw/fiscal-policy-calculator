# Published estimates: provenance policy

This repository keeps a single ledger of published fiscal estimates from outside organizations under `fiscal_model/data_files/published_estimates/<preset_id>.yaml`. Each file stores what other estimators published for one preset, along with its budget window, scoring basis, scope notes, and source record.

## Verification statuses

| Status | Meaning | Who may set it | Exported to `site_data/estimates.json` |
| --- | --- | --- | --- |
| `verified_primary` | I read the figure directly from the estimator's own publication or table. | Site owner only | Yes |
| `verified_secondary` | I read the figure from another organization's table that quotes the estimator, because the estimator's own table could not be read. | Site owner only | Yes |
| `carried_over` | The figure was already in one of the repository's own source files before this ledger existed. `carried_from` names the file and row, and a test compares the two on every run. I have not yet re-read the estimator's table for the ledger. | Only for a figure already in those files | Yes |
| `pending_check` | Proposed addition awaiting owner verification against the source table. | Anyone opening a PR | No |
| `superseded` | Replaced by a newer estimate record linked through `supersedes`. | Site owner / maintainers | No |
| `withdrawn` | Retracted or found not to match the preset; kept on record for auditability. | Site owner / maintainers | No |

Only I (the site owner) may set `verified_primary` or `verified_secondary`, and only after reading the estimator's own table. Whenever I mark a record verified, I must fill in `provenance.url`, `provenance.page_or_table`, `provenance.verbatim_figure_text` (the figure as printed), `provenance.verified_at` (the date I read it, `YYYY-MM-DD`), and `provenance.verified_by`.

## Figures and sign convention

Every figure in the ledger is stored exactly as published, in billions of nominal dollars. Nothing is rescaled across budget windows or converted per percentage point. All amounts follow the repository sign convention: positive increases the deficit, and negative reduces it. When a document gives a ten-year figure without naming the years, the record leaves both years empty and its window label says so.

## One record per organization

A record belongs to the organization that produced the figure. When one organization's table sets its own score beside two others, that is three records, and the two it quotes carry its name in `publisher_label` and say "as tabulated" in `scope_notes`. A range record is only for a range that one estimator published itself. A spread between organizations is never stored as one organization's range.

## Variants and calibration

When one organization publishes two scenarios under the same date, scoring basis, and window (such as JCT's two Pillar Two scenarios), each record must carry a distinct `variant_label` of 1 to 60 characters so the page can tell them apart.
When `scripts/export_static.py` writes `site_data/estimates.json`, it adds a preset-level `calibration` block wherever one of the calculator's channels is calibrated to published scores: `estimators` (the organizations), `estimate_ids` (the particular records it was calibrated to, which are the only ones the page tags "calibrated to") and `note`.
Presets with no such calibration carry no `calibration` key, and no published figure in the ledger is modified by export.

## How to add a record

1. Edit the preset's YAML file in `fiscal_model/data_files/published_estimates/<preset_id>.yaml` and add the new record with `provenance.verification_status: pending_check`.
2. Run `python scripts/check_published_estimates.py` and fix every reported problem.
3. Open a pull request.

Records with status `pending_check`, `superseded`, or `withdrawn` never reach `site_data/estimates.json`.

## Why a row missed

When a benchmark row misses by 15 percent or more, I want the page to say why in a sentence or two. Those explanations live in `fiscal_model/data_files/validation/miss_explanations.yaml`, one entry per row, each under one of ten causes: Different policy scope, Different budget window, Different law in the baseline, Older or newer baseline data, Tax base simplified, Different behavioral response, Timing or phase-in, Interaction left out, Published target withdrawn, and Same check as another comparison. Each cause also belongs to one of four plain-language kinds that a reader sees first: Calculator limit (Tax base simplified, Interaction left out), Different scoring rules (scope, budget window, law in the baseline, timing), Different economics (behavioral response) and Different data (an older or newer baseline). Which law a score starts from is a judgment; which projection it reads is data, so the two are kept apart. A withdrawn comparison is its own kind, for the last two causes.

An explanation is drafted only from what that row's own record already says, and every number in it has to appear in that record. Where the record gives no reason for the gap, the entry stays blank and says so. A reason on file that works against the direction of the gap is not listed as a cause.

Every entry starts as `status: draft`. Only I approve one, by setting `status: approved` and `approved_at`. A draft is never exported and never shown on the site.

Run `python scripts/check_miss_explanations.py` to check the file, trace its numbers back to each row's record, and list rows that still need an entry.
