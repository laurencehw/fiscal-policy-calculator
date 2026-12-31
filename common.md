# Rules for all three jobs

Repository: https://github.com/laurencehw/fiscal-policy-calculator (public). Start from the branch
`claude/household-incomes-of-each-year`. Its code is finished and measured.

- Read `CLAUDE.md` first. It has the rules of the repository, and they apply to you.
- Never set a rate, a response or an amount to come closer to a published score.
- Blind tests: never open or print `sealed.json`, the results of the blind tests in `docs/VALIDATION.md`, or
  the pages of CBO's options of December 2026. Never run `scripts/cbo2027_blind_test.py`.
- Never run a script that writes data: `scripts/export_static.py`, `scripts/build_*.py`,
  `scripts/derive_policy_tags.py`, `scripts/fetch_*.py`. Never change `site_data/`, a `.csv` or a `.db` file.
- Leave `ANTHROPIC_API_KEY` unset when you run Python tests.
- No name of a person and no email address in anything you write. Write "the owner" if you must.
- Do not merge, do not open a pull request, do not comment on GitHub, do not push to `main`.
- If you are not sure of a fact, do not write it. Put it on the list of doubts in your report.
