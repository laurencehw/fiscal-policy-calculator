# Job 9: read the whole site and find what is wrong on it

Read `common.md` first (this job starts from the branch `claude/carbon-tax-older-options` instead). You change nothing
in the repository and download no data files. You are the second reader, and nobody has told you where it could be wrong.

`job9/pages/` has the text of every page of the site as it will look after the two open pull requests. The tables by
year are taken out (their sums were checked), and so are the lines that most proposal pages share (they are in
`_shared_lines.txt`) and the parts on blind tests. A minus lowers the deficit, a plus adds to it. Today is January 1, 2027.

Run four separate readings, each in a fresh context, so that each has room for its texts.

1. **Proposals on people's taxes and credits.** `explore_` + aca-ptc-extend-enhanced, aca-ptc-repeal,
   across-the-board-rate-cut-5pp, american-family-act-child-credit, amt-repeal-individual,
   cap-employer-health-exclusion, car-loan-interest-deduction-permanent, charitable-deduction-cap, ctc-expansion-2021,
   eitc-childless-expansion, estate-exemption-3-5m, estate-repeal, keep-your-pay-act, middle-class-rate-cut-2pp,
   millionaire-surtax-5pp, millionaires-surtax-act, mortgage-deduction-eliminate, niit-expand,
   overtime-deduction-permanent, salt-cap-40k-permanent, salt-cap-repeal, salt-deduction-eliminate,
   senior-deduction-permanent, step-up-basis-eliminate, tips-deduction-permanent, top-rate-39-6, top-rate-45,
   ultra-millionaire-surtax-3pp, working-americans-surtax, working-americans-tax-cut.
2. **All other proposals**, the 17 archived ones included.
3. **The general pages**: home, about, methods, audit, estimates, glossary, parameters, budget, social-security,
   generations, states, data, compare, build, tailor, tracker, changes, explore, ask, privacy, contact and the pages
   that begin with `for`.
4. **What is said in several places**: the classroom pages (`classroom*.txt`) and the notes that the site's assistant
   reads (`fiscal_model/assistant/knowledge/*.md` in the repository), both against the methods page, the proposal
   pages and `docs/METHODOLOGY.md`.

**What counts as an error**

- A figure in a sentence that does not follow from the figures it talks about on the same page. Work out every sum,
  share, difference, percentage, "about X a year", "twice as much" and "the most" yourself.
- Two places that give different values for the same thing (same years, same terms).
- A sentence that the page's own table contradicts: a wrong sign, the wrong group named as the one that pays most, a
  "first full year" that is not the first.
- A statement on a law, a bill, a date or a published estimate that is wrong or out of date on January 1, 2027. Show
  it with a source that you opened, its address and the words in it.
- A reason that does not explain what it claims to explain.
- A sentence that an educated reader who has not seen the code cannot understand. At most five of these in a reading,
  the worst ones.

**What does not count**: a last digit that differs by rounding, taste in wording, ideas for new features, the lines
that the page `changes` quotes as wrong (that is their purpose), two figures that the page itself says are on
different years or terms, and the blind tests.

**Before you report a finding, try to refute it.** Read the whole page again and look in `_shared_lines.txt`, in
`methods.txt` and in `docs/METHODOLOGY.md` for the sentence that explains it. Most first impressions fall away there.
Drop a finding that you cannot prove with figures, a quote or an opened source.

**The report**, as text: at most 15 findings for each reading, the most serious first. For each one the page, the exact
quote, what is wrong, the proof (the figures, the other quote with its page, or the source), and what it should say.
Then at most five doubts for each reading in one line each. Then one line on which files you read from start to end.
