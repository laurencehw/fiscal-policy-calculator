# Job 10: find errors in "the 28% limit on gifts to charity, worked out on tax returns"

Read `common.md` first (this job starts from the branch `claude/charity-limit` instead). You change nothing and
download nothing. You are the second reader, and nobody has told you where it could be wrong.

**Part A, the code.**

1. Read `planning/lanes/REVIEW_gift_limit.md` for what the change is meant to do and what came out.
2. Read the change: `git diff origin/claude/second-reading...origin/claude/charity-limit -- '*.py'`, above all
   `fiscal_model/charitable_gifts.py`, `fiscal_model/tax_expenditures_core.py`, `fiscal_model/itemized_deductions.py`,
   `fiscal_model/microsim/engine.py`, `fiscal_model/microsim/salt_imputation.py`, `fiscal_model/distribution_laws.py`,
   `fiscal_model/package_interactions.py`, `tests/test_charitable_gifts.py`, and what the new module calls:
   `fiscal_model/salt_itemizers.py` and `fiscal_model/tax_expenditure_distributions.py`.
3. Look for real errors: the law against 26 U.S.C. 170(b)(1)(G), 170(b)(1)(I), 170(p), 68 and 55 (open them at
   www.law.cornell.edu); gifts below the floor of 0.5% counted as deducted; the share of itemizers who give used once
   for people and once for dollars; the ceiling of 60% put on the whole list and not on the gifts; the money above the
   ceiling shared out so that the total or the number of itemizers changes; the order in which deductions come off; the
   standard deduction compared with the wrong side; the limit in the top bracket counted twice or left out; the minimum
   tax; the response counted on gifts that save nothing, its sign, or the 28 cents applied to it; the part of a year
   that is paid in the next fiscal year; an answer kept under a key that is too coarse; the household file's version of
   the rule in `engine.py` against the one on tax returns; the overlaps in Build; a `TaxExpenditurePolicy` for gifts with
   another action or another limit that still takes an old amount; a page, a comparison or "Who pays" that still takes
   the old path; a docstring that says what the code does not do.
4. Work out one year yourself, tax year 2026, in a short script outside the repository that draws returns at random. It may
   use `fiscal_model.salt_itemizers` (the returns, the law, who itemizes, the tax) and must not import
   `fiscal_model.charitable_gifts`. The method is in the plan, sections 3 and 8, and in `docs/METHODOLOGY.md`, "The Limit
   on Gifts to Charity". Say by how much your amounts differ from $9.09 billion for the limit, $1.80 billion for the
   response and 2.3 million returns that pay more.
5. Prove each error with a short script outside the repository and its output. Without a number it goes under "Not
   shown".

**Part B, the texts.**

6. Read the same diff for `docs/`, `planning/`, `README.md`, `CLAUDE.md`, `web/`,
   `fiscal_model/validation/`, `fiscal_model/app_data.py`, `fiscal_model/policy_status.py` and
   `fiscal_model/data_files/`. Say where two texts disagree on a figure, where a sum or a percentage does not follow
   from the figures beside it, where a reason is claimed without evidence, and where a sentence cannot be understood by
   a reader who has not seen the code. The main readers are students and journalists.
7. Search the whole repository (without `site_data/`, `planning/*_RECORD.md`, older plans, `docs/CHANGELOG.md` and
   `docs/VALIDATION_NOTES.md`) for a text that still describes the old way: $12.5 billion a year for this limit, a score of
   $168.8 billion, 22% added for people who give less, a table for this page split by the IRS's classes of income, eight
   published tables of who pays, 39 pages without a change in work, or 75 real-policy checks and 11 tuned ones.

Write the report as text, at most 110 lines: each error with file and line, what is wrong, the proof, and how much a
result moves by it. Then "Not shown", then what you checked and found in order.
