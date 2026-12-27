# A 4% tax on stock buybacks

Written on 27 December 2026, before any score of the new page. This is the last of
the six proposals in `planning/ROADMAP.md` that the new Congress may debate.

## 1. What is missing

**No page has this proposal, and no part of the calculator knows the tax.** Since 2023
a company listed on a stock exchange has paid 1% of what it spends on buying back its
own shares, after taking off the shares that it issues in the same year (section 4501
of the tax code, from the 2022 Inflation Reduction Act).

## 2. The proposal

The [Stock Buyback Accountability Act of
2026](https://www.democrats.senate.gov/imo/media/doc/stock_buyback_accountability_act.pdf)
(Sen. Schumer, with Sens. Wyden and Warren) makes two changes.

1. The rate goes from 1% to 4%, for repurchases after the day on which the bill becomes
   law.
2. Shares that a company gives to its top executives, and to other people whom it pays
   more than $1 million in a year, no longer reduce the amount that is taxed.

**The page prices the first change, from January 1, 2027**, the start that the other
pages for the new Congress have. It does not price the second. I found no figure for
the shares that those people get. The page says that this part is left out and that it
would raise more. For scale: each $10 billion a year of such shares would add $0.4
billion of tax a year before any response.

## 3. The method

New module `fiscal_model/buyback_tax.py`.

**What companies buy back.** CBO projects the receipts of today's tax for every fiscal
year (`rev_excise_stock_buybacks`, February 2026): $8.3 billion in 2026, $10.5 billion in
2035, $10.9 billion in 2036. Divided by 1%, that is the amount of buybacks that is taxed.
CBO lets it grow with the income of corporations
([report 61945](https://www.cbo.gov/system/files/2026-07/61945-excise-tax.pdf), page 8).
What CBO projects a tax to collect is an input here, as on the corporate pages.

**When it is paid.** A company pays with its return for the first full quarter after its
tax year ends. For a calendar year that is April 30 of the next year ([regulation of July
3, 2024](https://www.govinfo.gov/content/pkg/FR-2024-07-03/html/2024-14426.htm)). So a
fiscal year brings the tax on the buybacks of the calendar year before it, and a change
that begins in January 2027 brings nothing before fiscal year 2028. I count every company
as if its tax year were the calendar year. Some large ones end theirs in January, June or
September, so the first year of the change comes out a little too high.

**How much less companies would buy back.** One study of the 1% tax uses monthly data and
compares companies that the tax reaches more and less. It finds that they bought back 5%
to 10% less once the tax was in force ([Bargeron, Bonaime, Guo, Moore, Obernberger and Zhou
2024](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4981522)). I take the middle,
7.5%, and give every further point the same effect: 0.925 × 0.925 × 0.925 = 0.791, so
companies would buy back 21% less at 4% than they do at 1%. Two things in this are
assumptions: that the second, third and fourth points work like the first, and that the
effect lasts. The evidence on both is mixed.

- [Autore, Barnes, Clarke and Schrowang
  2025](https://ideas.repec.org/a/eee/corfin/v95y2025ics092911992500149x.html) find a
  larger fall for the average company, about 25% from 2022 to 2023.
- [A 2026 conference
  paper](https://aaahq.org/portals/0/documents/meetings/2026/ATA/3.03%20-%20Corporate%20Tax%20Planning%20Under%20the%20Stock%20Repurchase%20Excise%20Tax.pdf)
  finds buybacks below their 2022 level in 2023 and 2024 and no clear difference in 2025.
- S&P wrote in March 2025 that the 1% had not affected buybacks as a whole
  ([release](https://press.spglobal.com/2025-03-19-S-P-500-Q4-2024-Buybacks-Increase-7-4-and-2024-Expenditure-Sets-New-Record-by-Increasing-18-5-Earnings-Per-Share-Increases-from-Buybacks-Decline-for-the-Quarter,-as-Q1-2025s-Impact-is-Expected-to-Increase?asPDF=1)).

The plan's outcome gives the score with 5%, with 10% and with no response.

**Where that money goes.** The study with monthly data finds that dividends rose, by less
than buybacks fell, and that companies kept more cash. For the size I take the Tax Policy
Center's estimate for this tax: a 1% rate raises dividends by about 1.5% ([Matheson and
Brosy 2021](https://www.taxpolicycenter.org/taxvox/1-buyback-tax-could-lead-higher-dividend-payouts)),
again for every further point. To turn that into dollars I need dividends beside taxed
buybacks. In the twelve months to September 2025 the companies of the S&P 500 paid $664.9
billion in dividends, and S&P puts their buyback tax at 0.40% of operating earnings of
$2,164.6 billion ([release of December 18,
2025](https://press.spglobal.com/2025-12-18-S-P-500-Q3-2025-Buybacks-Post-Modest-6-2-Gain-to-249-0-Billion-After-Declining-20-1-Amidst-Uncertainty-in-Q2-Q4-2025-Expenditures-Expected-to-Post-Similar-Growth,-As-2025-Anticipates-a-Record-1-Trillion)).
That is $866 billion of taxed buybacks, so 77 cents of dividends for each dollar.

A dollar paid as dividends brings 7.2 cents more income tax than a dollar of buybacks
([Brosy and Rosenthal
2024](https://www.taxpolicycenter.org/sites/default/files/publication/165800/what_is_the_us_tax_advantage_of_stock_buybacks_over_dividends.pdf),
table 3: Americans who owe tax hold 28% of the stock, foreigners 32%, and the rest is in
accounts that pay nothing). It is counted in the year of the dividends. The part that
companies keep as cash brings no tax in this method, although some of it would be paid
out later.

**What it does to other taxes.** CBO and the Joint Committee count a change in an excise
tax after an offset, because the money it takes is no longer income that the income and
payroll taxes reach. What is left is about three quarters. CBO's report lists this tax
among the excise taxes, makes no exception for it, and gives as its example the new tax on
money sent abroad, which is no more a part of the price of goods than this one (page 9). I
use the Joint Committee's percentages by year, the ones under the tariff pages
(`data_files/trade/income_payroll_offset_path.csv`). The case for the offset is weaker here
than for a tax on gasoline. Companies cannot deduct this tax, and they pay it out of
profits that have been taxed already. The outcome gives the score without the offset as
well.

**Not in the method:** buybacks moved ahead of the start, more shares issued to bring the
taxed amount down, buybacks that the final regulations of November 2025 took out of the
tax if CBO's projection does not know them, and any effect on investment.

## 4. What I already know from outside

- **Two figures from memory.** The Treasury put nearly the same change at about $238 billion
  for 2024 to 2033 (budget of March 2023) and at about $166 billion for 2025 to 2034 (budget
  of March 2024). I have not opened either for this plan.
- **Titles of estimates that I have not opened:** Penn Wharton (January 2025, and a brief of
  March 2023), a report from October 2024 on the Joint Committee's estimates of a candidate's
  tax plans, and Tax Foundation's pages.
- **How collections compare with projections so far.** The Joint Committee expected $7.9
  billion for fiscal year 2024. The IRS counted $4.5 billion
  ([report](https://www.jdsupra.com/legalnews/taxation-representation-sept-2025-3-9290344/)).
  CBO's report shows $8.5 billion for 2025. The payments for 2023 were due on October 31,
  2024 and those for 2024 on April 30, 2025, so both fell in fiscal year 2025, and I cannot
  tell from CBO's report whether its figure holds one year of buybacks or two.

By hand, three times CBO's receipts for fiscal years 2028 to 2035 is $225 billion before the
offset and about $170 billion after it. Each of the two figures from memory lies near one of
these, so they cannot tell me which rule is right. I follow CBO's.

## 5. What I expect

Billions, fiscal years 2026 to 2035. Minus lowers the deficit. These come from arithmetic by
hand on the method above, before the module exists.

| | Expected |
|---|--:|
| The page | −165 to −125, about −145 in the middle |
| Fiscal years 2026 and 2027 | nothing but the tax on added dividends, under −3 |
| With a response of 5% for each point | about −160 |
| With a response of 10% for each point | about −130 |
| With no response | about −170 |
| Without the offset | about −185 |

No other page and no comparison moves.

## 6. The comparison

The target is chosen by this order, which I write down before I open any of them. The first
one that prints a ten-year amount for a rate of 4% by itself is the target: the Joint
Committee or CBO, then the Treasury, then Penn Wharton, then Tax Foundation, then anybody
else. Within one source the newest counts. The others that I find go into this plan with the
calculator's figure on their years.

The comparison runs on the document's own years and start, with CBO's projection of February
2026, because no older edition in the repository gives this tax a line of its own. If the
document covers more than the rate, the row says so. I expect the calculator to come out
below the published figure, by 10% to 40%. The response is large, and the Treasury's two
figures from memory are both above what I expect here.

## 7. Steps

1. This plan.
2. The module and its first score, written down here.
3. Open the outside estimates and set each beside the calculator's figure.
4. The page, the comparison, the texts, the documents and the tests.
5. The export and the outcome.

## 8. The first score, written down before any outside estimate was opened

27 December 2026, 16:48 UTC. Billions, fiscal years 2026 to 2035. Minus lowers the deficit.

| | Expected | First score |
|---|--:|--:|
| **The page: 4% from January 1, 2027** | −165 to −125 | **−144.7** |
| Three times CBO's receipts, before anything is taken off | −225 | −225.0 |
| Fewer buybacks | | +62.6 |
| Lower income and payroll taxes | | +39.5 |
| Income tax on added dividends | | −21.7 |
| Fiscal year 2027 | under −3 | −2.2 |
| With a response of 5% for each point | about −160 | −159.6 |
| With a response of 10% for each point | about −130 | −130.5 |
| With no response | about −170 | −170.3 |
| Without the offset | about −185 | −184.2 |
| Without either | | −225.0 |

By fiscal year, from 2026: 0, −2.2, −16.5, −16.5, −16.9, −17.3, −17.8, −18.4, −19.1, −19.9.

The method stays as section 3 has it, whatever the outside estimates say.

## 9. The outside estimates, opened after the first score was committed (`499e9ce2`)

Billions. All of them raise revenue, so the signs are left out. The last column is the
calculator with the method of section 3, on the years and with the start of each document.

| Who, and when | Years | Published | The calculator |
|---|---|--:|--:|
| Joint Committee, 2024, for the President's 2025 budget | 2025 to 2034 | 79 | 170.3 |
| [Treasury, March 2024](https://home.treasury.gov/system/files/131/General-Explanations-FY2025-Table.pdf), the same proposal | 2025 to 2034 | 166.0 | 170.3 |
| [Tax Foundation, 2024](https://taxfoundation.org/research/all/federal/biden-budget-2025-tax-proposals/) | 2025 to 2034 | 78.9 | 170.3 |
| [Penn Wharton, May 2024](https://budgetmodel.wharton.upenn.edu/p/2024-05-22-president-bidens-fy2025-budget-proposal/) | 2025 to 2034 | 129 | 170.3 |
| [Penn Wharton, January 2025](https://budgetmodel.wharton.upenn.edu/estimates/2025-01-13-raise-the-excise-tax-rate-on-stock-repurchases/doc.pdf) | 2026 to 2035 | 246.4 | 160.7 to 174.2 |

- **The Joint Committee's figure** is printed second hand. CBO's [analysis of the 2025
  budget](https://cbo.gov/system/files/2024-10/60438-APB.pdf) (page 5) says that the Joint
  Committee's estimate was $87 billion below the Administration's, whose table prints $165,966
  million. [CRFB](https://www.crfb.org/sites/default/files/media/documents/CRFB_US%20Budget%20Watch%202024_The%20Fiscal%20Impact%20of%20the%20Harris%20and%20Trump%20Campaign%20Plans_Final_10062024.pdf)
  (page 32, note 16) gives it as $79 billion for fiscal years 2025 to 2034. No reason for the
  difference is given. I could not open a table of the Joint Committee's own.
- **The budget's proposal** covers buybacks after December 31, 2023, and has a second part: it
  extends the tax to purchases by a company's foreign subsidiaries. The bill of 2026 does not
  have that part.
- **Tax Foundation** writes that its figure leaves out a move from buybacks to dividends.
- **Penn Wharton's January 2025 figure** does not say when the tax starts. The two numbers in the
  last column are for a start in January 2026 and in January 2025. Its amounts are close to three
  times CBO's receipts ($250.5 billion for a start in 2026), which is what this method gives with
  no response and no offset. An [earlier
  brief](https://budgetmodel.wharton.upenn.edu/p/2023-03-09-the-excise-tax-on-stock-repurchases/)
  (March 2023) had $265 billion for 2023 to 2032 and says that the effects of the response are
  small.
- **The bill** is S. 4796, introduced on June 16, 2026 ([Congressional
  Record](https://www.govinfo.gov/content/pkg/CREC-2026-06-16/html/CREC-2026-06-16-pt1-PgS2820.htm)).
  I found no score of it by the Joint Committee.

**The published figures are a factor of three apart.** Mine lies between them and close to the
Treasury's. That is no evidence that the method is right. The Treasury does not say what it
assumed, and the Joint Committee's figure for the same proposal is half of it.

For the calculator's figure in 2025 I need one number that CBO's February 2026 projection does
not have, the receipts of fiscal year 2025. I take $8.5 billion from CBO's report of July 2026
(figure 2). If that amount holds the payments for two years, the 170.3 is about 7 too high.

## 10. The target

Section 6 says that the first in the order "that prints a ten-year amount for a rate of 4% by
itself" is the target, and also that the row says so if the document covers more than the rate.
Read strictly, the first part passes over the Joint Committee and the Treasury, whose line
includes the foreign subsidiaries, and lands on Penn Wharton, with the calculator 29 to 35%
below it. Read with the second part, it is the Joint Committee, and the calculator is 116%
above it.

**The target is the Joint Committee's $79 billion.** It is the official scorer, it is first in the
order, and it is the reading that makes the calculator look worse. The row says that the
proposal has a second part and that the figure is second hand. The page shows all five
estimates with the calculator's figure on the years of each.

What I expected in section 6, a gap of 10% to 40% with the calculator below, was wrong in size
and in direction.

## 11. Outcome (December 27, 2026)

The page `stock-buyback-tax-4pct`, its comparison `jct2024_buyback_tax_4pct`, the section in the methods
document and the one on the Methods page are built. The score is the first one, −$144.7 billion over
FY2026–2035, and −$163.3 billion with economic feedback. The method of section 3 did not change after
the outside estimates were opened.

**Against what was expected.** The page's own figures are all inside the ranges of section 5 or within
a billion dollars of the amounts by hand. The comparison is not. I had expected the calculator to come
out 10% to 40% below the published figure, and it is 115.6% above it. Apart from the withdrawn ones, no
comparison has a larger gap.

**What section 10 promised and the page does not have.** The page was to show all five estimates with
the calculator's figure on the years of each. It names all five in its limits, with the calculator's
$170 billion on the terms of the four for the 2025 budget. A table of outside estimates comes from the
repository's one ledger, where a new figure stays off the site until the owner has checked it. The
five are in it and wait for that.

**Two slips above.** Section 9 says that the budget's second part extends the tax to purchases by a
company's foreign subsidiaries. The Treasury's text is about foreign companies: when a foreign
subsidiary of their American business buys their shares, that would be taxed as well. And section 8 has
130.5 for a response of 10% a point. The amount is 130.49, so the page says $130 billion. Its first draft
had $131 billion, and the new test of the page's figures found it.

**What the published figures imply.** In August 2022 the Joint Committee expected the 1% tax to bring
$8.6 billion a year over fiscal 2025 to 2031
([JCX-18-22](https://www.sikich.com/wp-content/uploads/2022/08/Inflation-Reduction-Act-Reformulated-Build-Back-Better-JCT-Summary-of-Estimated-Revenue-Impact-of-Bill.pdf)).
Its figure for three more points is $7.9 billion a year. With this method that takes 54% fewer buybacks
at 4% than at 1%, where the calculator has 21%. Penn Wharton's $129 billion takes 36% fewer, and the
Treasury's $166 billion 22%. Fewer buybacks to begin with would do the same. None of the documents
says what it assumes, so the page and the draft note say that and no more.

**The averages.** The one row takes the real-policy checks from 25.4% over 61 to 26.8% over 62. Its note
on the gap is a draft until the owner merges the pull request that quotes it. No score of another page
moved.

**Left for later.**

- What companies do now that the tax has been in force for four years. The study is from 2024, and the
  receipts for that year were below what the Joint Committee had expected.
- Whether CBO's $8.5 billion for fiscal 2025 holds one year of payments or two. If it holds two, the
  calculator's figure in the comparison is about 7 too high.
- The shares given to top executives and highly paid employees, for which I found no figure.
- Who pays. It needs a published split by income.
- If the Joint Committee scores S. 4796, that score belongs on this page.
