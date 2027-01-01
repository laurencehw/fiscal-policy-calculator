# The clean-energy credits on the Treasury's lists of what each one costs

Written on January 1, 2027, 15:45 UTC, before I opened the Treasury's lists and before any score was computed with
them. What I knew by then is in section 4.

## 1. What is wrong

Three archived pages are about the tax credits for clean energy in the Inflation Reduction Act of 2022, on the law
before July 2025. Their amounts are typed into `climate.py`, and none of them has a source.

- **Ending all of the credits** is $783 billion, spread evenly over ten years. I found no document that prints it.
  The page beside Tax Foundation's $851 billion says so, and the comparison counts as tuned.
- **Ending the credits for electric vehicles** is $7,500 on 1.5 million vehicles in the first year and 15% more
  vehicles in each later year. The number, the growth and the full $7,500 for everybody have no source. The credit
  for a company's vehicles is not in it, though the page names it.
- **Keeping the credits for five years after 2032** is $400 billion, spread evenly over 2026 to 2035. An extension
  past 2032 costs nothing before the credits end.

The pages admit the first and the third point. Two of the three also say that they have no score for the same step
under today's law.

## 2. The method

The Treasury prints what every tax break costs in each fiscal year. Its list for fiscal year 2026 came out on
November 27, 2024, rests on the law of July 31, 2024, and covers 2024 to 2034. That is the last list before the law
of July 2025, so it has the credits as the 2022 law wrote them. Its amounts are the tax that is not paid, and it
gives the payments to owners who owe no tax beside them. Both count here.

**Which credits.** Every line of the list for a credit or deduction that the 2022 law created, extended or changed:
electricity from clean plants (sections 45, 45Y, 48 and 48E), nuclear plants (45U), stored carbon (45Q), hydrogen
(45V), factories (45X and 48C), fuels (45Z), vehicles (30D, 25E and 45W), charging stations (30C), homes (25C, 25D and
45L) and commercial buildings (179D).

**Ending all of them from 2026.** From January 1, 2026 nobody earns a credit any more, and that includes plants that
already run. The saving is the cost on the list. I count no response, because a credit that nobody can claim costs
nothing however much is built. Three smaller rules:

- *The first fiscal year.* Companies pay three quarters of a tax year's tax in the fiscal year of the same number
  (26 U.S.C. 6655, as on the corporate pages), and nine months of vehicle sales fall in it. So fiscal 2026 gets
  three quarters of the list's amount. Credits on people's own returns and payments to owners without tax come with
  the return in the next fiscal year, so fiscal 2026 gets none of those.
- *Fiscal 2035.* The list ends in 2034. I keep the amount of 2034 (an assumption).
- *Other taxes.* Without the credits companies would build less and deduct less. That is left out.

**Ending the credits for vehicles** is the same with the lines for vehicles alone. If the list has one amount for all
three vehicle credits, the page covers all three. Its target then becomes the sum of the Joint Committee's three
lines, registered in a commit of its own before the first score.

**Keeping the credits after 2032.** The 2022 law ends some credits with 2032 (vehicles, charging stations, homes,
nuclear plants and, in steps from 2030, factories). In each fiscal year after 2032 the extension costs what such a
line has lost since fiscal 2032. For credits on people's returns the last full year is fiscal 2033, and I take the
larger of the two. The credits for electricity run on until power plants emit a quarter of what they did in 2022.
Those for hydrogen and stored carbon depend on when building starts. So for these the extension adds nothing by 2035.

**What is left under today's law.** The Treasury's newest list (fiscal year 2028, December 11, 2026) rests on the law
of July 31, 2026. The note on the archived page will say what the same lines cost in 2026 to 2035 on that list. It
replaces the sentence that the calculator has no figure. It is not a score, and no page is added.

The helpers in `climate.py` for emissions, a clean energy standard and the social cost of carbon belong to no page and
have typed amounts too. They go.

## 3. The comparisons

- **Ending all credits, Tax Foundation, $851 billion for 2025 to 2034.** Tax Foundation names the same list as its
  starting point ($1.16 trillion, of which $330 billion are payments), and its own model then lowers it by 27%. So the
  two share their base, and the gap is what that model takes off. The row leaves the tuned group and joins the
  real-policy checks, because its amount comes from a published input and no longer from the figure it was first
  compared with. The credits end with 2025 in this row. Tax Foundation prints no start date, and its first year
  has $53 billion.
- **Ending the vehicle credits, Joint Committee, July 2025.** The law ended them for vehicles bought after
  September 30, 2025. So in this row fiscal 2026 is the first year, with three quarters of the amount.
- **A check that enters no average.** The 2025 law ended seven credits outright: 30D, 25E, 45W, 30C, 25C, 25D and 45L.
  The plan's outcome sets the list's amounts after each date beside the Joint Committee's line for it.

## 4. What I knew before

From Tax Foundation's article and testimony of 2025: the list has $304 billion for the production credits, $206
billion for vehicles, $190 billion for factories and $138 billion for the investment credits over 2025 to 2034, and
$1.16 trillion in all. Its own ten-year amounts by credit add up to $850.76 billion, from $53.15 billion in 2025 to
$117.72 billion in 2030 and $75.25 billion in 2034. From the Joint Committee (JCX-35-25, on file): $77.8 billion for
30D, $104.5 billion for 45W, $7.4 billion for 25E, $77.4 billion for 25D and $542.7 billion for all cuts of these
credits. I had not seen the list's yearly amounts.

## 5. What I expect

Ten-year amounts in billions of dollars. Minus lowers the deficit.

| | Today | I expect |
|---|--:|--:|
| Ending all credits, 2026-2035 | -783.0 | -1,050 to -1,250 |
| The same with economic feedback and interest | -1,066.5 | -1,370 to -1,720 |
| Ending the vehicle credits, 2026-2035 | -228.4 | -165 to -215 |
| The same with feedback and interest | -311.1 | -225 to -300 |
| Keeping the credits after 2032, 2026-2035 | +400.0 | +70 to +170 |
| The same with feedback and interest | +544.9 | +75 to +195 |
| Row: all credits, Tax Foundation's -851.0 | -783.0 (8.0% smaller) | -1,060 to -1,160 (25% to 36% larger) |
| Row: vehicles, the Joint Committee's -182.3 | -228.4 (25.3% larger) | -165 to -205 (9% smaller to 12% larger) |
| What is left under today's law, 2026-2035 | none | 450 to 850 |

- Real-policy checks: 26.0% to 26.4% over 76 (26.4% over 75 today). Tuned to match: about 11.0% over 10 (10.7% over
  11). The option checks do not move.
- No other page moves, and neither do Build's packages. The three pages keep having no "Who pays" table.
- The view with economic feedback keeps its rules for these pages.

## 6. Sources

- U.S. Treasury, Office of Tax Analysis, *Tax Expenditures, Fiscal Year 2026* (November 27, 2024) and *Fiscal Year
  2028* (December 11, 2026), home.treasury.gov. The spreadsheets have the yearly amounts.
- Joint Committee on Taxation, JCX-35-25 (July 1, 2025), on file in `data_files/validation/`.
- Tax Foundation: its article on repealing or reforming the credits
  (taxfoundation.org/blog/inflation-reduction-act-ira-credits-repeal-reform/) and the testimony of May 20, 2025,
  both read on January 1, 2027.
