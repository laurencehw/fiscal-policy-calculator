# Lane REVIEW-drug-pages: score the four drug pages on today's law

*Pre-registered 2026-12-26 against `claude/docs-notebook` @ `1a31496c` (PR #417), in this
lane's first commit, before any module, scenario, target or page was edited. The outturn
is appended at the end, in the last commit.*

## 1. What is wrong today

Four pages change what Medicare or private insurers pay for drugs (FY2026–2035, $B, minus
lowers the deficit). All four are in the illustrative group.

| page | score | what it counts that is already law |
|---|--:|---|
| `insulin-cap-universal` | +7.0 | $5.5B of it is Medicare's $35 cap, law since January 2023 |
| `drug-reform-comprehensive` | −158.9 | the same $5.5B, and a 10% manufacturer discount worth about $124B that is law since January 2025 |
| `drug-reference-pricing` | −801.0 | the savings from the prices Medicare already negotiates |
| `drug-negotiation-expand` | −41.8 | nothing, but its price cut is the first round's, half of what the later rounds saved |

* **The discount.** Since January 2025 manufacturers pay 10% of a brand-name drug's price
  in the first phase of Part D and 20% above the out-of-pocket limit ([CMS fact
  sheet](https://www.cms.gov/newsroom/fact-sheets/final-cy-2025-part-d-redesign-program-instructions-fact-sheet)).
* **The insulin cap.** CBO's +$11.4B ([publication
  57957](https://www.cbo.gov/publication/57957)) counted Medicare and private insurance
  together, because it came before the 2022 law. The bill in the Senate now, S. 4189, is
  for private insurance only.
* **One number a year.** The engine books a drug proposal as the same amount every year. An
  expansion of the negotiation saves nothing before 2029 and grows after that, and the page
  shows its average in every year.
* **The first round's price cut.** The page takes $6.0B of savings on $56.2B of spending,
  the first ten drugs. Medicare has since published two more rounds, and both saved about
  twice as much per dollar.

December's health package (H.R. 11321, which cleared Congress on December 20) [left the
insulin cap
out](https://www.medicaldaily.com/insulin-act-35-cap-left-out-health-deal-482183), and [CBO's
estimate of it](https://www.cbo.gov/system/files/2026-12/Health_Care_Extenders_and_Improvement_Act.pdf)
has no line for the negotiation. So today's law is still what §2 describes.

## 2. The method

**The rule for inputs.** An input changes only where today's law, or a published result of
the negotiation program itself, replaces it. I do not refresh the others here, and §6 says
which ones and what I saw.

**Year by year.** `DrugPricingPolicy` gives an amount for each fiscal year, and the engine
books it, as it already does for the Social Security options. Negotiated prices and the
insulin cap start in January, so a fiscal year is three quarters of its own calendar year
and one quarter of the year before. A design with no stated start keeps its flat amount.

**The negotiation program.**

1. The first three rounds are counted as Medicare published them, with the manufacturer
   discounts that Medicare loses on a negotiated drug taken off:

   | prices from | drugs | saving, $B a year | on spending of |
   |---|--:|--:|--:|
   | [2026](https://cms.gov/files/document/fact-sheet-negotiated-prices-initial-price-applicability-year-2026.pdf) | 10 | 6.0 | 56.2 |
   | [2027](https://www.cms.gov/files/document/fact-sheet-negotiated-prices-ipay-2027.pdf) | 15 | 8.5 | 42.5 |
   | [2028](https://www.cms.gov/files/document/fact-sheet-negotiated-prices-ipay-2028.pdf) | 15 | 5.5 | 25.6 |

2. Every later drug saves what rounds two and three saved together: 14.0 on 68.1, or 20.6
   cents per dollar of spending before rebates. Later drugs look more like those two rounds
   than like the first, whose drugs already carried large rebates.
3. Spending on later drugs comes from the curve the module already fits to Medicare's own
   figures for the three rounds.
4. The federal budget gets 77.6% of the saving, as today.

**The pages.**

| page | what it scores after this lane |
|---|---|
| `insulin-cap-universal` | the cap for private insurance alone, from January 2028, as in S. 4189 |
| `drug-negotiation-expand` | the same expansion to 50 drugs a year, year by year, with step 2's saving. Nothing before 2029, the first year the law's own limit of 20 drugs applies |
| `drug-reference-pricing` | today's $80.1B a year less what the negotiation program saves in the same year. A negotiated price still has further to fall: the cap needs a cut of 61%, and the rounds so far cut prices by 22% to 45% |
| `drug-reform-comprehensive` | the two pages that remain new law together: the expansion and the private insulin cap |

The ids stay. The first and the last page get names that say what they now are, and the old
names keep working in links.

**Added December 26, before the code.** The private insulin cap costs the government tax:
premiums rise, and employer premiums are not taxed. The engine books every drug design as
spending, so the insulin page would say "More spending adds to deficits" about a score that
is all lost tax. That part is now booked as revenue, on the insulin page and in the package.
No score changes. In Build, the page's overlap label moves with it, from drug prices to
employer health insurance.

**What the texts will say.**

* The spending curve is flat in 2023 to 2025 dollars, and it gives too much to the smallest
  drugs. The first pushes the score down and the second pushes it up. I found no better
  published curve.
* Generic and biosimilar competitors, which take a drug out of the program, are not modeled.
  Neither is the wider exception for rare-disease drugs in the 2025 law (CBO: $8.8B over ten
  years).
* Medicare publishes its list of drugs for 2029 by [February 1,
  2027](https://www.cms.gov/files/document/negotiation-program-final-rule-timeline.pdf). An
  expansion passed after that would start later and save less.

## 3. Two new comparisons

| row | what is scored | compared with |
|---|---|---|
| `medicare_negotiation_2022_law` | the 2022 law's own program, FY2022–2031 | **−98.5**, CBO, [September 2022](https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf), Table 1, section 11001 |
| `insulin_private_2022` | the private-insurance cap from January 2023, FY2023–2032 | **+7.3**, CBO, [July 2022](https://www.cbo.gov/system/files/2022-07/INSULIN_Act.pdf), the private-insurance lines: 508 − (−6,779), $M |

* Neither figure is an input to the module, so both rows are Real-policy checks.
* The second is not like for like, and the row says so. That bill also set up certified
  insulins and barred rebates on them, which CBO said would raise premiums. I use it because
  CBO's estimate of the House bill does not separate private insurance from Medicare.
* The older insulin row (`universal_insulin_cap`, +11.4) keeps its own law and its flat
  amounts, so it stays at 7.0. It was never fitted.
* The two withdrawn rows stay withdrawn. Their published figures do not exist, and a new
  model figure does not change that. Today the average "with the withdrawn rows put back"
  reads their gaps live, although the site says it uses the gaps they had when they were
  withdrawn. This lane stores those two gaps (93.3% and 701.0%), so that a module change
  cannot move the figure.

## 4. What I had already seen

I read every source above before writing this, and I worked most of the results out from
published figures and today's curve before any code was changed:

* the 2022 law's program: 95.1 through 2031, 3.5% under CBO; 224 over FY2026–2035;
* the same without taking off the lost discounts: 130, and with the first round's saving on
  every drug: 70. So the choice in step 1 matters. I made it because the budget does lose
  those discounts, and I had seen all three totals when I wrote this;
* the expansion: −76.5; reference pricing: −577; the private insulin cap: +1.2 on the page's
  years and +1.5 on CBO's 2022 years, 80% under CBO's figure.

So the first row is a check of the method by someone who has seen the answer. It is also no
proof that the price cuts are right. CBO has since lowered the cuts it expects from about 50%
to a middle value of 37.5% ([July
2026](https://www.cbo.gov/system/files/2026-07/62549-Medicare-Part-D.pdf)) and raised its
projection of spending on the drugs that will be chosen, and it gives no new total. The row's
note says this.

Medicare does not say whether the first round's $6B has the lost discounts taken off. If it
has not, the law's program would save less than 95.

## 5. Predictions

* `insulin-cap-universal` +1.1 to +1.2; `drug-negotiation-expand` −75 to −78;
  `drug-reference-pricing` −575 to −579; `drug-reform-comprehensive` −74 to −77.
* `medicare_negotiation_2022_law` −94 to −96, 2% to 5% under. `insulin_private_2022` +1.4 to
  +1.5, 79% to 81% under.
* The Real-policy average goes from 29.4% over 48 to about 29.9% over 50. With the withdrawn
  rows put back it goes from 44.1% over 50 to about 44.0% over 52.
* The two withdrawn rows run the pages' methods on FY2025–2034, so their figures move too, to
  about −61 and −612.
* No other page and no other row moves. The 44 option checks, leave-one-out, the tuned group
  and the starting packages stay as they are.

## 6. Not done here

* **Newer figures for who pays for Part D.** MedPAC's March 2026 chapter would raise the
  federal share from 77.6% to about 81%. I noticed that this would bring the new row to 99.0,
  almost exactly CBO's figure, and I leave it for a change that refreshes the whole set.
* **Newer spending.** Part D spending before rebates was $281B in 2023, the module's base, and
  $351B in 2025. Reference pricing uses the 2023 base, and the page says so.
* **How much a private cap saves patients.** The module uses what patients paid in 2019 and
  2020. Manufacturers announced large cuts in insulin list prices in 2023.
* **Whether the withdrawn negotiation row comes back** with the FY2024 budget's $160B. That is
  the owner's decision, and it was put to the owner in PR #410.
* **The bills.** S. 1836 and S. 4189 end with this Congress on January 3, 2027. The legal
  notes are worded so that they stay true.

## 7. Steps

1. This plan.
2. The two inputs with their sources, the module, the engine and their tests.
3. The sources of the two new rows, then their first scoring, and the stored gaps.
4. The pages, their names and texts, the outside estimate (waiting for the owner's check) and
   a draft gap note.
5. Erratum, changelog, docs, Ask, export, website, outturn.

## 8. Outturn

*Written 2026-12-26, in this lane's last commit.*

### 8.1 Against the predictions

| | predicted | result |
|---|---|---|
| `insulin-cap-universal` | +1.1 to +1.2 | +1.16 |
| `drug-negotiation-expand` | −75 to −78 | −76.50 |
| `drug-reference-pricing` | −575 to −579 | −577.28 |
| `drug-reform-comprehensive` | −74 to −77 | −75.35 |
| `medicare_negotiation_2022_law` | −94 to −96, 2% to 5% under | −94.86, 3.7% under |
| `insulin_private_2022` | +1.4 to +1.5, 79% to 81% under | +1.45, 80.1% under |
| the Real-policy average | about 29.9% over 50 | 29.9% over 50 |
| with the withdrawn rows put back | about 44.0% over 52 | 44.0% over 52 |
| the two withdrawn rows | about −61 and −612 | −60.8 and −612.9 |
| every other page and row | does not move | does not move |

* **This is no evidence for the method.** I had worked most of these out by hand before the
  code (§4), so the table shows that the code does what the plan says.
* **Side by side with `main`.** All 44 option checks score what they scored, the tuning stress
  test prints the same output, and of the 61 proposals only these four moved, with and without
  economic feedback. The five starting packages hold the same policies at the same totals.

### 8.2 Where the plan is wrong or incomplete

* **The prices for 2028 cover 13 drugs, and §2's table says 15.** Medicare first chose 15 new
  drugs and put Tradjenta, which has a price from the second round, up for a new negotiation.
  Botox has left the list under a court order. Xeljanz and Xolair have no price, because a
  competing version is on the market. That leaves 12 new drugs and Tradjenta, and the $5.5B on
  $25.6B is for those 13 ([CMS's fact
  sheet](https://www.cms.gov/files/document/fact-sheet-negotiated-prices-ipay-2028.pdf)). The
  calculator still counts 40 drugs by 2028, as the law allows. With the 37 there are, the
  expansion would read −77.4, reference pricing −574.8 and the 2022 law's row −95.6.
* **The 2024 budget's $160B needs the budget's own years.** The first text of the page said that
  the new score is about half of it, which set FY2026–2035 beside FY2024–2033. Over the budget's
  years the design saves $46.2B, 29% of its figure. The page and the methodology say that now.
* **A score can be too small for the page's decimals.** The insulin cap printed as 0.000% of GDP
  and 0.0% of net interest. Both now read "less than".
* **The insulin page and its comparison start in different years.** The bill that CBO scored had
  its cap from January 2023, so the comparison starts there and the page starts in 2028. A test
  that compares every page with its row field by field found that the page did not say so. The
  page says it now.
* **The new insulin row is the fourth that is more than a factor of two off.** `VALIDATION.md`
  said that nearly every tested row is within a factor of two, and a test allowed three
  exceptions. The sentence now gives the count, 90 of 94, and the test recomputes it.

### 8.3 What I built that the plan does not spell out

* **The engine.** A design that gives an amount for each year can now also say how much of it is
  tax. The older insulin row is split the same way, $1.5B of lost tax and $5.5B of spending, and
  its total is what it was.
* **Reference pricing together with an expansion.** A design with both takes off what the wider
  negotiation saves too. No page uses that.
* **Build.** The insulin cap's list price goes from CBO's +$11.4B, Medicare included, to its
  +$7.3B for private insurance.
* **What waits for the owner.** The +$7.3B is in the file of outside estimates as "waiting for a
  check", and the gap note for the new insulin row is a draft. The negotiation row stays
  withdrawn.

### 8.4 Left for later

* Everything in §6.
* **Better evidence on the private cap.** CBO's figure is five times the calculator's. A place to
  start is [KFF's data](https://www.kff.org/private-insurance/issue-brief/exploring-insulin-cost-sharing-caps-for-patients-with-private-coverage/)
  on what people with employer coverage paid for insulin in 2023.
* **The spending curve for the smallest drugs,** which puts 390 drugs above everything Medicare
  spent on drugs in 2024.
* **The CSV on a proposal page has no spending column,** although the page's table has one when a
  proposal changes both taxes and spending. The package is such a page, and so are the IRS ones.
