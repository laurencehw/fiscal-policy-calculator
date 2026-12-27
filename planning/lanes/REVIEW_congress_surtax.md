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
