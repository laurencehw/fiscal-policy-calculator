# Lane REVIEW-tariffs-in-force: score the tariffs that are in force today

*Pre-registered 2026-12-27 against `main` @ `a986b77f` (after PR #425), in this lane's first commit, before any module, scenario, target or page was edited and before any score was
computed with the method below. The outturn is appended at the end, in the last commit.*

## 1. What is wrong today

The site has five tariff pages. $B over FY2026–2035, minus lowers the deficit:

| page | what it scores | today | compared with | gap |
|---|---|--:|--:|--:|
| `tariff-universal-10` | the 10% tariff on all imports from the 2024 campaign | −1,381.0 | −2,171.1 (Tax Foundation) | 36% under |
| `tariff-china-60` | the 60% tariff on China from the 2024 campaign | −333.8 | −650 (CRFB) | 49% under |
| `tariff-reciprocal` | the April 2025 tariffs by country, struck down in February 2026 | −1,655.3 | −1,500 (range 1,400 to 1,800) | in the range |
| `tariff-auto-25` | the April 2025 car tariff as first announced | −576.6 | −386.2 (Tax Foundation) | 49% over |
| `tariff-steel-25` | the March 2025 metals tariff as first announced | −214.9 | −123.9 (Tax Foundation, from a copy) | 73% over |

1. **No page scores the tariffs in force.** Two are campaign proposals, one was struck down, and
   the car and metals pages price the first announcement, before the agreements with other
   countries and before the metals tariffs were rewritten in April and June 2026. Nobody can ask
   what it would cost to end today's tariffs, which is the question a reader has in December 2026.
2. **All five are measured from 2024's tariffs.** In Build all five add savings, although most of
   the car and metals money is already being collected.
3. **The method leaves out most of what CBO's own tariff model counts.**
   - Imports stay at their 2024 level for ten years. CBO has them 45% higher in 2035.
   - One response (−0.997, doubled above a 30-point price change) covers every good and country.
     Nothing shifts from one country to another.
   - The duties people already paid on the imports that disappear are not counted as lost.
   - The duty is counted as rate/(1 + rate) of the import value. A 10% duty on $100 is $10.
   - A 5% share for avoidance has no source.
4. **Three of the five compare unlike things.** Tax Foundation's 10% tariff covers every country,
   and the calculator leaves out Canada and Mexico. The metals page counts goods that were added
   between June and August 2025, and the published figure is from March 2025. The car page scores
   the first announcement, and the published figure is for the car tariffs as they stood in August
   2026, with the agreements.
5. **In the economic view a tariff's whole price effect counts as money for the Treasury**, so the
   loss of output is 1% to 8% too small.

## 2. The tariffs in force on 27 December 2026

Rates are on top of what each good paid in 2024. "In all" means that the new duty fills up to that
total rate.

| tariff | since | rates |
|---|---|---|
| Cars and light trucks (Section 232) | 3 April 2025 | 25%. EU, Japan, Korea 15% in all; UK 10% in all. Cars under the trade agreement with Canada and Mexico pay on their non-US content only |
| Car and truck parts (Section 232) | 3 May 2025, 1 November 2025 | 25%, with the same totals for car parts. Parts under that agreement pay nothing |
| Heavy trucks, buses (Section 232) | 1 November 2025 | 25%, 10% |
| Lumber; wooden furniture and cabinets (Section 232) | 14 October 2025 | 10%; 25%. **From 1 January 2027 furniture 30% and cabinets 50%**. EU, Japan, Korea 15% in all, UK 10% |
| Steel, aluminum, copper (Section 232) | 12 March 2025, rewritten 6 April and 8 June 2026 | core metals 50% (UK 25%, not copper); goods made of them 25% (UK 15%); some machinery 25%, or 15% in all for eleven economies; further goods 15% in all. **The last two groups move to 25% at the end of 2027** |
| 60 economies, forced labor (Section 301) | 24 July 2026 | 10% for 17 economies, 10% in all for the EU and Taiwan, 12.5% in all for Japan, Korea and Switzerland, 12.5% for 38. Not on goods with a Section 232 tariff, not on goods under the agreement with Canada and Mexico, and 2,120 codes are exempt in full or for one use |
| Brazil (Section 301) | 22 July 2026 | 25% more, with its own exemptions |
| Canada (Section 338) | 22 August 2026 | 50% on listed alcohol, dairy and other goods, whatever the trade agreement says. Since 15 September 2026 two of the three lists also pay it on top of a Section 232 tariff |

The emergency tariffs ended on 24 February 2026 after the Supreme Court's ruling, and the Section
122 tariffs on 24 July 2026.

**Sources.** The rates: [CRS R49481](https://www.everycrsreport.com/files/2026-10-08_R49481_ab4c7edd9ff7686b08fe8599738ceea629983ebf.html),
the [June 2026 metals proclamation](https://www.whitehouse.gov/presidential-actions/2026/06/further-adjusting-the-tariff-regimes-for-imports-of-aluminum-steel-and-copper-into-the-united-states/),
[Proclamation 11000](https://www.govinfo.gov/content/pkg/DCPD-202501232/html/DCPD-202501232.htm) for furniture and cabinets
(builders asked on 18 December for another delay and I found no decision),
[EY on the July notice](https://taxnews.ey.com/news/2026-1607-ustr-finalizes-section-301-forced-labor-tariffs-on-60-economies-additional-tariffs-of-10-percent-or-125-percent-take-effect-24-july-2026).
The lists of goods: the Yale Budget Lab's
[tariff-rate-tracker](https://github.com/Budget-Lab-Yale/tariff-rate-tracker) (MIT license, commit
`77c52c33`), which transcribes the government's lists through 7 December 2026.

**Left out, and listed on the page:** the tariffs on patented drugs, certain chips, polysilicon,
drones and quartz, and the end of the exemption for small parcels. Their lists or their agreements
with single companies are not public enough to price. Tax Foundation counts about $107B for the
first group after offsets, by its own shares. The increases on Chinese goods that the 2024 review
set for January 2025 and January 2026 belong to 2024's law and are left out too, as are the bans on
some Canadian goods since 29 September 2026 (they are counted at the 50% rate, which is what
the proclamations fall back to).

**Not law, so not counted:** the tariffs on fourteen economies for "excess capacity" and the change
to the Brazil tariff, both proposed on 25 November 2026.

## 3. The method

CBO published the model it uses for conventional tariff estimates:
[conventional-tariff-analysis-model](https://github.com/US-CBO/conventional-tariff-analysis-model)
(commit `59ea68fd`, public domain). The repository already takes two inputs from it, the goods a
metals tariff covers and JCT's yearly offset. This lane takes the whole method. I rewrote the
formulas from CBO's code and did not run that code.

For each good *n* and country *r*, with 2024 imports *b*, the duty paid in 2024 *old* (as a share of
the import value) and the added rate *a*:

1. **Price.** The price rises by *p* = (1 + 0.95·*a* + *old*)/(1 + *old*). Foreign sellers absorb 5%
   of the added duty (CBO's assumption).
2. **Between countries.** Buyers of a good move toward the countries whose price rose least, with
   an elasticity σ for the good's sector: *x* = *s*·(*c*/*p*)^σ, where *s* is the 2024 share and
   *c* = (Σ *s*·*p*^(1−σ))^(1/(1−σ)).
3. **Between goods.** The same step between goods of one sector, with σ/1.5 on the prices *c*.
4. **Between imports and goods made here.** A sector's imports fall with the price of its imports,
   with σ/2.
5. **The response builds up.** σ is CBO's sector elasticity times a path that starts at about a
   third of its long-run size in the first twelve months and reaches it after ten years (from
   Boehm, Levchenko and Pandalai-Nayar).
6. **Growth.** Without the tariffs, imports follow CBO's January 2025 projection for six kinds of
   goods (food, petroleum, aircraft, computers, other capital goods, and the rest). CBO made it before
   the 2025 tariffs. For 2036 I use the growth rate of 2035.
7. **Money.** Revenue = *a* × the imports that remain + *old* × (imports that remain − imports
   before). The second part is the duty lost on imports that no longer come.
8. **Offset.** JCT's yearly share for lower income and payroll taxes, 24.7% in 2026 falling to 24.1%
   in 2035, comes off.
9. **Fiscal years.** A fiscal year is 70.24% of its own calendar year and 29.76% of the one before,
   CBO's split.

**What I had to choose, because CBO's code does not settle it for today's tariffs:**

- **The clock.** Tariffs in force follow CBO's path by calendar year, which counts from mid-2025.
  I use it for the July 2026 tariffs too, because they replaced tariffs of about the same size on
  the same goods (the emergency tariffs of 2025 and the Section 122 tariffs of 2026). A new tariff
  starts the path in the January it begins.
- **The 2018 metals tariffs.** Today's metals tariffs took their place. I count only what was
  added: the new rate less the smaller of the 2018 rate (25% steel, 10% aluminum) and the duty paid
  in 2024. CBO's code adds the full new rate.
- **The agreement with Canada and Mexico.** The share of each good that enters duty-free under it is
  what importers claimed in March to August 2026 (80.5% of Canadian goods and 86.2% of Mexican
  goods), from the Census counts in Yale's repository. For cars the US content is CBO's 50% for
  Canada and 35% for Mexico. CBO's 5-point rebate on car parts applies to car and truck parts.
- **Goods exempt for one use.** For codes exempt only as aircraft parts or as drugs, Yale's tracker
  assumes that 90% and 50% of the imports qualify. I use the same shares. They are assumptions.
- **UK metals.** The lower UK rate needs metal melted in the UK. I apply it to all UK metal, as
  Yale does.
- **What an ended tariff leaves.** The July 2026 tariffs leave out goods that pay a Section 232
  tariff. If the metals or car tariffs ended, a literal reading would put the July 2026 rate on
  those goods. The pages assume it would not, and I will report what the literal reading gives.

**Data in the repository.** `scripts/build_tariff_tables.py` builds the tables from the two
repositories at pinned commits, with a SHA-256 for every file, into `fiscal_model/data_files/trade/`:
goods (one row per 8-digit code and tariff treatment), 2024 imports and duties by good and country,
and one short table a person can read with every rate, its group of countries, its dates and its
source. Rows below $100,000 a year are added to the good's other countries. Together they are
0.09% of imports. CBO's 32 MB import file stays out. Yale's license notice goes in beside its lists.

**What it replaces.** The five older pages, their comparisons, the API's tariff endpoint and the
classroom exercise move to the same method, so the site has one. The 5% avoidance share, the
rate/(1 + rate) step and the single response are deleted.

**The economic view** gets the net receipts, as it does for every other tax.

## 4. Pages

Five new pages on today's law, FY2026–2035. As on the site's other pages, the change starts in
January 2026. It is priced on the rates of 27 December 2026, with the later steps that are already
set: furniture and cabinets in January 2027 and two groups of metals goods in January 2028.

| page | what it scores |
|---|---|
| End the tariffs added since January 2025 | every tariff in the table above, back to 2024's tariffs, with a breakdown by tariff and by country |
| End the July 2026 tariffs on 60 economies | the Section 301 tariffs for forced labor alone |
| End the metals tariffs | steel, aluminum and copper, back to 2024's tariffs |
| End the car, truck and parts tariffs | cars, trucks, buses and parts |
| Raise tariffs on all imports by 2 points | CBO's December 2026 Option 63, on top of today's tariffs |

Ending a tariff is scored as the mirror image of what it brings in: imports are taken to return to
the path they would have had without it. In Build, the first page replaces the next three.

The five older pages are archived, each with a pointer to the page that took its place, and scored
with the new method on the design their published figure covers:

- **10% on all imports**: every country, as in Tax Foundation's analysis (it left out Canada and
  Mexico here).
- **60% on China**: the total rate is 60%, as now.
- **April 2025 tariffs by country**: the announced rates and the announced exemptions.
- **Cars 25%, as announced**: no agreements with other countries. The published figure moves from
  Tax Foundation's August 2026 row (−386.2, the tariffs as they stood then) to its March 2025 row for
  the announced design (−404.7, found in the same copy as the metals figure).
- **Metals 25%, as announced**: CBO's list of steel and aluminum goods for March 2025, $98.1B of
  2024 imports. Tax Foundation counted $97.4B.

No page gets a "Who pays" table in this lane.

## 5. Comparisons

Five new rows, each a real-policy check on the years of its document. $B:

| row | published | years |
|---|--:|---|
| all tariffs in force | 1,426.1 (Tax Foundation) | calendar 2026–2035, each tariff from its real start |
| July 2026 tariffs on 60 economies | 571.6 (Tax Foundation) | the same |
| metals | 311.0 (Tax Foundation) | the same |
| cars, trucks and parts | 362.0 (Tax Foundation) | the same |
| 2 points on all imports | −470.7 ([CBO Option 63](https://www.cbo.gov/budget-options/63010)) | FY2027–2036, from January 2027 |

Tax Foundation's figures are the conventional column of its
[tracker](https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/), edition of
23 November 2026. **The first row's scope differs.** Tax Foundation's total includes the drug,
drone, polysilicon and quartz tariffs and $20.5B from the Section 122 tariffs in early 2026. I will
not subtract them from its total, because a comparison figure has to be one a document prints.
CBO's own figure for today's tariffs is not published: its
[August 2026 note](https://www.cbo.gov/publication/62704) gives only the change from February.

The five older rows keep their published figures except the car row, which moves in the two commits
the ledger asks for. Each older row runs on its document's years where the document states them.

**Two checks that are not comparisons with a score:**

- **CBO's own result.** CBO's repository publishes what its model gives for the tariffs of November
  2025: $2,380.6B over FY2026–2035. I will write that month's rates from CBO's settings and run them
  through this code. It tests whether I apply the method as CBO does. It says nothing about whether
  the method is right.
- **Money actually collected.** The Treasury took in $25.6B of customs duties before refunds in
  November 2026 and $51.5B in October and November
  ([monthly statement](https://fiscaldata.treasury.gov/static-data/published-reports/mts/MonthlyTreasuryStatement_202611.pdf)).
  The method's yearly duties for 2026 at today's rates, divided by twelve, should be close.

## 6. What I had seen before writing this

- Every published total in this plan, the whole of Tax Foundation's table by tariff, CRFB's December
  2024 options, and Yale's July 2026 average rates. **None of the new rows is a blind test.**
- CBO's published output of its model for November 2025, by year and by country. I had checked by
  hand that one elasticity equal to CBO's path gives nearly the same fall in total imports (10.1%
  and 23.5% against CBO's 10.6% and 22.4%).
- The site's current scores for the five older pages and their gaps.
- **A count of what today's tariffs cover, with no response and no revenue score.** On 2024 imports
  the added duty is $253B, or 7.8 points of all imports: metals 88.4, cars 36.4, parts 19.5, trucks
  3.9, wood 3.3, the July 2026 tariffs 88.9, Brazil 3.0, Canada 9.2 (before the September change
  that adds two lists on top of Section 232 goods, which that count left out). The average rate
  comes to 10.1%, against about 10% (CBO), 11.1% (Yale), 11.2% (Global Trade Alert) and 11.8% (Tax
  Foundation). Mine leaves some tariffs out and uses the duty actually paid in 2024. The imports
  touched are close to Tax Foundation's: metals 316 against 320, wood 18.9 against 19, Brazil 15.5
  against 16.2, Canada 19.6 against 22, cars and parts about 423 against 407.

## 7. Predictions

From hand arithmetic (duty before any response × growth × a guess at the response × one minus the
offset), $B. The sign is that of the tariff revenue.

| page or row | expected | published |
|---|--:|--:|
| page: end all added tariffs, FY2026–2035 | 1,350 to 1,800 | |
| page: end the July 2026 tariffs | 540 to 740 | |
| page: end the metals tariffs | 390 to 560 | |
| page: end the car, truck and parts tariffs | 330 to 480 | |
| page: 2 points on all imports | 385 to 520 | |
| row: all tariffs in force | 1,350 to 1,850 | 1,426.1 |
| row: July 2026 tariffs | 520 to 720 | 571.6 |
| row: metals | 400 to 560 | 311.0 |
| row: cars, trucks and parts | 340 to 490 | 362.0 |
| row: 2 points on all imports | 400 to 540 | 470.7 |
| older: 10% on all imports | 2,250 to 2,750 | 2,171.1 |
| older: 60% on China | 200 to 480 | 650 |
| older: April 2025 tariffs by country | 1,450 to 2,150 | 1,400 to 1,800 |
| older: cars 25% as announced | 380 to 580 | 404.7 |
| older: metals 25% as announced | 100 to 180 | 123.9 |
| check: CBO's November 2025 result | within 5% | 2,380.6 |
| check: duties a month at today's rates, 2026 | 24 to 28 | 25.6 |

I expect the metals row to stay more than a quarter over Tax Foundation. It assumes that 10% of the
duty owed is not paid and uses a larger response in the early years, and CBO's model does neither.

No other page, row or average should move, apart from the averages that include these ten rows. The
out-of-sample tier holds no tariff, so it must not move at all.

## 8. Not done here

- A "Who pays" table for tariffs. Yale and Tax Foundation publish what they cost households by income.
- Retaliation by other countries. Conventional estimates leave it out.
- The tariffs in the list above that have no public list to price.
- CBO's February 2026 baseline still counts the emergency tariffs. The pages say so already, and
  they are scored against the tariffs in force, whatever that baseline holds.

## 9. Steps

1. This plan.
2. The build script and the tables, with a test that rebuilds them from the pinned files.
3. The method, with CBO's November 2025 result and the collections check. If CBO's result is off by
   more than 5%, I look for the cause in how I read CBO's code before running any page.
4. The five new pages and rows, then the older pages and rows, in the ledger's two commits.
5. The API, the classroom exercise, the economic view and Build.
6. Texts, errata, tests, the export and the website.
7. The outturn.

After the first page score exists, a change to a rule in sections 2 to 5 needs a dated note here
that says what changed and why, before its code.

## 10. The first scores, and one change made after them (27 December 2026)

**Both checks passed first.** With CBO's inputs for November 2025 the method gives CBO's revenue
back for every year and every group of countries, $2,380.6B in all, with no gap at the third
decimal (`scripts/check_tariff_method.py`). At today's rates it puts customs duties at $24.6B a month
in 2026, inside the expected range and 4% under what the Treasury collected in November.

Then I ran every page and row once, on the rules of sections 2 to 5 ($B, tariff revenue):

| page or row | expected | first run | published | gap |
|---|--:|--:|--:|--:|
| page: end all added tariffs | 1,350 to 1,800 | 1,548.7 | | |
| page: end the July 2026 tariffs | 540 to 740 | 640.9 | | |
| page: end the metals tariffs | 390 to 560 | 505.8 | | |
| page: end the car, truck and parts tariffs | 330 to 480 | 340.3 | | |
| page: 2 points on all imports | 385 to 520 | 463.2 | | |
| row: all tariffs in force | 1,350 to 1,850 | 1,556.2 | 1,426.1 | 9.1% over |
| row: July 2026 tariffs | 520 to 720 | 626.6 | 571.6 | 9.6% over |
| row: metals | 400 to 560 | 520.3 | 311.0 | 67.3% over |
| row: cars, trucks and parts | 340 to 490 | 350.0 | 362.0 | 3.3% under |
| row: 2 points on all imports | 400 to 540 | 476.9 | 470.7 | 1.3% over |
| older: 10% on all imports | 2,250 to 2,750 | 2,463.5 | 2,171.1 | 13.5% over |
| older: 60% on China | 200 to 480 | **685.4** | 650 | 5.4% over |
| older: April 2025 tariffs by country | 1,450 to 2,150 | **2,405.5** | 1,400 to 1,800 | 60.4% over 1,500 |
| older: cars 25% as announced | 380 to 580 | 413.0 | 404.7 | 2.1% over |
| older: metals 25% as announced | 100 to 180 | 144.7 | 123.9 | 16.8% over |

Two results came out above their range. I had guessed that a very large tariff loses more of its
imports, and sooner, than CBO's formulas say. The trade with China falls by 35% in the first year
and by 70% after ten.

**The change.** Looking for a mistake behind those two, I compared the goods in my tables with CBO's
and found a step I had missed. Before anything else, CBO's code takes 130 codes out of the import
data: American goods that come back (chapter 98), and military goods. They were $108.9B of 2024's
$3,251B. They pay no added tariff. My tables kept them, free of the July 2026 tariffs but not of a
tariff on all imports, of the April 2025 tariffs or of the tariffs on Brazil. Section 3 says that
this lane takes CBO's whole method, so the build script will leave these codes out too.

It is a correction of coverage, taken from CBO's own list. I expect it to lower the scores of "all
imports" by about 3%, which takes the best row (2 points on all imports) from just over to about 2%
under its published figure, and to leave the metals and car rows where they are.

**The second run**, with those codes left out. These are the scores that ship ($B, tariff revenue):

| page or row | expected | first run | second run | published | gap |
|---|--:|--:|--:|--:|--:|
| page: end all added tariffs | 1,350 to 1,800 | 1,548.7 | 1,542.8 | | |
| page: end the July 2026 tariffs | 540 to 740 | 640.9 | 638.0 | | |
| page: end the metals tariffs | 390 to 560 | 505.8 | 506.0 | | |
| page: end the car, truck and parts tariffs | 330 to 480 | 340.3 | 340.3 | | |
| page: 2 points on all imports | 385 to 520 | 463.2 | 444.1 | | |
| row: all tariffs in force | 1,350 to 1,850 | 1,556.2 | 1,550.5 | 1,426.1 | 8.7% over |
| row: July 2026 tariffs | 520 to 720 | 626.6 | 623.7 | 571.6 | 9.1% over |
| row: metals | 400 to 560 | 520.3 | 520.5 | 311.0 | 67.4% over |
| row: cars, trucks and parts | 340 to 490 | 350.0 | 350.0 | 362.0 | 3.3% under |
| row: 2 points on all imports | 400 to 540 | 476.9 | 457.1 | 470.7 | 2.9% under |
| older: 10% on all imports | 2,250 to 2,750 | 2,463.5 | 2,376.6 | 2,171.1 | 9.5% over |
| older: 60% on China | 200 to 480 | 685.4 | **677.0** | 650 | 4.1% over |
| older: April 2025 tariffs by country | 1,450 to 2,150 | 2,405.5 | **2,309.5** | 1,400 to 1,800 | 54.0% over 1,500 |
| older: cars 25% as announced | 380 to 580 | 413.0 | 413.0 | 404.7 | 2.0% over |
| older: metals 25% as announced | 100 to 180 | 144.7 | 144.7 | 123.9 | 16.8% over |

The scores of "all imports" fell by about 4%, as expected, and the other rows hardly moved. Thirteen
of the fifteen are inside the range written down before. The two that are not stay as misses, and nothing
was changed because of them.

**The literal reading.** If the July 2026 tariffs reached the goods that a page frees from a Section 232
tariff, ending the metals tariffs would cost $377.7B instead of $506.0B, and ending the car, truck and
parts tariffs $197.7B instead of $340.3B. Both pages say so.

**Two bills for the status lines.** S. 5390, the
[End Trump's Tariff Tax Act](https://www.democrats.senate.gov/imo/media/doc/end_trumps_tariff_tax_act.pdf)
(14 September 2026), would end the July 2026 tariffs and the ones on Canada, and pay back what they
collected. H.R. 1903, the
[Congressional Trade Authority Act](https://www.congress.gov/119/bills/hr1903/BILLS-119hr1903ih.htm)
(6 March 2025), would end every Section 232 tariff of the nine years before it that Congress does not
approve. So the July 2026 page is a proposal, with the difference stated, and the pages on metals and
cars are designs made for the calculator that name the bill closest to them.

**A correction to sections 1 and 3.** Point 5 of section 1 says that a tariff's whole price effect
counts as money for the Treasury in the economic view, and section 3 that the view now gets the net
receipts. The view the site shows always got them. What goes is the tariff module's own estimate of the
revenue a smaller economy loses, which no page read, and a branch in a library function that no page
calls.

## 11. Outturn

*Written 2026-12-27, in this lane's last commit.*

### 11.1 The checks

| Check | Result |
|---|---|
| CBO's own result for November 2025, within 5% | The same to the third decimal, $2,380.6B |
| Duties a month at today's rates in 2026, $24B to $28B | $24.5B, against the $25.6B the Treasury collected in November |
| The fifteen pages and rows of section 7 | Thirteen inside the range written down before, two above it (section 10) |
| No other page or row moves | None does. Of the 123 comparisons only the ten on tariffs differ from `main`, and of the 61 older proposals only the five tariff pages |
| The out-of-sample tier and leave-one-out | The same: 11.5% over 44, and 28.6% over 19 |
| The accuracy limits in CI | They all hold, and none was changed |
| The test suite, the type check, the site's tests | 7,191 and 611 tests pass, 8 are skipped, and the type check is clean |
| The site | It builds, and 246 page views, phone width included, have no layout fault |

### 11.2 What was built

The method, the tables, the five new pages and the ten comparisons are the ones in sections 2 to
5. The API's tariff endpoint, the classroom exercise, Build and the economic view use them too.
Three things go beyond the plan:

- **The tariffs a page starts from.** CBO's February 2026 baseline doesn't hold today's tariffs, so
  each live tariff page says "with the tariffs in force in December 2026" beside its baseline, in
  its citation as well.
- **A split on every live page.** The plan promised one for the first page. Each of the five shows
  how much of its score comes from each tariff and each country.
- **The two things that take money off a tariff, in dollars.** "Show the math" gives what is lost
  because buyers switch and what is lost in other taxes, where the site used to print one
  behavioral line.

### 11.3 Where the gaps with Tax Foundation come from

Its tracker prints duties before other taxes as well as the net figures, so the gap can be split.
$B, calendar 2026–2035:

| row | duties left after buyers respond | | taken off for other taxes | | net |
|---|--:|--:|--:|--:|--:|
| | calculator | Tax Foundation | calculator | Tax Foundation | gap |
| all tariffs in force | 2,050.7 | 2,018.1 | 24.4% | 29.3% | 8.7% over |
| July 2026 tariffs | 824.7 | 805.6 | 24.4% | 29.0% | 9.1% over |
| metals | 688.5 | 459.2 | 24.4% | 32.3% | 67.4% over |
| cars, trucks and parts | 463.0 | 508.7 | 24.4% | 28.8% | 3.3% under |

- **What comes off** is a real difference. The calculator uses the Joint Committee's yearly share
  for lower income and payroll taxes. Tax Foundation's note gives the same reason for its share and
  adds that tariffs act on each other. It explains about three quarters of the gap on the July 2026
  tariffs.
- **The metals tariffs** stay far over, as section 7 expected. The calculator has 50% more duties
  left. Tax Foundation's buyers import much less at a rate of 50%, and it takes off 10% for goods
  that avoid the tariff. Those two are about four fifths of the gap.
- **The first row looks closer than it is.** Tax Foundation's total also counts tariffs that the
  calculator leaves out, $173.0B of its $2,018.1B of duties. On the tariffs both count, the
  calculator would be about 19% over: it has 11% more duties, all of it from the metals tariffs, and
  takes less off. Section 5 says why the printed total stays the figure compared with. The page now
  says this next to the gap.
- **The page is not all of one date.** Its net table is marked August 2026 and its table of duties
  September 2026, and for the July 2026 tariffs its text gives two other totals ($611.7B net and
  $797B of duties). A gap of a few percent to it says little.

### 11.4 The averages

The real-policy average goes from 28.7% over 50 to 25.3% over 55. On the same 50 rows it is 26.0%,
so 2.6 of the 3.3 points come from the older tariff rows and the rest from the five new ones, which
average 18.3%. The older five went from 43.6% to 17.3%, and not all of them got better: the April
2025 tariffs went from 10.3% to 54.0% over, which is also above all three published estimates.

### 11.5 What the plan did not foresee

- **Goods that never pay.** CBO's code leaves out American goods that come back and military goods.
  I found that step after the first run. Section 10 has both runs.
- **"The same policy."** Checking the first row turned up three pages that set the calculator beside
  a score for a slightly different policy. Two of them, the $3.5 million estate exemption and the
  insulin cap, said the calculator had been run on the published estimate's terms. The records
  already named the difference. It now reaches the pages (`own_row_scope_differs`) and the Audit
  table (`scope_differs`), and every place that shows the gap says that the two do not cover
  exactly the same policy (`ERR-2026-032`).
- **"Already law."** The site called an archived policy that is in effect "already law under
  P.L. 119-21". That is wrong for a tariff, and six places now take the words from its status. Of
  the two older tariffs in effect, only the one on metals counts as $0 today. The car tariff in
  force is not the one announced, so its value today is marked as not computed.
- **Printed rates.** The April 2025 rates printed for India and the Philippines are not what the
  announced formula gives, so the printed ones are used.
- **Counts in section 6.** They were made before the returned goods were left out, and they use the
  average growth of imports. With CBO's growth for each kind of good, the metals tariffs reach $324B
  of imports in 2026 instead of $316B. The added duty is $251.1B on 2024 imports instead of $253B,
  and the average rate 10.4% instead of 10.1%.

### 11.6 Found and left as it is

- **The rates are kept by hand.** `tariffs_in_force.csv` has a source and a first day for every line.
  A tariff that ends or changes moves the five live pages and the comparisons behind them, so it
  needs its own change with its reasons. The first to look at is the step for furniture and cabinets
  on 1 January 2027. Home builders asked for a delay on 18 December, and I found no decision by 27
  December.
- **The tables are rebuilt only where the downloads are.** The test that builds them again from the
  pinned files needs CBO's and Yale's files (`TARIFF_SOURCES_DIR`). It passes here, and CI skips it.
- **Two shares have no source.** The API and the older app put 60% of a tariff on consumers and 30%
  on retaliation in their household figures. METHODOLOGY calls both assumptions.
- **Older files stay.** Nothing but tests reads `section232_hts_bases.csv` and
  `tariff_scoring_inputs.csv` now.
- **"Who pays"** has no table for tariffs, as section 8 says.
