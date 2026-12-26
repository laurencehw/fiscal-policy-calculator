# Lane REVIEW-SALT-method: count the people who would itemize

*Pre-registered 2026-12-26 against `claude/dynamic-borrowing-term` @ `860bcd35` (PR #420), in
this lane's first commit, before any module, scenario, target or page was edited. The outturn
is appended at the end, in the last commit.*

## 1. What is wrong today

Two live pages and four comparisons price the deduction for state and local taxes (SALT) with
one method. $B over ten years, minus lowers the deficit:

| page or row | years | today | published figure | gap |
|---|---|--:|--:|--:|
| `salt-cap-repeal` (page) | FY2026–2035 | +740.3 | its row is the next line | |
| `salt_cap_repeal_current_law` | FY2027–2036 | +786.5 | +916.3, Tax Foundation, 2027–2036 | 14.2% under |
| `salt-cap-40k-permanent` (page) | FY2026–2035 | +119.3 | I found none | |
| `pl119_21_salt_cap_40k` | FY2025–2034 | −645.6 | −946.2, Joint Committee, FY2025–2034 | 31.8% under |
| `repeal_salt_cap` | FY2026–2035 | +806.4 | +1,169.0, Penn Wharton, FY2025–2034 | 31.0% under |
| `eliminate_salt` | FY2026–2035 | −1,077.9 | −1,621.0, CBO, FY2025–2034 | 33.5% under |

* **People who would start to itemize are missing.** The method counts the taxes of returns that
  itemized in 2023. Among returns with incomes of $500,000 to $1 million, 52% itemized that
  year. In 2017, the last year without a cap, 94% did.
* **The amounts are old.** The taxes of 2023 are counted as those of the first scored year, and
  they grow 3% a year from there, a rate with no source. CBO has income per return 19% higher in
  2026 than in 2023.
* **A response of 5% is added,** and I found no source for its size.
* **The value of the deduction is rough.** Each income class takes the married couple's tax rate
  at the bottom of the class. The alternative minimum tax (AMT), which takes the deduction back,
  is left out.
* **The two older rows run on other years and other tax rates than their figures.** Penn
  Wharton's and CBO's figures cover FY2025–2034. CBO's is measured on the law that would have
  applied if the 2017 law had ended, with higher rates and more than twice as many itemizers.
* **The row for the 2025 law leaves out 2025.** The law raised that year's cap from $10,000 to
  $40,000, which costs money. The Joint Committee's line covers tax years that begin after
  December 31, 2024, so its total includes that cost.

The first two push the figures down and the third pushes them up.

## 2. The method

**Who itemizes.** The repository already holds two IRS tables for tax year 2023. Table 1.2 has
returns, incomes, itemized deductions and standard deductions by filing status. Table 2.1 has
state and local taxes before and after the cap. For each of 15 income classes from $15,000 up,
and each of the four filing statuses:

1. Incomes inside the class follow the spread that the class's own count and total imply
   (`class_density.py`, which the rate pages use).
2. A return's state and local taxes are a share of its income. The share is lognormal, with the
   same center and spread for all four statuses of a class.
3. Its other itemized deductions are a second lognormal share, with its own center and spread for
   each status, and independent of the first.
4. It itemizes when the taxes it may deduct plus its other deductions are more than its standard
   deduction.

A class has ten parameters. They are the ones for which the itemizers and the amounts they
itemize come out as in Table 1.2, status by status, and the taxes paid and allowed as in Table
2.1. That is ten equations. From $30,000 up to $1.5 million they hold exactly. Below $30,000 they
miss by up to 8%. Above $1.5 million nearly everybody is over the cap, so the tables no longer
show how much the taxes vary. There I keep the spread found between $1 million and $1.5 million,
and the taxes allowed come out 1% to 2% too high. Returns under $15,000 are left out. They hold
0.5% of the taxes.

**What the deduction is worth.** The calculator works out each return's income tax with a
deduction for state and local taxes under a given cap, and again without one. The tax has the
rate schedule of the filing status, the average standard deduction that people of the class and
status claim (it includes the extra amounts for age), the lower rates on gains and dividends, the
deduction for business income, the AMT, and the limit on itemized deductions in the top bracket.
Under the older law it has that law's personal exemptions and its limit on itemized deductions.
The amounts for each year come from CBO's table of tax parameters. The difference, added up over
returns, is the cost of the deduction. **A score is the difference between two such costs,** one
for each cap.

**Other years.** Incomes, state and local taxes and other deductions all grow with CBO's
projection of income per return, and returns with its projection of returns.

**No response is added.** CBO says that people and states would respond, and in which direction,
but I found no size for it. One thing the 5% stood for is now worked out: people who start to
itemize can deduct their mortgage interest and gifts too.

**Booking.** A tax year is booked in the fiscal year with the same number, as on the rate and
credit pages. CBO and Penn Wharton book about half of a year's change in the next fiscal year. On
the same yearly effects my ten-year figures come out about 7% larger than theirs. That flatters
three rows that I expect to come out low, and their texts will say so.

## 3. The law and the incomes behind each score

| score | tax years | CBO's incomes of | the rest of the law | cap before → after |
|---|---|---|---|---|
| `salt-cap-repeal` | 2026–2035 | February 2026 | today's | today's path → none |
| `salt-cap-40k-permanent` | 2026–2035 | February 2026 | today's | today's path → the raised cap kept after 2029 |
| `salt_cap_repeal_current_law` | 2027–2036 | February 2026 | today's | today's path → none |
| `pl119_21_salt_cap_40k` | 2025–2034 | January 2025 | today's | $10,000 in 2025, then none → today's path |
| `repeal_salt_cap` | 2025–2034 | June 2024 | the 2017 law, kept after 2025 | $10,000 → none |
| `eliminate_salt` | 2025–2034 | June 2024 | the 2017 law, ended after 2025 | $10,000 in 2025, then none → no deduction |

* Today's path is $40,000 in 2025, up 1% a year through 2029, less 30% of income above $500,000
  (also up 1% a year), never under $10,000, and $10,000 for everybody from 2030. A separate
  return gets half of each amount.
* The Joint Committee's lines add up to its total for the whole law. So its line for the cap is
  measured with the law's other changes in place, and the row uses today's amounts for them.
* [CBO's option](https://www.cbo.gov/budget-options/60939) takes effect in January 2025. Penn
  Wharton's repeal starts in 2025 too. Both rows move onto FY2025–2034, their published years.
* CBO's February 2024 volume of incomes is not on file. June 2024 is the closest one.

Nothing else moves: Build's list prices, the archived 2017-law page without its SALT cap (it
carries Penn Wharton's path), the 44 option checks and the starting packages stay as they are.
The "Who pays" tables keep their shares and follow the new totals.

## 4. What I had seen before writing this

### 4.1 Published scores

All the figures in §1, and also:

* Penn Wharton's [yearly path](https://budgetmodel.wharton.upenn.edu/issues/2024/2/8/lifting-the-salt-cap-budget-effect)
  for its $1,169B, from 49 in 2025 and 102 in 2026 to 149 in 2034, and its $197B for the same
  repeal when the cap ends after 2025;
* CBO's yearly path for its $1,621B, from 8.8 in 2025, 89.2 in 2026 and 166.9 in 2027 to 220.0 in
  2034, and its $3,423.5B for ending all itemized deductions;
* Tax Foundation's $207.2B for [ending the
  deduction](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction/)
  on today's law;
* the Joint Committee's $1,253.4B, from 2017 (JCX-46-17), for ending the deduction except for
  business taxes.

### 4.2 The test version

I built the method as a test version first and ran it on counts and costs that are not scores of
a proposal. No constant was fitted to any of them.

| check | test version | published |
|---|--:|--:|
| itemizers in 2017, predicted from 2023 | 47.4 million | 47.1 million, IRS |
| their state and local taxes | $617B | $624B, IRS |
| itemizers in 2015, 2021 and 2022 | 43.8, 17.6 and 16.4 million | 44.6, 14.8 and 15.3 million, IRS |
| cost of the deduction in 2017, without a cap | $92B | $101B for fiscal 2017, [Joint Committee](https://www.everycrsreport.com/files/2026-12-08_R46246_85400334186bad6117d99020044a170051784d19.html) |
| cost of today's deduction, fiscal 2026–2030 | $271B | $281B, [Joint Committee](https://www.jct.gov/getattachment/ad090bc6-988c-4aaa-ad6f-f067db5a6104/x-56-26.pdf) |
| itemizers on today's law in 2026, 2030 and 2035 | 25.4, 14.8 and 15.8 million | 21.9, 22.6 and 28.0 million, CBO |
| itemizers in 2026 if the 2017 law had ended | 58.4 and 61.8 million | 57.8 and 56.2 million, CBO (June 2024, January 2025) |
| what they deduct in 2026 | $2.0 and $2.1 trillion | $2.4 trillion in both |
| AMT in 2017 | $29B | $37B, IRS |
| AMT in 2026 if the 2017 law had ended | $50B and $54B | $83B and $76B, CBO |

So the method is good at the count of itemizers in 2017 and at the cost of today's deduction. Its
weak spots:

* CBO expects many more itemizers after 2029 than the method does. In its projection itemized
  deductions grow 6.7% a year from 2030 to 2035, and incomes 3.7%. In the method they grow
  together.
* Under the older law its AMT is a fifth to two fifths too small, which makes the uncapped
  deduction look worth more.
* 2023's taxes leave out what businesses pay for their owners, a way around the cap that many
  states offer. For lifting the cap today that is right, because those taxes are deducted
  already. For ending the deduction under the older law it makes the figure too small. People
  over the cap may also have listed less than they paid.
* The older law's deduction for unreimbursed work expenses is missing, so too few people itemize
  for other reasons.

### 4.3 Choices I made while testing

* **The two shares are independent.** With a correlation of 0, 0.2, 0.4 and 0.6 inside a class,
  an earlier version predicted 48.4, 42.0, 36.9 and 32.8 million itemizers for 2017. The IRS
  counted 47.1.
* **Everything grows with income.** Raising the other deductions to match CBO's amounts instead
  gave $267B for today's deduction over fiscal 2026–2030, and matching its count of itemizers
  $266B, where the simple rule gave $273B at that stage. I keep the simple rule. The outturn will
  give each score with CBO's amounts as a second reading.
* **Two new rules for gifts are left out.** Since 2026 itemizers deduct only gifts above 0.5% of
  their income, and people who do not itemize may deduct up to $1,000, or $2,000 for a couple. In
  a rough test the two rules took the cost of today's deduction over fiscal 2026–2030 from $270B
  to $231B, further from the Joint Committee's $281B. For lifting the cap I printed only the
  ratio with and without the rules: the cost is 1% to 6% lower with them. The texts will name
  them.
* **The spread above $1.5 million** does not change the cost of today's deduction.
* **People per return,** which matter for the older law's personal exemptions only, come from the
  IRS file for 2017: 3.00 on a joint return, 2.87 for a head of household, 1 otherwise.

### 4.4 Results that fall out of the checks

* **Ending today's deduction** would raise what it costs, $344B over 2027–2036 in the test
  version. Tax Foundation's figure is $207.2B. No page and no row scores that proposal. Build
  lists Tax Foundation's figure.
* **Keeping the raised cap** costs what the deduction loses when the cap falls. The test version
  has $62.4B for 2029 and $21.4B for 2030. The Joint Committee's yearly figures show a drop of
  about the same size. So the prediction for `salt-cap-40k-permanent` is not blind.
* **An earlier guess for `salt-cap-repeal`:** today's score, raised by the ratio of the Joint
  Committee's cost of the deduction to the calculator's own, would be a bit over $1,000B.

I have computed no other score with the new method.

## 5. Predictions

| score | today | prediction | against its published figure |
|---|--:|--:|---|
| `salt-cap-repeal` | +740.3 | +850 to +1,200 | |
| `salt_cap_repeal_current_law` | +786.5 | +900 to +1,270 | 2% under to 39% over |
| `salt-cap-40k-permanent` | +119.3 | +250 to +310 | |
| `pl119_21_salt_cap_40k` | −645.6 | −650 to −1,000 | 31% under to 6% over |
| `repeal_salt_cap` | +806.4 | +850 to +1,200 | 27% under to 3% over |
| `eliminate_salt` | −1,077.9 | −1,150 to −1,600 | 29% to 1% under |

* The bands come from the published figures. Penn Wharton's path, less what the higher
  cap already costs in 2026 to 2029 by the Joint Committee's figures, gives about $1,120B for the
  page's years. Tax Foundation's figure moved back a year gives about $860B.
* The Real-policy average goes from 29.9% to between 27.7% and 30.2%, over the same 50 rows.
* Leave-one-out moves only through `repeal_salt_cap` and `eliminate_salt`.

**Two checks I have not read.** Both are costs of the deduction, and I will open them after this
commit:

1. the Joint Committee's December 2024 list
   ([JCX-48-24](https://www.jct.gov/publications/2024/jcx-48-24/)), fiscal 2026 to 2028, on the law
   that would have ended the cap after 2025. I expect the method to be 5% to 30% under, for the
   reasons in §4.2;
2. Treasury's [list for fiscal
   2028](https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2028.pdf), the years after
   2030 on today's law. Treasury has had smaller amounts than the Joint Committee ($17.4B against
   $21.5B for 2019), so I expect the method to be above it, by up to 40%.

**What happens if something misses.** The new method stays, because it counts people that the old
one leaves out, whatever that does to a row. A row outside its band gets a line in the outturn. A
check outside its range goes into the page's limitations too. Nothing is scaled to a published
score or to a cost, and no input moves after the first score. If the module does not give the test
version's figures in §4.2, I look for the fault before I score anything.

## 6. Not done here

* **The States page.** It keeps its own method and tax year 2022's amounts, and gets a sentence
  that says it counts only people who itemized in 2022.
* **Who pays.** The split of both pages still comes from the household file, which is 6.9 share
  points off the Joint Committee's table. The new method gives the cost by income class, so it
  could take over in the lane on that file.
* **The fiscal-year split** of income-tax changes. It belongs to all rate, credit and deduction
  pages together.
* **Mortgage interest and gifts.** The same method could price limits on both.
* **A score for ending the deduction** on today's law.

## 7. Steps

1. This plan.
2. The IRS file for 2017, the fitted parameters as a file with the script that makes them, and
   the module with its tests. The checks in §4.2 become tests.
3. The two unread checks.
4. The law, incomes and years of each row, declared in one commit and scored in the next.
5. The pages, the rows' texts, the gap notes as drafts, and a section on the Methods page.
6. Erratum, changelog, docs, Ask, export, website, outturn.

## 8. The two unread checks

*December 26, 2026, with the module committed (`ec57ed00`) and before any proposal is scored
with it.*

**1. The Joint Committee's December 2024 list.** Read
([PDF](https://www.jct.gov/getattachment/765709fb-9a4b-430a-8f9e-4d342ec97f7e/x-48-24.pdf), Table 1,
report p. 31). It has one line for all nonbusiness state and local taxes, on CBO's February 2024
revenue baseline and law through November 1, 2024. The method uses the incomes in CBO's June 2024
update.

| Fiscal year | 2026 | 2027 | 2028 | Three years |
|---|--:|--:|--:|--:|
| The Joint Committee | $144.7B | $197.1B | $208.5B | $550.3B |
| The method | $125.1B | $165.6B | $172.3B | $463.0B |
| Gap | 13.5% under | 16.0% under | 17.3% under | 15.9% under |

I expected 5% to 30% under, so it is inside.

**2. Treasury's list, a change of source.** I cannot read the edition named in §5. The text of its PDF
reaches me only as far as row 44 of Table 1, before the state and local rows, and its workbook
arrives as binary data. I use the edition before it instead, for fiscal 2027
([workbook](https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2027.xlsx)), which the
repository already holds for the Budget page. It covers fiscal 2026 to 2035. I have not opened its
state and local rows. The expectation stays as it was: the method above Treasury in fiscal 2031 to
2035, by up to 40%. The method's figures for those years are $21.7B, $22.2B, $22.8B, $23.4B and
$24.1B.

**2, read, after the note above was committed (`1b9984eb`).** Table 1 has two rows: property tax on
owner-occupied homes, and all other nonbusiness state and local taxes. Each is priced with the
other one still in the law. The two share one cap, so together they fall well short of the whole
deduction. I added them first ($69.6B for 2031 to 2035, with the method 64% above) and then
found footnote 5, which prints the cost of both at once. That is what the method prices, so it is
the figure to compare.

| Fiscal year | 2031 | 2032 | 2033 | 2034 | 2035 | Five years |
|---|--:|--:|--:|--:|--:|--:|
| Treasury, both at once | $21.4B | $23.7B | $24.8B | $26.0B | $27.1B | $123.1B |
| The method | $21.7B | $22.2B | $22.8B | $23.4B | $24.1B | $114.2B |
| Gap | 1.3% over | 6.4% under | 8.1% under | 10.0% under | 11.2% under | 7.2% under |

I expected the method above Treasury by up to 40%, so this misses, on the other side. Treasury's
cost grows 6.1% a year over these years and the method's 2.7%. §4.2 has the same difference
in CBO's count of people who itemize, which rises from 22.6 million to 28.0 million between 2030
and 2035 where the method goes from 14.8 to 15.8 million. As §5 says, it goes into the page's
limitations.

Two readings I had not registered: in fiscal 2026 to 2029 the method gives $238.9B, 24% above
Treasury's $193.2B and 3% under the Joint Committee's $246.9B. Nothing in the method
changes.

## 9. Outturn

*Written 2026-12-26, in this lane's last commit.*

### 9.1 Against the predictions

$B over ten years.

| score | predicted | first run | against its published figure | was |
|---|---|--:|---|---|
| `salt-cap-repeal` (page) | +850 to +1,200 | **+1,175.4** | | |
| `salt-cap-40k-permanent` (page) | +250 to +310 | **+286.6** | | |
| `salt_cap_repeal_current_law` | +900 to +1,270 | **+1,278.7**, above | 39.5% over Tax Foundation | 14.2% under |
| `pl119_21_salt_cap_40k` | −650 to −1,000 | **−957.3** | 1.2% over the Joint Committee | 31.8% under |
| `repeal_salt_cap` | +850 to +1,200 | **+1,207.5**, above | 3.3% over Penn Wharton | 31.0% under |
| `eliminate_salt` | −1,150 to −1,600 | **−1,731.4**, above | 6.8% over CBO | 33.5% under |
| Real-policy average, 50 rows | 27.7% to 30.2% | **28.7%** | | 29.9% |

* **Three of the six scores are above their range,** by $8.7B, $7.5B and $131B. Nothing moved after
  the first run, so the figures above are the ones the pages show.
* **The comparison beside the live page got worse.** It went from 14.2% under Tax Foundation to
  39.5% over. The other three went from about a third under to within 7%.
* **Leave-one-out** goes from 31.5% to 28.6% over 19 rows, through the two rows named in §5.
* **What must not move did not.** In the export only these two proposals moved, with their "Who
  pays" dollars, and only these four comparisons. The 44 option checks are what they were.

### 9.2 Where the gaps come from

A whole tax year is counted in the fiscal year of the same number. The published paths put about
half of a year's change in the next one. That shows in the first two years and little after:

| row | first two years: calculator, published | 2027–2034: calculator, published |
|---|--:|--:|
| the 2025 law's cap, Joint Committee | 32.8, 26.5 | 924.4, 919.7 |
| a permanent $10,000 cap ended, Penn Wharton | 199.7, 151 | 1,007.8, 1,019 |
| the deduction ended, CBO | 179.6, 98.0 | 1,551.7, 1,523.1 |

With the published first two years in place of its own, the calculator would have +$1,158.8B for
Penn Wharton's row and −$1,649.8B for CBO's. The Joint Committee's single years are 10% under to 18%
over, so only the totals agree.

**The gap to Tax Foundation is mostly unexplained.** Timing is no reason, because Tax Foundation
[counts calendar years](https://taxfoundation.org/tax-reform-guide/how-to-use/). The two rules on
gifts are worth 1% to 6%. What else I found, none of it registered:

* The Joint Committee's own yearly amounts for the same cap add up to $920B over fiscal 2027 to
  2034, eight years, where Tax Foundation has $916B for ten.
* Tax Foundation puts what the enacted cap raises over 2025 to 2034 at $816.5B
  ([FF865](https://taxfoundation.org/wp-content/uploads/2025/09/FF865.pdf), Table 1), 14% below the
  Joint Committee's $946.2B.
* It has −$207.2B for ending today's deduction over 2027 to 2036. The calculator gives −$343.9B. The
  Joint Committee and the Treasury put the cost of the deduction at about $345B for fiscal 2027 to
  2035, one year fewer.
* It expects 23.9 million people to itemize in 2026. The calculator has 25.4 million and CBO 21.9
  million, so the number of itemizers is not the reason.
* An [article of May 2025](https://taxfoundation.org/blog/salt-deduction-cap-increase-proposal-analysis/)
  has $981.2B for a $10,000 cap and $659.8B for a $40,000 one, without saying which law the rest of
  the tax is on. The calculator gives $1,295.5B and $604.3B on the older law, and $1,145.2B and $727.0B
  on today's. I use neither pair.

So Tax Foundation is lower than the others on this deduction wherever I can compare them, and I
have not found out why.

### 9.3 The second reading §4.3 asks for

With other deductions raised to CBO's amounts, ending the cap costs $1,217.9B on the page's years
(3.6% more) and keeping the raised one $324.1B (13.1% more). The rows read +$1,331.7B, −$991.2B,
+$1,264.6B and −$1,891.8B, each further from its published figure. The simple rule stays, and both pages
give the 4% and the 13%.

### 9.4 What the plan does not say

* **Two searches for one solution.** Each class has ten equations and one solution. A search that
  starts from a narrow spread can stop at a wrong one, so it starts from a spread of 1.0 and fails
  when any equation is off by more than one in a million. (December 26: 1.0 was too narrow itself.
  One of GitHub's machines found no fit for the $1 million class, and here a change in the last
  digits of the start was enough to fail half the time. The search starts from 1.5 now. It finds the
  same solution every time, also when each starting value moves at random by about 5%. The file and
  the scores did not change.)
* **The gift rules matter more for the raised cap.** Keeping it after 2029 costs 6% to 14% less with
  them, in the same rough test as §4.3's. Its page says so.
* **Two rows now run on their documents' own years.** Rows that run on other years than their
  published figure go from 21 to 19.
* **The worked comparison had no words for this case.** On Tax Foundation's years the calculator is
  further away, so the years explain none of the gap. The page now says that, and so does the reader
  test's expected answer.
* **Gap notes.** Three approved notes are taken out, because a note is kept only for a gap of 15% or
  more. The one on the live page's row is written again as a draft.
* **A line in `docs/VALIDATION.md`** still had the averages from before #418. It is corrected.
* **The hashes in §8** are from before the branch moved onto a newer `main`: `ec57ed00` is now
  `e457888f`, and `1b9984eb` is `bc21bf10`.

### 9.5 Left for later

* §6's five points.
* Itemized deductions that grow faster than incomes after 2029, as CBO has them.
* The gift rules, for this module and for the charitable limit.
