# Job 3: what the next piece on the credits touches

Read `common.md` first. You change nothing and you decide nothing. You collect the facts for a plan.

`planning/ROADMAP.md`, item 2, "One rate of growth in the credits' scores": the scores of the child credit, of the
credit for workers without children and of the credits in S. 4042 take the household file of 2023, raise all incomes at
one rate (`credits_current_law.income_growth`, CBO's wages per return) and leave the number of families without children
at its level of 2023 (`credits_current_law.families_in`). "Who pays" takes the families of each year from
`fiscal_model/microsim/families_by_year.py`, with CBO's number of people and its amount of each kind of income.

Answer these questions from the code, with file and line:

1. Which functions call `families_in`, `income_growth`, `with_projected_children` and `calculator_for`, directly or
   through others? Which page of the site and which comparison in `fiscal_model/validation/` rests on each?
2. What would `families_by_year` have to give so that `families_in(year)` can use it? Compare the columns: which exist
   in both, which are missing, which mean something else?
3. The credits' scores run on projections of different dates (`projections_by_date.py`, `edition.py`). Which years and
   editions do they ask for, and can `families_by_year` answer for each of them? Where would it stop with an error?
4. Which tests hold a number that rests on today's `families_in`? Give the test and the number.
5. Which texts say how the credits' scores get to a later year (METHODOLOGY, VALIDATION, gap notes in
   `fiscal_model/data_files/validation/miss_explanations.yaml`, Ask's notes, page texts)?
6. In numbers, without computing any score: for 2026, 2030 and 2035, how many families without children and how many
   workers without children aged 25 to 64 with pay under $20,000 does each of the two ways have, and what are the
   total wages of families under $50,000? Give the script.

Do not compute the score of any page or comparison with the new families. The plan with its expected ranges has to be
committed before that.

Write `report-3.md`, at most 120 lines.
