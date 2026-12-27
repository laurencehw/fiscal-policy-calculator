# An end to permanent bonus depreciation

Written on 27 December 2026, before any score of the new page. This is the fifth
of the six proposals in `planning/ROADMAP.md` that the new Congress may debate.

## 1. What is missing

**No page has this proposal.** The 2025 law made "bonus depreciation" permanent: a
business may deduct the whole price of new equipment and software in the year it
starts to use them. Under the 2017 law the share had fallen to 40% in 2025, was
20% for 2026 and would have been zero from 2027. Rep. Neal, who will chair the
Ways and Means Committee, says the 100% write-off should be rescinded and used
"sparingly", and that the committee's staff is working on it
([EY, December 14, 2026](https://taxnews.ey.com/news/2026-2644-this-week-in-tax-policy-for-december-14)).

**The calculator has no model of depreciation.** The only trace is
`CorporateTaxPolicy.extend_bonus_depreciation`, a flat $28.0 billion a year
without a source, which no page has used since 12 December
(`REVIEW_corporate_15_bonus_depreciation.md`). It is not used here either.

## 2. The proposal

I found no bill with this in it, so the design is the calculator's, and the page
says so. **The write-off ends for property placed in service after December 31,
2026.** That is the date in the 2017 law's own schedule. Everything else stays as
it is today: the tax lives, the faster schedules (MACRS), the write-off for small
businesses (section 179), research costs, and the separate write-off for
factories (section 168(n)). Property from before 2027 keeps its deductions.

If I find a bill or an estimate with another date or another percentage, the
change goes into a dated section here before the page is built.

## 3. What decides the size

A deduction that is taken at once is not taken later. Ending the write-off raises
tax a lot in the first years, and less afterwards, when the slower deductions of
the years before come in. Over ten years the revenue is close to the tax on what
is still to be deducted when the tenth year ends. Four things decide it.

1. **How much businesses invest in property that qualifies.**
2. **How fast it could be deducted otherwise.**
3. **How much of the write-off businesses claim.** In the Treasury's tax data it was
   about 70% for corporations in 2011 to 2014, about 60% for S corporations and 33 to
   40% for individuals ([Kitchen and Knittel
   2016](https://home.treasury.gov/system/files/131/wp-110.pdf)).
4. **How much tax a dollar of deductions saves, and when.** A company in a loss saves
   nothing in that year. It carries the loss to later years, and may never use it.

The first two are in files that CBO publishes. The last two are where models
differ. CBO's model of investment takes the claimed share from the paper above and
applies the full tax rate to it. The Budget Lab at Yale lets only 40% of the deductions count at
once, and [writes](https://budgetlab.yale.edu/research/budget-labs-model-tax-depreciation)
that it chose the share so that its results match JCT's estimates. That makes the
40% a result of JCT's scores and no evidence of its own, so I do not use it.

**What I use for the fourth is JCT's list of tax expenditures.** It says how much
less tax corporations and individuals owe in each year because equipment is
deducted faster than by the slow, straight-line "alternative" system. It is an
amount about today's law, like the ones under the pages on other tax breaks, and
no score of this proposal
([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/), Table 1, page 26;
billions):

| Depreciation of equipment in excess of the alternative system | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|--:|--:|--:|--:|--:|
| Corporations | 38.3 | 38.5 | 37.3 | 35.5 | 33.6 |
| Individuals, with S corporations and partnerships | 27.2 | 26.9 | 26.0 | 24.5 | 23.1 |

A footnote says that the line "includes bonus depreciation and general acceleration
under MACRS". JCT also lists how such an amount differs from a revenue estimate
(pages 15 and 16): it counts tax owed and not when it is paid, and it does not
follow deductions that are carried to other years. The method adds both.

## 4. The method

New module `fiscal_model/bonus_depreciation.py`.

**Investment.** Business investment by type of asset in current dollars, 1990 to
the third quarter of 2025, as the Bureau of Economic Analysis reports it. The copy
is in CBO's [business investment model](https://github.com/US-CBO/business-investment-model)
(commit `6cb4cea6`). After 2025 every type grows with CBO's projection of business
investment in current dollars, in the edition the site runs on.

**Who owns it, and which rules apply.** CBO's [CapTax
model](https://github.com/US-CBO/captax) (commit `3b31d2b7`, February 2026, with the
2025 law) has 85 types of assets in 74 industries. For each pair it gives the stock,
how fast it wears out, the parts owned by corporations, by pass-through businesses
and by nonprofits, the tax life, the schedule, the part written off under section 179
and the part of the rest that qualifies for the immediate write-off. I group the
pairs by type, life and schedule. Within a type, each industry counts by its stock
times the rate at which the asset wears out. (`CBO_GITHUB_SURVEY_tax.md` calls these
stocks "investment flows". CBO's own documentation says net stocks at current cost.)

I count all equipment, prepackaged and custom software, films and television programs,
and the structures that qualify for the write-off. Equipment of regulated utilities does
not qualify, so the proposal does not touch it. It enters only the comparison with the
alternative system. Research, software that a company writes for itself, and the
drilling costs of oil and gas wells have rules of their own and stay out.

**The schedules.** Three, all with half a year of deductions in the first year:

- the write-off: the whole price at once;
- MACRS: the declining-balance schedule of the asset's tax life, as section 168 has it;
- the alternative system: equal amounts over the asset's longer life. The lives are
  those of IRS Publication 946, by type of asset as in the table of the open-source
  [Business-Taxation model](https://github.com/PSLmodels/Business-Taxation) (commit
  `b9f07b3a`).

**The share claimed** is CBO's, 0.80 × 0.772 = 0.6176 of the property that qualifies
(`Create_Tax_Data.prg`, from the paper above). It is the same in every year. The rest
is deducted by MACRS with or without the proposal.

**The write-off in past years** follows the law of each year: 30% and 50% from
September 2001 to 2004, none until 2007, 50% from 2008, 100% from September 9, 2010
to 2011, 50% to September 27, 2017, 100% to 2022, 80% in 2023, 60% in 2024, 40% to
January 19, 2025 and 100% since. A year with two rates gets the average by days.

**The tax on a dollar of deductions.** For corporations and for everybody else
separately, it is JCT's amount for the five years 2026 to 2030 divided by the
module's own deductions in excess of the alternative system for the same years and
the same owners. A fiscal year takes three quarters of its own tax year and one
quarter of the one before. The result is a rate, which I can hold against the 21%
that corporations pay.

**Companies in a loss.** A share of the change in deductions belongs to companies
that have no income to set it against. I take the IRS's figures for all corporations
in 2021: deficits of $782.5 billion beside net income of $4,855.4 billion, which is
16.1% ([Publication 16](https://www.irs.gov/pub/irs-prior/p16--2025.pdf), Table 1, which
includes S corporations and investment funds).
CBO's model corrects its tax rate in the same way, with the figures for 2005. The
Treasury's take-up rates give nearly the same share by another way: about 80% for
profitable firms and 40 to 50% for firms in a loss ([Tax Notes, October 3,
2022](https://taxpolicycenter.org/sites/default/files/publication/164663/business_uptake_of_investment_expensing.pdf)),
with 70% for all corporations, make 18%. This share of the change counts only as the
losses are used: about 45% of it within ten years, in the yearly steps of the Budget
Lab's [public file](https://github.com/Budget-Lab-Yale/Cost-Recovery-Simulator) (commit
`29fc2291`), which its documentation takes from studies of tax returns. ([Cooper and
Knittel 2006](https://ideas.repec.org/a/ntj/journl/v59y2006i3p651-63.html) found 50 to 60%
with the refunds for earlier years that the law then allowed, and 25 to 30% never
used.)

**When the tax is paid.** Three quarters of a tax year's change arrive in the fiscal
year with the same number and one quarter in the next, for corporations as on the
corporate pages, and for owners of other businesses too, because they pay estimated
tax in the same kind of quarterly steps.

**No response in the score.** Total investment stays as CBO projects it, which is
also JCT's convention. The view with economic feedback has to show what the proposal
does to investment, because that is what the write-off is for. I will use the channel
that the corporate pages have (`supply_channel.py`), with the change in the tax cost
of capital worked out from the same schedules, and set out the formula in a dated
section here before I run it.

## 5. What I already know from outside

- JCT's score of the 2025 law's own provision: a cost of $362.65 billion over fiscal
  years 2025 to 2034 (`pl119_21_full_expensing`). I know the total only.
- CBO's earlier estimates of a permanent write-off, $272.9 billion (2023) and $378.5
  billion (2024, before $91 billion of interest), in `crs_r48286_table1.csv`.
- **A sum of my own, made before this plan.** With CBO's claimed share and the full tax
  rates, the 2025 law's provision would come to about $820 billion, more than twice
  JCT's figure. So I expected the claimed share and the losses to decide the answer
  before I chose the method. I chose JCT's tax expenditure because it is JCT's own
  statement of what these deductions save today. I had not worked out what it gives.

I have not opened any estimate of an end to bonus depreciation. I know of one, a
letter from JCT that Sen. Warren published on December 2, 2025.

## 6. What I expect

Billions, fiscal years 2026 to 2035 unless it says otherwise. Minus lowers the deficit.

| | Expected |
|---|--:|
| The page: no write-off from 2027 | −650 to −350, about −500 in the middle |
| Its largest year (2027 or 2028) | −150 to −90 |
| Its last year, 2035 | −45 to −15 |
| The same, one year later (from 2028) | −600 to −300 |
| A slower end, 80% in 2027 and 20 points less each year | −500 to −250 |
| The tax on a dollar of corporate deductions | 8 to 21 cents |
| The same for owners of other businesses | 15 to 45 cents |

The second rate can come out above any tax rate that these owners pay. CBO's shares
give pass-through businesses about a fifth of the equipment, and in the Treasury's tax
data they had a third of the write-off. The rate then carries that difference. It does
not change the score much, because the amount for each group is JCT's.

A write-off of X% in place of none scores (100 − X)% of the page's figure, because
nothing in the method depends on the level.

**Checks, with what I expect:**

1. The 2025 law's own provision with the same code, fiscal years 2025 to 2034: +330 to
   +600, beside JCT's +362.65. I open JCT's yearly amounts only after this is written
   down.
2. The yearly path of JCT's tax expenditure, 2026 to 2030, once the five-year sum is
   matched: within 12% in every year.
3. Investment that qualifies in 2014, beside the $1,293.4 billion in the Treasury's tax
   data, and the write-off claimed in 2011, beside its $548.4 billion: within 15%.
4. The same page with CBO's claimed share and full tax rates, and nothing for losses:
   −900 to −650. This one is not used on the page. It shows how much hangs on the choice
   in section 3.
5. The page without the rule for companies in a loss: 8% to 14% larger.

No other page and no comparison moves. The page may get a real-policy comparison, if a
document prints a figure for a proposal like this one.

## 7. What stays out

- **Improvements inside commercial buildings.** They get the same write-off, but CBO's
  table by type has them under buildings with a life of 39 years. JCT's report does not
  say where it counts them. Its line for buildings other than rental housing comes to
  $93.8 billion over five years, far more than the ordinary rules for buildings can
  explain, so they are probably there, together with the new write-off for factories. I
  can't tell the two apart. The page's figure is too small by the improvements' part.
- Landlords' appliances and mobile structures, which are small.
- Purchases moved into 2026 to get the write-off before it ends.
- More use of the small-business write-off once the other one is gone. In the Treasury's
  data it took 5 to 7% of the investment in every year from 2003 to 2014, whatever the
  other rate was.
- Used property, where the buyer's deduction stands against the seller's gain.
- The corporate minimum tax, which already allows these deductions.
- The states, some of which follow the federal rule.

## 8. Outside scores

They are looked for after the calculator's own figures are written down here and
committed. A published figure becomes the page's comparison only if a document prints it
for this proposal or for one with the same terms. The comparison would be a real-policy
check: the amount is worked out from investment, tax lives, tax data and JCT's estimate
of what today's rule saves.

## 9. Details fixed before the first score (December 27, 2026)

I read CBO's files cell by cell before writing the script that builds the data. The
points below make section 4 more exact. Still no score has been computed and no
outside estimate opened.

**The longer lives follow the industry too.** Section 4 took one life under the
alternative system for each type of asset. CBO's table of the shorter lives is built on
the IRS's classes of business property instead, and I now take the longer life from the
same class ([Revenue Procedure
87-56](https://bradfordtaxinstitute.com/Endnotes/Rev_Proc_87-56.pdf), printed as Table B-2
of Publication 946):

- Computers, copiers, cars, trucks, aircraft, ships, railroad cars, furniture,
  communication equipment, power lines and a few others have a class of their own. In
  CBO's table they keep their life in every industry, with one or two exceptions such as
  the airlines' aircraft.
- All other equipment has the life of the industry that uses it: 5 years and 9 in trade
  and services, 7 and 10 in the making of machinery, 10 and 16 in refining, 20 and 30 in
  the transmission of power.
- Property without a class has 7 years and 12, as section 168 says.

The script names the class for each of CBO's 95 industries. A test checks that the
class's shorter life is the one in CBO's table, wherever there is a stock.

**Regulated utilities** could use the write-off until the 2017 law shut them out, for
property acquired after September 27, 2017. What they bought before counts as qualifying,
because it has fewer deductions left today.

**Films and television programs** came in with the same law on the same date. Before it
they do not count as qualifying.

**Software, films and television** have the same schedule under both systems. For them
the write-off is the whole difference.

**Section 179** is a line of its own in JCT's list. That part of the investment is in
neither system.

**Losses are not counted twice.** JCT says on page 15 of its report that a tax expenditure
is booked in the year of the purchase even when the buyer has a loss and carries the
deduction to another year, and that a revenue estimate is not. So the tax on a dollar of
deductions in section 4 takes in what companies in a loss buy, at the full rate. The rule
for losses then has to be added, once, for the revenue estimate.

**The tax on a dollar of deductions is worked out once,** on CBO's projection of February
2026, because JCT's amounts are built on it. The page uses that rate on whatever projection
the site runs on.

**Years.** The Bureau's amounts are for calendar years, which I take as tax years. After
2025 a year grows as fast as CBO's figure for the fiscal year of the same number. The
calculation starts with what was bought in 1990. What is left of older property is small.

**What JCT counts as equipment** (added the same day, still before any score). Its list has
one line for rental housing, one for other buildings and one for equipment. I take the last
one as everything that isn't a building. That adds the regulated utilities' power stations,
lines and gas mains, which section 4 had left out, to the comparison with the alternative
system. If JCT means less by the word, the tax on a dollar of deductions comes out too low
here, and so does the page. I will report the page's figure without them as well.

## 10. The first run (December 27, 2026, before any outside estimate was opened)

`fiscal_model/bonus_depreciation.py` on the two tables of `scripts/build_business_investment.py`.
Billions, fiscal years 2026 to 2035 on CBO's February 2026 projection. Minus lowers the deficit.

| | First run | Expected | |
|---|--:|---|---|
| The page: no write-off from 2027 | **−589.2** | −650 to −350 | inside |
| Its largest year (2028) | −129.8 | −150 to −90 | inside |
| Its last year, 2035 | −30.9 | −45 to −15 | inside |
| The same, one year later (from 2028) | −579.7 | −600 to −300 | inside |
| A slower end, 80% in 2027 and 20 points less each year | −562.8 | −500 to −250 | **missed** |
| The tax on a dollar of corporate deductions | 11.9 cents | 8 to 21 | inside |
| The same for owners of other businesses | 49.3 cents | 15 to 45 | **missed** |

The page by fiscal year from 2026: 0.0, −124.2, −129.8, −90.0, −63.4, −47.5, −37.9, −33.8, −31.7,
−30.9. Corporations bring 351.5 of it and other owners 237.7.

I had the slower end wrong by not working it through. Whether the write-off ends in one step or
in five, nearly all of the money arrives before the window closes, because most equipment is
deducted within six years.

The rate for other owners is above any tax rate they pay. Section 6 said why it might be: CBO's
file gives these businesses 17% of the deductions, and the Joint Committee's list gives them 41%
of the saving.

**The checks:**

| | First run | Expected | |
|---|--:|---|---|
| 1. The 2025 law's own provision, 2025 to 2034 (January 2025 projection) | +546.6 | +330 to +600 | inside |
| The Joint Committee's score of it | +362.65 | | 50.7% over |
| 2. The Joint Committee's yearly saving, corporations | +16.4%, +5.1%, −4.0%, −8.6%, −11.1% | within 12% | **missed in 2026** |
| The same, other owners | +13.2%, +4.8%, −1.8%, −7.0%, −11.7% | within 12% | **missed in 2026** |
| 3. Investment that qualifies in 2014, $1,293.4 billion in tax data | $1,378.4 billion, 6.6% over | within 15% | inside |
| The write-off claimed in 2011, $548.4 billion in tax data | $617.8 billion, 12.7% over | within 15% | inside |
| 4. The page at tax rates of 21% and 29.6%, nothing for losses | −858.0 | −900 to −650 | inside |
| 5. The page without the rule for losses | −661.6, 12.3% larger | 8% to 14% | inside |

Without the regulated utilities in the comparison with the alternative system the page is −608.5.

Check 1 is inside a range that I had made wide, and it is the one that matters most: the
calculator puts the cost of the law's own provision half as high again as the Joint Committee
did. The yearly check misses too. The saving falls faster from 2026 to 2030 in the calculator
than in the Joint Committee's list. I will look for the reason before a page is built, and any
change to the method gets its own section here before it is run.

## 11. What I found after the first run, and a change to the method (December 27, 2026)

Written before the second run. I went looking because the first run's check 1 came out half
above the Joint Committee's score. So this section is not blind to that score, and it is the
direction in which I was looking for errors. For that reason I list what the sources confirm as
well as what they contradict. No estimate of an end to the write-off has been opened.

**A correction to section 10.** CBO's file gives other owners 14.4% of the deductions ahead of
the slow system in 2026 to 2030, and not the 17% that it says there.

**The Joint Committee's yearly score of the 2025 provision**
([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/), page 2), opened after the first
run was committed, beside the first run:

| Fiscal year | 2025 | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | Sum |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Joint Committee | 33.5 | 65.1 | 65.2 | 57.5 | 40.8 | 29.0 | 21.6 | 17.8 | 16.3 | 15.9 | 362.7 |
| First run | 63.3 | 92.3 | 97.2 | 76.7 | 55.2 | 41.3 | 33.7 | 30.2 | 28.8 | 28.0 | 546.6 |

After the first year, which the law's date of July 4 explains, the difference is one of level.

**What tax returns say about the amounts.**

- The Joint Committee's staff counted $531.9 billion of write-offs claimed for 2017
  ([JCX-15-21](https://www.jct.gov/publications/2021/jcx-15-21/), Tables 4, 6 and 8). The
  module has $524 billion. **Confirmed.**
- It put the property that qualifies in 2019, with the part under section 179, at $1,516.5
  billion ([JCX-10-23](https://www.jct.gov/publications/2023/jcx-10-23/), Table 6). The module
  has $1,581 billion, 4% more. **Confirmed.**
- Corporations claimed 63.4% of the write-off in 2017, partnerships 24.4%, S corporations 9.2%,
  and sole proprietors and farms 3.0% (JCX-15-21, Table 8). CBO's file gives corporations 85%.
  **Contradicted.** That is why the first run needed an impossible rate of 49 cents on the
  dollar for the other owners.

**What the Joint Committee's other lists say about the value.** I had used one list of tax
expenditures. There are two more, and one of them is about the law before 2025
([JCX-48-24](https://www.jct.gov/publications/2024/jcx-48-24/), page 25, December 2024, on CBO's
projection of February 2024; [JCX-45-25](https://www.jct.gov/publications/2025/jcx-45-25/),
December 2025, on the one of January 2025):

| Equipment in excess of the alternative system | 2024 | 2025 | 2026 | 2027 | 2028 | 2029 |
|---|--:|--:|--:|--:|--:|--:|
| Corporations, old law | 9.8 | −7.2 | −17.1 | −23.4 | −23.0 | |
| Corporations, today's law | | 34.2 | 35.0 | 34.9 | 35.4 | 35.4 |
| Other owners, old law | 5.4 | −5.7 | −12.4 | −19.1 | −19.1 | |
| Other owners, today's law | | 24.3 | 24.5 | 24.1 | 24.4 | 24.3 |

The first run's rates, set on the newest list alone, give −22.7, −30.9 and −20.3 for
corporations under the old law in 2026 to 2028 and −14.4, −20.4 and −13.6 for the others. That
is close enough to say that the calculation holds together, and about 10% too large a step
from the old law to the new one.

**So the difference is not in the write-off's size.** The two older lists differ by $292.4
billion over 2026 to 2028. That is what the 2025 law did to the yearly saving as the Joint
Committee counts it. Its revenue estimate for the same three years is $187.8 billion, 64% of
that. The first run sits near the first figure, less a rule for companies in a loss that takes
off 12%. The Joint Committee says that a revenue estimate moves the effect of losses to the
years in which they are used and that a tax expenditure does not (JCX-56-26, page 16). It gives
no size for this, and I have found none that would explain a third of the amount.

**What changes.**

1. **All three lists set the value, and the write-off gets a value of its own.** For each group
   of owners, two numbers are fitted to the fifteen yearly amounts by least squares: the tax
   saved by a dollar of ordinary faster depreciation, and by a dollar written off at once. Only
   the second enters a score. The lists differ mainly in the write-off, so they say more about
   it than one list can.
2. **Each projection starts from the last year it knew.** On CBO's projection of January 2025
   the purchases of 2025 are those of 2024 with its growth, and not what businesses really
   bought in 2025. The same for February 2024.
3. **Owners divide as on tax returns.** CBO's shares by type of asset are scaled so that
   corporations claim 63.4% of the write-off in 2017. This changes what the two rates mean and
   hardly changes a score.

**What does not change.** The claimed share (61.8%) and the property that qualifies, which the
tax data confirm. The rule for losses, although a larger one would bring check 1 nearer: the
one other source I have, the Treasury's take-up rates, gives 18% where I use 16%.

**What I leave as it is, knowingly.** One factor of 0.64 on every score would match the Joint
Committee's figure for the 2025 law. That would be setting an amount to reach a score.

**What I expect of the second run.** While looking I saw the two values fitted to two of the
three lists, 11% lower for corporations and 3% lower for the others, so this range is narrow:

| | Expected |
|---|--:|
| The page: no write-off from 2027 | −565 to −500 |
| The 2025 law's provision, 2025 to 2034 | +450 to +520 |
| A dollar written off at once, corporations | 13 to 16 cents |
| The same, other owners | 18 to 22 cents |
| The widest gap in a year from the fifteen amounts, either group | under $12 billion |

## 12. The second run (December 27, 2026, before any estimate of an end to the write-off was opened)

Billions, on CBO's February 2026 projection unless it says otherwise.

| | Second run | Expected in section 11 | First run |
|---|--:|---|--:|
| The page: no write-off from 2027 | **−538.4** | −565 to −500 | −589.2 |
| The 2025 law's provision, 2025 to 2034, January 2025 projection | +487.3 | +450 to +520 | +546.6 |
| A dollar written off at once, corporations | 13.9 cents | 13 to 16 | 11.9 |
| The same, other owners | 18.9 cents | 18 to 22 | 49.3 |
| The widest gap in a year from the lists, corporations | $10.6 billion | under 12 | |
| The same, other owners | $8.2 billion | under 12 | |

The page by fiscal year from 2026: 0.0, −113.7, −119.1, −82.1, −57.3, −43.2, −34.9, −31.0, −29.0,
−28.1. Corporations bring 312.5 of it and other owners 225.9. One year later, from 2028, it is
−529.9. A slower end (80% in 2027 and 20 points less each year) gives −514.4, and a write-off of
50% from 2027 gives −269.2.

**The two values make sense beside the tax rates.** A dollar of ordinary faster depreciation comes
out at 20.8 cents for corporations, whose rate is 21%, and at 23.1 cents for the others. I set
neither. A dollar written off at once is worth about two thirds of that for corporations and four
fifths for the others. Read the other way, the lists fit the full rates if corporations claim 41%
of what qualifies and not 62%. The Treasury's economists saw the share claimed by corporations
fall after 2018 ([Tax Notes, October 3,
2022](https://taxpolicycenter.org/sites/default/files/publication/164663/business_uptake_of_investment_expensing.pdf)),
without printing by how much. The score is the same either way, because only the product counts.

**The odds** that move CBO's division toward the other owners come out at 4.2. With them corporations
claim 63.4% of the write-off in 2017, as on tax returns, and 63.7% in 2011, where the Treasury's
paper says about two thirds.

**What stays unexplained.** The 2025 law's provision is 34% above the Joint Committee's score.
Both this method and the Joint Committee's own lists put the law's effect on yearly tax well
above its revenue estimate, and I have no source for the step between them. The page has to say so.

The method is settled with this run. I open the outside estimates next, and I will not change it
because of them.

## 13. What others published (December 27, 2026, opened after section 12 was committed)

**I found no estimate of an end to the write-off.** I looked at the Joint Committee, CBO, the
Budget Lab at Yale, Penn Wharton, Tax Foundation, the Committee for a Responsible Federal Budget
and the Institute on Taxation and Economic Policy. None of [CBO's options of December
2026](https://www.cbo.gov/publication/62259) is about depreciation. What is published is the cost of
having the write-off, on other years and older projections:

| Source | What it prices | Years | Billions |
|---|---|---|--:|
| [Joint Committee, letter to Sen. Warren, October 28, 2025](https://www.warren.senate.gov/imo/media/doc/bonus_depreciation_jct_response.pdf), its table 13, the same as JCX-35-25 | the 2025 law's provision, for property bought after January 19, 2025 | 2025–2034 | 362.7 |
| The same letter | the same, only for property in use after July 4, 2025 | 2025–2034 | 359.6 |
| [Joint Committee in CBO, May 2024](https://www.cbo.gov/system/files/2024-05/60114-Budgetary-Outcomes.pdf), p. 5 | 100% for good, back to 2023 | 2025–2034 | 378 |
| [Budget Lab at Yale, January 14, 2025](https://budgetlab.yale.edu/sites/default/files/page_to_pdf/337/publication_337.pdf), table 1, option 3 | 100% for good from 2025 | 2025–2034 | 456 |
| [Tax Foundation, August 2022](https://taxfoundation.org/research/all/federal/permanent-100-percent-bonus-depreciation-effects/) | 100% for good from 2023 | 2023–2032 | 400.3 |

[Penn Wharton](https://budgetmodel.wharton.upenn.edu/p/2025-07-01-senate-reconciliation-bill-budget-economic-and-distributional-effects-june-29-2025/)
scored the business provisions of the Senate's bill, which became the law, together (977 billion
over 2025–2034). It prints no line for this one.

**Beside the calculator.** Its answer for the 2025 law's provision is 487.3 on the same years: 34%
above the Joint Committee and 7% above the Budget Lab. The two houses are 26% apart themselves.
Section 5 listed CBO's 378.5 already, which is the third line of this table.

**What the letter adds on tax returns.** It is not a score, and none of it changes the method.

- *The amount claimed.* 829.2, 953.1, 842.9, 980.2 and 1,160.6 billion for 2018 to 2022, together
  4,766.1. The calculator has 883.4, 896.7, 840.2, 911.6 and 1,003.0, together 4,534.8, which is 5%
  less. It misses the jump of 2022.
- *Who claims it.* Corporations had 56.6% over those five years, against 63.4% in 2017, the year my
  division comes from. With 56.6% in its place the page would read −539.2 and not −538.4, so the
  division does not matter for the score. That is what section 12 expected.
- *How much of what qualifies is claimed.* 66% for all businesses and 68% for corporations by the
  letter's index, against my 62%. Section 12 offered a reading in which corporations claim 41%. The
  letter rules that out: they claim more than I assume, and a dollar they claim is worth less.
- *Why a dollar is worth less.* 41% of corporate returns had taxable income in 2022. Without the
  write-off 46% would have had. The letter does not say how much of the write-off went to the rest.

**What the page will say.** Section 8 allows a published figure on the page only if a document
prints it for this proposal or for one with the same terms. None does, so the page shows no gap.
It says that I found no published score, and it lists the Joint Committee's and the Budget Lab's
figures for the 2025 law as the closest ones, with the calculator's own 487.3 beside them.

**The comparison.** The 2025 law's provision joins the real-policy checks as
`pl119_21_full_expensing`, on the Joint Committee's years and CBO's January 2025 projection: 487.3
beside 362.65, a gap of 34.4%. The Joint Committee's own lists went into the calculation and its
score did not. The gap is above 15%, so it needs a note, which starts as a draft.

**What I think the gap is.** The value of a dollar comes from the Joint Committee's lists of tax
expenditures. Between its list of December 2024 and that of 2025, on the old law and on the new, the
line for this write-off rises by $292.4 billion over 2026 to 2028. Its revenue estimate of the
provision for the same three years is $187.8 billion. A calculation tied to the lists comes out near
the lists. The Joint Committee says that the two are not the same measure and does not say why
they are this far apart here. I can't close that gap from public documents, so the page says it.

## 14. The view with economic feedback (December 27, 2026, before its first run)

Without the write-off a machine costs its buyer more after tax, so businesses keep fewer of them and
the economy makes less. The site's view with economic feedback has a channel for this
(`supply_channel.py`), but only for a change in the corporate rate. It treats all capital as one
stock. Here the change falls on equipment and software, which wear out fast, so the channel gets a
second stock. With one stock it gives what it gives today, and no other page changes.

**The cost of using property that qualifies.** CBO's model of taxes on capital
([CapTax](https://github.com/US-CBO/captax)) sets the yearly return a machine has to earn, wear
included, in proportion to *1 − A*, where *A* is what its deductions save per dollar of price, in
today's money. This page changes nothing else in that formula. So for each tax life and each group
of owners:

- *z* is the present value of the ordinary schedule, with the first deduction in the year of
  purchase. The discount rate is 7.86%: CBO's returns of 8.77% on equity and 6.82% on debt, 27% of
  it debt, less what the interest saves at 21%. I use the same rate for all owners.
- The ordinary schedule saves *v₀z*. The write-off adds *q v₁ (1 − z)*, with *q* the claimed share
  (62%) and *v₀*, *v₁* the two values of a dollar from section 12. So the view uses the same values
  as the score.
- Ending it raises the cost by ln[(1 − v₀z) / (1 − v₀z − q v₁(1 − z))]. A write-off of X% in place
  of 100% scores (100 − X)% of the lost part.

**The capital that is affected.** CBO's table of assets has the 2023 stock at current cost and the
wear of each type. The share of each class in income is its stock over GDP, times the return the
channel already uses (α ÷ K/Y − δ, 6.7%) plus its own wear. α, K/Y and δ stay as they are, and all
other capital is what is left of them.

**How it moves.** Each stock follows the rule that the channel's one stock follows now: in a year
it closes the part *g + wear* of the distance between itself and output less its own cost. Output
moves with the two stocks by their income shares. In the long run output changes by
−(income share) ÷ (1 − α) times the rise in cost, which is the channel's formula.

**What I expect.**

| | Expected |
|---|---|
| Rise in the cost of use, corporations and other owners | 1.0% to 1.6%, and 1.3% to 2.2% |
| Income share of the property that qualifies | 5.5% to 8.5% of GDP |
| Output in the long run | −0.25% to −0.08%, about −0.15% |
| Output in 2035 | −0.18% to −0.05% |
| Revenue lost that way, 2026 to 2035 | $25 billion to $100 billion, about $60 billion |

**What I have seen from outside.** Tax Foundation puts the permanent write-off at 0.6% of output and
1.0% of the capital stock in the long run (its page on the 2025 law, February 2026). In 2014 the Joint
Committee put a permanent write-off of 50% at about 0.2% of output over ten years, as quoted by the
[Committee for a Responsible Federal
Budget](https://www.crfb.org/blogs/would-bonus-depreciation-grow-economy-and-pay-itself). I expect
to come out below both. I take the value of a dollar from what the deduction costs the Treasury,
which is less than the tax rate, and only the claimed part counts. I set nothing to reach them.

## 15. The first run of the economic view (December 27, 2026)

| | First run | Expected in section 14 |
|---|--:|---|
| Rise in the cost of use, corporations | 1.75% | 1.0% to 1.6% |
| The same, other owners | 2.54% | 1.3% to 2.2% |
| Income share of the property that qualifies | 8.1% of GDP | 5.5% to 8.5% |
| Output in the long run | −0.26% | −0.25% to −0.08% |
| Output in 2035 | −0.13% | −0.18% to −0.05% |
| Revenue lost that way, 2026 to 2035 | $79.4 billion | $25 billion to $100 billion |

**Two misses, and the long run is just outside.** I had worked my range out in my head from
property with a tax life of five years, where the cost rises by 1.3% for corporations. About a
sixth of the income comes from property with a life of ten years or more. Its deductions are spread
so thin that the cost rises by 2.4% to 5.4%. The formula and the inputs are those of section 14, and I
change nothing.

With economic feedback the page reads −541.9 beside −538.4 without. Three things nearly cancel:
less borrowing saves $137.2 billion of interest, weaker demand costs $54.4 billion of revenue, and
the smaller stock of equipment costs $79.4 billion more. Without the new channel the page would
have read −621.3 and said nothing about investment, which is what the write-off is for.

The channel with one stock gives the corporate pages' path to the last digit.

## 16. Outcome (December 27, 2026)

The page, its comparison, the channel in the view with economic feedback, the section in the methods
document and the one on the Methods page are built. The score is the one of the second run, −$538.4
billion over FY2026–2035, and −$541.9 billion with economic feedback.

**Against what was expected.** The first run missed on the slower end, on the rate for other owners and
on the Joint Committee's yearly amounts for 2026 (section 10). The second run is inside every range of
section 11, which I had made after I saw the first. The economic view missed on the rise in the cost of
use for both groups of owners, and it is just outside for output in the long run (section 15).

**A fault that only the finished page showed.** The export scores a page over the ten years that begin
when its policy opens. This one opened in 2027, so the first export had −$566.0 billion over FY2027–2036
under a heading that differed from every other page. The test that compares the README's table with the
export found it. The policy now opens in 2026, like the others, and the write-off still ends in 2027. A
new test holds every page to the same ten years.

**One slip above.** With the final division between owners the module has $523 billion of write-offs for
2017. Section 11 has $524 billion, from before that change. The Joint Committee's staff counted $531.9
billion.

**What reaches further than this page.** The site said that the economic view has a supply side for
corporate rates only. It now says corporate rates and equipment write-offs, wherever it says so. No other
page's score moved, with or without feedback, and no other comparison did.

**The averages.** `pl119_21_full_expensing` joins the real-policy checks at 34.4%. They go from 25.2%
over 60 to 25.4% over 61. Its note on the gap is a draft until the owner merges the pull request that
quotes it.

**Not in Build.** I found no published score of an end to the write-off, and a package enters each
proposal at its published figure. So the page can't be added to one.

**Left for later.**

- The step between the Joint Committee's yearly lists and its estimate of the 2025 law. It decides
  whether this page is right at 538 or too high by a third. If the Joint Committee scores an end to the
  write-off, that score belongs on this page.
- Improvements inside commercial buildings, which no source I found counts apart from other buildings.
- Purchases that businesses would bring forward into 2026.
- Who pays. It needs a published split that covers corporations and other businesses together.
