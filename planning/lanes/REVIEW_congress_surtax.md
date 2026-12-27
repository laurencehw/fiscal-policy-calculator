# Lane REVIEW-congress-surtax: a 10-point surtax above $1 million, and capital gains inside a surtax

*Registered on December 27, 2026, against `claude/crs-cross-check` @ `f6f55f97`, in this lane's first
commit, before any score below was computed on the new method. The comparison figures of section 6 are
registered in the second commit, the first scores go in a third, and outside scores of the bill are
opened only after that. The outcome is appended at the end.*

## 1. What this is for

The Democrats who take over both chambers in January 2027 are likely to bring back the **Millionaires
Surtax Act** ([S. 4306](https://www.govinfo.gov/content/pkg/BILLS-119s4306is/xml/BILLS-119s4306is.xml)
and H.R. 8294, Van Hollen and Beyer, introduced on April 15, 2026). It would be the first of six new
pages on proposals the new Congress may debate.

The bill adds a 10% tax on adjusted gross income (AGI) above $2 million for a married couple filing
together and above $1 million for everyone else, in tax years that begin after December 31, 2026. AGI is
reduced by investment interest. The two amounts are fixed in dollars, with no adjustment for inflation.
Wages, business profits, capital gains and dividends all count. Estates and trusts are covered above $1
million. Credits do not reduce the tax.

The calculator has three pages with a surtax of this kind and could price this one today. Reading its
method for the new page turned up three faults. The first is large at this height.

## 2. What is wrong today

**2.1 Capital gains inside a surtax respond like wages.** People choose when to sell. The capital gains
pages therefore use a strong response: at a tax rate of 22%, sales fall by 0.72% for each 1% rise in the
rate, and by more in the first year. A surtax on all income raises the tax on the same sales by the same
points, but its pages apply the response for wages to the whole amount. About a quarter of the amount is
taken off, whatever part of it is gains. On the gains pages, 5 more points at the top would lose most of
what they raise.

| Page | Ten years today, $B | Share taken off |
|---|--:|--:|
| 5 points on taxable income above $1 million (`millionaire-surtax-5pp`) | −820.4 | 22.6% |
| 3 points on AGI above $2 million (`ultra-millionaire-surtax-3pp`) | −435.8 | 21.2% |
| 2 points on wages and investment income above $400,000 (`medicare-surcharge-2pp`) | −505.6 | 24.0% |

Minus reduces the deficit. In the IRS figures for 2023, long-term gains and dividends are about 30% of
the income of people above $1 million or $2 million.

**2.2 Published thresholds rise with incomes.** Six of CBO's surtax options are scored here. CBO says
that their thresholds rise with inflation, and two others follow the standard deduction and a tax
bracket. The calculator reads each amount in 2023 dollars and lets it rise with total income, which grows
faster than prices. The thresholds are too high, so too little income is taxed.

**2.3 A threshold that does not rise with incomes is compared with the wrong growth.** The engine
divides it by the growth of the country's total income. Part of that growth is more people. What
matters is income per return.

The first fault makes surtaxes raise too much, and the second too little. They partly cancel in the four
option checks of this kind, whose thresholds are low.

## 3. The method, fixed now

These rules hold for every income tax change whose base includes capital gains, on every page, in every
comparison and in Ask. Changes to ordinary rates are not touched.

1. **What it taxes** stays as it is: income above the threshold, by filing status, from the IRS tables
   for 2023, growing with CBO's projection of AGI (or of taxable income, for the two pages stated on it).
2. **The response of other income** stays as it is (an elasticity of 0.25 and the weight that the page's
   own incomes imply), but applies only to the part of income that is not long-term gains or qualified
   dividends.
3. **The response of gains and dividends** is the one of the capital gains pages, unchanged: the same
   0.72, the same first-year 1.20 on sales, the same growth of gains, the same effect of unsold gains on
   later sales. It applies to all gains of the people above the threshold, because each of their sales is
   taxed at the higher rate as long as their income stays above it. The loss is the sales that no longer
   happen, times today's rate plus the surtax.
4. **Gains by filing status.** The IRS table on gains has no filing status. Each income class's gains are
   shared by the AGI of each status in the class.
5. **A surtax with steps.** People above the highest step respond to the whole added rate, not to each
   step by itself.
6. **Thresholds follow the source's own words**: fixed in dollars, rising with prices (CBO's path for the
   chained consumer price index, from the first year of the policy), or the sum of CBO's own standard
   deduction, personal exemptions and bracket for each year. The three pages made for the calculator keep
   the site's rule for a typed amount, which is 2023 dollars that rise with incomes.
7. **Growth of income per return.** For thresholds in rule 6, total AGI growth is divided by the growth
   in CBO's number of returns. Statutory brackets for ordinary rates have the same fault. They belong to
   item 5 of the [roadmap](../ROADMAP.md), because that would move other pages and comparisons.

Nothing in this list comes from a score of a surtax. Every response and every income path is already in
the repository, with its source. Rule 3 is what the gains pages do.

## 4. What I knew when I wrote this

- The gaps of the seven existing comparisons of this kind. The four option checks are 7.0% and 8.5%
  under, and 2.5% and 7.9% over. The three surtaxes of CBO's December 2026 volume, run again on AGI after
  the blind test, are 2.9% and 7.6% under and 11.0% over. The highest threshold, $300,000 and $600,000,
  is the one that is over, which is what fault 2.1 would do.
- One score of the same design for older years. The Tax Policy Center's table T19-0037 (September 23,
  2019) puts a 10% surtax above $2 million for couples and $1 million for others at $633.9 billion for
  2019 to 2029. It has been in this repository's notes since September. No projection in the repository
  covers those years, so it is not compared. It is well below what today's method would give, which is a
  reason to think that fault 2.1 is real. It did not set any number in section 3.
- A headline from Bloomberg Government, without a date, that a "millionaire tax" would raise about $400
  billion. I have not opened the article and do not know which design it means.
- From memory, that the Joint Committee on Taxation put the surcharge in the House's 2021 Build Back
  Better bill at about $228 billion.
- I have not opened the Yale Budget Lab's score of S. 4306, or any other score of it.

## 5. The new page

Preset `millionaires-surtax-act`, label "Millionaires Surtax Act", 10 points on AGI, thresholds fixed at
$2 million and $1 million, starting on January 1, 2027. Its status is "proposed", with S. 4306 and
H.R. 8294 of the 119th Congress.

Left out, and said on the page or in the method: estates and trusts, which would add a little; the
deduction for investment interest, which would take a little off; and sales brought forward into 2026 to
avoid the tax. Like every income tax page, it counts a whole tax year in the fiscal year of the same
number, so its first year is too large (item 1 of the roadmap).

## 6. A new comparison at the top

None of the option checks has a threshold above $218,000. The page needs a test where its own threshold
is. The House passed a surtax of 5% on income above $10 million and 3% more above $25 million in
November 2021 (H.R. 5376, section 138203), and the Joint Committee on Taxation published its estimate for
2022 to 2031 (JCX-46-21). It becomes an option check, `jct2021_bbba_high_income_surcharge`. It is
registered with its document in the second commit and first scored in the third. It stays whatever its
gap is.

It runs on CBO's May 2022 projection, the nearest one in the repository, with thresholds fixed in
dollars. It is a hard test: another law, a projection made soon after the estimate, and two steps far up
in the last class of the IRS table.

## 7. What I expect

Worked out by hand from the IRS totals, CBO's projections and the formulas, without running the new
code. $B over ten years; minus reduces the deficit.

| Page or comparison | Published | Today | Expected |
|---|--:|--:|--:|
| `millionaire-surtax-5pp` | | −820.4 | −340 to −500 |
| `ultra-millionaire-surtax-3pp` | | −435.8 | −200 to −310 |
| `medicare-surcharge-2pp` | | −505.6 | −250 to −370 |
| `millionaires-surtax-act`, new, FY2026–2035 (nine years of tax) | | | −700 to −1,100 |
| CBO 2024, 1 point above $20,000 and $40,000 | −1,440.1 | −1,338.9 | −1,230 to −1,420 |
| CBO 2024, 2 points above $100,000 and $200,000 | −1,051.0 | −961.4 | −800 to −1,020 |
| CBO 2022, 1 point above the standard deduction | −1,329.1 | −1,362.4 | −1,230 to −1,420 |
| CBO 2022, 2 points above the fourth bracket | −773.8 | −835.3 | −620 to −850 |
| CBO 2026, 2 points above $20,000 and $40,000 | −3,157.7 | −3,066.9 | −2,750 to −3,150 |
| CBO 2026, 2 points above $100,000 and $200,000 | −1,191.2 | −1,101.0 | −900 to −1,200 |
| CBO 2026, 2 points above $300,000 and $600,000 | −455.4 | −505.6 | −340 to −500 |
| Joint Committee 2021, 5% above $10 million and 3% more above $25 million | about −228 | | −60 to −200 |

- **The average of this kind of check will probably get worse.** I expect 5% to 12% for the four rows of
  today, against 6.5%, and more with the new one. The limit for the kind is 7%. If the average passes it,
  only the owner can raise it, and the pull request waits for that. A result that got worse is not a
  reason to take back a rule in section 3.
- **Other things that move**: packages that hold one of the three pages, their measured overlaps, the
  error range shown for surtaxes, and Ask's answers on surtaxes. Nothing else should.
- **A reason to stop**: any page or comparison outside this list moves.

## 8. Order of work

1. This plan.
2. The 2021 surcharge, registered with its document and its amount.
3. The method, the tests and the first scores.
4. The new page, with its score written into this plan. Then the outside scores of S. 4306 are opened and
   set beside it, and the page says what they are.
5. The correction for the three live pages in the corrections log, their texts, the reasons on the
   Changes page, the documents, and the export.

## 9. Corrections and details, written on December 27, 2026, before any score

I opened the documents of the 2021 surcharge and read the code that the method changes. Nothing below
comes from a score on the new method, because none has been computed.

**The 2021 surcharge (section 6).**

- It is section 138206 of the House bill. Section 138203, named above, is the wider net investment income
  tax ([EY's summary of the bill](https://taxnews.ey.com/news/2021-2160-tax-proposals-in-house-passed-build-back-better-act-would-affect-higher-income-individuals-trusts-and-estates)).
- The Joint Committee's figure is $227.771 billion for fiscal years 2022 to 2031
  ([JCX-46-21](https://www.jct.gov/publications/2021/jcx-46-21/), November 19, 2021, Subtitle H, Part 2,
  item 3, "Surcharge on high income individuals, estates, and trusts"). By year, in millions: 40,035;
  −18,667; 22,215; 23,436; 24,332; 24,223; 25,465; 27,540; 28,779; 30,413. It is estimated on top of the
  wider net investment income tax, which the same table lists first.
- Estates and trusts pay it from $200,000 and $500,000. The calculator reads individual returns only, so
  the published figure covers more. The row says that the two do not cover exactly the same policy.
- It taxes AGI less the deduction for investment interest, as S. 4306 does. Married people who file
  separately pay from $5 million and $12.5 million.
- None of the descriptions I opened says that the amounts rise with prices, and the text of the bill could
  not be opened. They are taken as fixed in dollars, and the row's note says so.
- The repository has only corporate receipts from CBO's May 2022 projection, and no projection of AGI. The
  row runs on the February 2024 projection, the oldest one with AGI (2021 to 2034), for fiscal years 2022
  to 2031. The law in it is the one before the 2025 act.
- The first two years of the Joint Committee's figure show sales brought forward into 2021: more tax in
  2022 and less in 2023. The calculator's method for gains counts the sales missing after a tax rise and
  not the ones made before it. That is a fault of the capital gains pages too, so it goes to the roadmap
  and is not changed here.

**A large surtax and the response of other income (rule 2).** The engine's formula is made for small
changes. It counts today's rate on the income that people no longer report and leaves out the surtax on
it. For 1 or 2 points the difference is small: the amount taken off should be 5% to 8% larger. For 10
points it should be 35% larger. For a surtax the loss is now worked out in full: people report less
because they keep less of the next dollar, with the same elasticity of 0.25, and each dollar no longer
reported loses today's rate plus the surtax. Rule 3 already does this for gains. On the new page it takes
about $80 billion more off the ten-year amount. The ranges of section 7 stay as they are.

**Definitions, fixed before the code.**

- *Gains* are the long-term gains and qualified dividends that the IRS table shows at 0%, 15% and 20%, as
  on the capital gains pages. Gains taxed at 25% and 28% stay out, as there.
- *People above the threshold*: an income class that the threshold cuts is split by people and by dollars,
  as everywhere since [REVIEW_income_class_split](REVIEW_income_class_split.md). The gains of a class are
  shared among the filing statuses by their income in the class, and then between people below and above
  the threshold in proportion to income.
- *The share of gains* that rule 2 takes out is the gains of the people above the threshold divided by all
  of their income, not only the income above the threshold. Both responses are about all the income of
  these people.
- All of this is read at each year's threshold, in 2023 dollars.
- Below $20,000 the IRS table on gains has narrower classes than the table on income. Each goes to the
  income class that contains its midpoint.
- A policy whose elasticity is set to zero has no response at all, so its gains do not respond either.
- A cut works the same way with the opposite sign.
- The first year of the surtax is the year in which people bring sales forward, as on the capital gains
  pages. If a tax phases in, the response phases in with it.

## 10. First scores, December 27, 2026

One run on the method of sections 3 and 9. $B over the ten years of each published figure or page; minus
reduces the deficit. No outside score of S. 4306 has been opened.

| Page or comparison | Published | Before | Now | Expected | Gap before | Gap now |
|---|--:|--:|--:|--:|--:|--:|
| `millionaire-surtax-5pp` | | −820.4 | −394.1 | −340 to −500 | | |
| `ultra-millionaire-surtax-3pp` | | −435.8 | −231.3 | −200 to −310 | | |
| `medicare-surcharge-2pp` | | −505.6 | −323.4 | −250 to −370 | | |
| `millionaires-surtax-act`, new | | | −749.7 | −700 to −1,100 | | |
| CBO 2024, 1 point above $20,000 and $40,000 | −1,440.1 | −1,338.9 | −1,281.3 | −1,230 to −1,420 | 7.0% | 11.0% |
| CBO 2024, 2 points above $100,000 and $200,000 | −1,051.0 | −961.4 | −839.0 | −800 to −1,020 | 8.5% | 20.2% |
| CBO 2022, 1 point above the standard deduction | −1,329.1 | −1,362.4 | −1,303.7 | −1,230 to −1,420 | 2.5% | 1.9% |
| CBO 2022, 2 points above the fourth bracket | −773.8 | −835.3 | −669.7 | −620 to −850 | 7.9% | 13.5% |
| Joint Committee 2021, two steps from $10 million | −227.8 | (−384.2) | −126.2 | −60 to −200 | 68.7% | 44.6% |
| CBO 2026, 2 points above $20,000 and $40,000 | −3,157.7 | −3,066.9 | −3,027.4 | −2,750 to −3,150 | 2.9% | 4.1% |
| CBO 2026, 2 points above $100,000 and $200,000 | −1,191.2 | −1,101.0 | −1,085.7 | −900 to −1,200 | 7.6% | 8.9% |
| CBO 2026, 2 points above $300,000 and $600,000 | −455.4 | −505.6 | −434.3 | −340 to −500 | 11.0% | 4.6% |

Every result is inside the range written down before. The 2021 surcharge had no score before this lane.
The figure in brackets is what the older code gives for it, step by step.

- **The option checks of this kind get worse**: 11.7% on the four rows of before, against 6.5%, and 18.2%
  with the 2021 surcharge. The limit is 7%, so the owner has to decide about it. On the older code the
  five rows would average 18.9%.
- **Where the thresholds of the pages are, it gets better.** At $10 million the gap falls from 69% over to
  45% under, and at $300,000 and $600,000 from 11.0% over to 4.6% under.
- **Every row is now under its published figure.** The two faults had hidden something else: the
  response of wages at middle incomes. In CBO's option of 2 points above $100,000 and $200,000, the last
  year, 2034, raises $133.9 billion. The calculator taxes $160.2 billion in that year before any response,
  takes off $24.0 billion for gains and $32.1 billion for other income, and is left with $104.1 billion.
  The response of wages is the one of every ordinary-rate page. It is not changed here, and it goes to
  the roadmap as a lane of its own.
- **What the 2021 gap is made of.** Two things in the published figure are missing here: estates and
  trusts from $200,000, and the tax on sales brought forward into 2021. The published first two years add
  up to $21 billion, and the calculator's to about zero. The rest is the response, which takes 76% of the
  calculator's amount. The Joint Committee does not print its own.

The new page by year, fiscal 2027 to 2035: −3.8, −80.6, −83.9, −87.2, −90.3, −94.3, −98.5, −103.1, −107.9.
It taxes $2,062.0 billion before any response. Gains and dividends lose $885.0 billion and other income
$427.2 billion. The first year is close to zero because of the sales missing after they were brought
forward into 2026. The tax paid on those sales in 2026 would add about $50 billion and is not counted.

## 11. What others say, opened after section 10

Opened on December 27, 2026, after the scores of section 10 were committed (`1f8e8c09`).

- **The Budget Lab at Yale**, May 5, 2025: 10 points on AGI above $1 million, or $2 million on a joint
  return, from 2026, with thresholds that rise with prices. It raises "$1.5 trillion over the next ten
  years" ([page](https://budgetlab.yale.edu/research/budgetary-and-distributional-analysis-progressive-agi-surtax),
  [analysis](https://budgetlab.yale.edu/sites/default/files/2025-04/TBL-WhyNot-AGISurtax-20250505.pdf)).
  The sponsors of S. 4306 quote it
  ([April 15, 2026](https://www.vanhollen.senate.gov/news/press-releases/van-hollen-beyer-renew-push-for-millionaires-surtax-to-invest-in-working-families)).
- **The Tax Policy Center**, October 2019: about $635 billion over ten years for the bill of that year,
  with the same rate and thresholds
  ([sponsors, November 7, 2019](https://www.vanhollen.senate.gov/news/press-releases/van-hollen-beyer-introduce-new-millionaires-surtax-to-invest-in-working-families)).
  It is on the incomes of the time, so it is not a figure to compare with.
- I found no estimate by the Joint Committee on Taxation or CBO.

**The Budget Lab's figure is twice the calculator's.** Its design is not quite the bill's: it starts a year
earlier and its thresholds move. On that design the calculator says −$781.6 billion, 48% under. I then
looked for the reason, with the calculator's tax base and the Budget Lab's published assumptions:

| Ten years, 2026 to 2035, $B | Tax before any response | Lost on gains | Lost on other income | Score |
|---|--:|--:|--:|--:|
| The calculator | 2,141.1 | 922.0 | 437.6 | −781.6 |
| No response of other income | 2,141.1 | 922.0 | 0 | −1,219.1 |
| And the Budget Lab's response of gains | 2,141.1 | 613 to 720 | 0 | −1,422 to −1,528 |

The Budget Lab uses a total elasticity of −0.62 for gains
([page](https://budgetlab.yale.edu/research/behavioral-responses-capital-gains-realizations)). It does not
say which formula it puts that in, so the last line is a range over three common ones. Its published
modules let no business or other income respond to the marginal rate
([modules, April 2024](https://budgetlab.yale.edu/sites/default/files/2024-04/behavior_modules.knit_.pdf)),
and the analysis of the surtax names only gains. **So the two agree on who is taxed and on how much. The gap
is the response.**

Nothing is changed for this. The response of gains is the one of the capital gains pages, from the
Treasury study they cite, and the Joint Committee's own is close to it. The response of other income is
the one of every page that changes a rate. The page says all of this in a sentence, and the Budget Lab's
figure goes in as a comparison of the real-policy kind, on its own design: 48% apart. The average of that
kind goes from 25.3% over 55 to 25.7% over 56.

**What this points to: the response of other income.** Looking for what the Joint Committee assumes, I
found three documents that belong in the next plan, not in this one:

- Its description of its individual tax model works through an example, 1 point on every ordinary rate:
  $58.1 billion for tax year 2015 before any response, and $689.3 billion over 2015 to 2024 in the final
  estimate, which has a response in it ([JCX-75-15, pages 41 and
  42](https://jct.gov/getattachment/0308b4da-ff48-4e9e-92f6-3592eb6a45ac/x-75-15-4776.pdf)). The page that
  gives the response is past the part of the document I could read. CBO prints the same estimate by year:
  39, 59, 62, 65, 68, 72, 75, 79, 83, 87 ([2014 option](https://www.cbo.gov/budget-options/2014/49572)).
  Worked back from the path of those years, tax year 2015 comes to about $57 billion, so the response takes
  1% to 3%. **The calculator takes 8.6% for the same change.**
- Its study of the elasticity of taxable income says that conventional estimates hold labor supply fixed
  (page 20), finds 0.00 to 0.06 where the 15% bracket ended (page 18), and calls zero wrong for high incomes
  (page 21). It does not say which number the staff uses
  ([JCX-2-17](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf)).
- A 2026 paper by three of its economists puts the response of ordinary income in the top bracket at 0.38
  to 0.68 in their model, which lets people work less
  ([Moore, Pecoraro and Splinter](https://www.law.nyu.edu/sites/default/files/2026-09/Are-Laffer-Curves-Flat.pdf), table 3).

So 0.25 looks too strong for most people and not for the top. That is a lane of its own, because it moves
every page that changes a rate.

**Why it is not added here.** I looked at where the ordinary-rate comparisons stand before deciding. Of the
nine CBO options that raise ordinary rates, six are above the published figure today, by 5% to 25%, and
the other three are within 1%. A weaker response alone would push all of them up. Another fault pushes
them the same way: the calculator books a whole tax year in the fiscal year of the same number, and CBO's
path above has about two thirds of it arriving in that year. The two faults have been hiding each other,
as the two in section 2 did. They belong in one plan, which is the first lane on the roadmap.

## 12. Corrections to section 11

Written on December 27, 2026, after the page, the comparison and its gap note were drafted and before the
pull request. Section 11 stays as it was.

1. **The last line of its table is wrong.** It came from scaling the calculator's loss on gains by the ratio
   of two falls. For the first year I took the fall that the timing response of 1.20 gives alone, 42%. The
   calculator adds 1.20 to the lasting 0.72 for gains a person can time, so its first-year fall is 57%. The
   scaling also kept the calculator's stock of unsold gains, which belongs to its own response. With each
   formula put into the calculator in place of its own, the same three give −1,413 to −1,516, and not
   −1,422 to −1,528.
2. **The formula is published, so no range is needed.** The Budget Lab's public code has a module for the
   elasticity its analysis names
   ([`src/behavior/kg/62.R`](https://github.com/Budget-Lab-Yale/Tax-Simulator/blob/main/src/behavior/kg/62.R),
   read on December 27, 2026). Long-term gains change by exp(−0.62 / 0.238 × the change in their rate), by
   the same share in every year, and nothing else responds. The analysis of May 2025 does not say that it
   ran this module. With it in place of the calculator's own response:

   | Ten years, 2026 to 2035, $B | Tax before any response | Lost on gains | Lost on other income | Score |
   |---|--:|--:|--:|--:|
   | The calculator | 2,141.1 | 922.0 | 437.6 | −781.6 |
   | No response of other income | 2,141.1 | 922.0 | 0 | −1,219.1 |
   | And the Budget Lab's module for gains | 2,141.1 | 691.0 | 0 | −1,450.2 |

   That is 3% below the published figure, which is rounded to a tenth of a trillion. The page, the
   comparison and the gap note give this one number.
3. **"The two agree on who is taxed and on how much" is an inference.** The Budget Lab does not print what
   the tax raises before anybody responds. What the table shows is that the calculator's incomes with the
   Budget Lab's response give the Budget Lab's total.
4. **The study behind the response of gains is not Treasury's.** It is an article by Dowd, McClelland and
   Muthitacharoen in the National Tax Journal (2015). Treasury uses an elasticity of the same size.

## 13. The page, its comparison and Build

Built on December 27, 2026, on the method of sections 3 and 9. No score of section 10 changed.

- **The page** is `millionaires-surtax-act`. It gives −$749.7 billion over fiscal 2026 to 2035, the tax
  before any response, and what gains and other income each lose. With economic feedback it is −$846.4
  billion. It names what it leaves out: estates and trusts, the deduction for investment interest, the tax
  on sales brought forward into 2026, and the part of a year's tax that arrives in the next fiscal year.
- **No error range.** The five option checks on surtaxes test changes of up to 5 points, and this one is 10.
- **"Who pays"** is for 2027, the first year of the tax. The thresholds are divided by the growth of
  income per return, to about $816,000 and $1,632,000 in the household file's incomes of 2023. About 0.3% of
  returns pay, all of them in the top fifth.
- **The comparison** `yale2025_agi_surtax_10pp` runs the Budget Lab's own design and is a real-policy
  check, 47.9% under. The page itself is 50.0% under the same figure, and it gives both gaps.
- **Build** takes the page at its published $1.5 trillion, as it does every page that has a published
  figure. Three starting packages pick it and grow by $1,254 billion, $620 billion and $1,351 billion. The
  39.6% top rate leaves two of them, because it overlaps with the surtax. Whoever builds a package sees
  the calculator's own total beside the published one.
- **The three pages made for the calculator** keep the rule for a typed amount: 2023 dollars that rise
  with incomes.

## 14. Outcome

Written before the pull request. $B over ten years.

- **Every result landed inside its range from section 7**, on the first run, and none was changed after it.
  The three live pages went from −820.4 to −394.1, from −435.8 to −231.3 and from −505.6 to −323.4, and the
  new page gives −749.7.
- **The option checks on surtaxes got worse, as section 7 expected.** The four rows of before go from 6.5%
  to 11.7% on average, and with the 2021 surcharge the five average 18.2%. The older code would give 18.9%
  on the same five. All option checks together go from 11.5% over 44 to 12.7% over 45.
- **The limit for this kind of check goes from 7% to 23%.** The owner decided it on December 27, 2026, on a
  choice between that and leaving the branch until the response of wages is fixed. By the rule in
  `docs/VALIDATION.md` it is a quarter above the average, rounded up. No other limit moves.
- **The new page is 50.0% under the Budget Lab at Yale's figure, 47.9% on its years.** With the response in
  the Budget Lab's public code in place of the calculator's, the gap is 3%. So what the two disagree about
  is how much people respond, and I found no evidence that settles it at ten points.
- **What I had wrong on the way.** The first reconciliation with Yale used the timing response of the first
  year alone, left the calculator's stock of unsold gains in place and called the study behind the response
  Treasury's (section 12). The texts that quoted it were never on the site.
- **The error range counted a surtax's first step only.** The 2021 surcharge tests 8 points at the top, so the
  range now reaches surtaxes of up to 8 points, all steps added up, where section 13 says 5. The page of
  S. 4306, at 10, still has none.
- **What the lane found and left.** The response of wages at middle incomes, which every page on ordinary
  rates shares, and the year in which income-tax money arrives. Each hides the other today, so
  `planning/ROADMAP.md` puts them first, together. Estates and trusts, and sales brought forward into the
  year before a surtax starts, are the next two.
- **One text outside the lane changed.** A Classroom exercise said that none of Build's starting packages
  reaches its target. The egalitarian one now does, at list prices, because it carries the Budget Lab's
  figure. The exercise says so.
