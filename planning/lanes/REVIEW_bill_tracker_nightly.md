# The nightly job behind the Bill tracker (December 2026)

Written before any code changed. The outcome is at the end.

This lane builds on `REVIEW_bill_tracker_amounts.md`, which replaced the page's amounts with a
checked list. It moves no score and no amount. It changes where a bill's status comes from.

## 1. What is wrong

1. **The job skips bills.** It asks congress.gov for the bills changed since its last run, reads
   at most 250 of them, and then sets its marker to the present. Whatever it did not read, it does
   not ask for again. The database holds 13,172 measures. The highest numbers in it show that at
   least 21,022 have been introduced, so 37 percent are missing.
2. **A failed night counts as a finished one.** On December 26, 2026, congress.gov did not answer.
   The job stored nothing and still moved its marker.
3. **The listed bills are not looked up.** The page takes each status from the copy, and a listed
   bill is read again only when it happens to be among the 250. The copies behind the 19 rows were
   read between June 3 and December 25, 2026. The page does not say so.
4. **It stops at the new Congress.** The number 119 is typed into the job, into two functions and
   onto the page. The 119th Congress ends on January 3, 2027. Its unfinished bills lapse on that
   day, and the page would go on printing "In committee" and "Passed House" beside them.
5. **It rewrites a 12-megabyte database every night**, 262 commits so far. The website reads one
   line of it for each listed bill.

## 2. What changes

**The job reads the listed bills and nothing else.** For every bill in `cbo_estimates_read.csv` it
asks congress.gov's API for that one bill, about 20 requests a night. It writes
`bill_tracker/bill_status.json`: the bill's title there, its last step and the date of that step,
the number of the law if it became one, the CBO estimates congress.gov links to it, and the day it
was read. A request that fails leaves the bill's entry as it was, with its older date. There is no
marker, so nothing can be skipped.

**The export reads that file.** A status keeps its date, and the page says when I last read
congress.gov and which rows are older. A bill added to the list today has no status until the next
night, and its row says so. Until now the export stopped when a listed bill was not in the database.

**A bill lapses with its Congress.** A Congress ends on January 3 of the odd year (20th Amendment).
From the day after, a listed bill that is not law reads "Lapsed", with how far it had come. The
exception is a bill that both chambers passed before the end: the President can still sign it, so it
keeps its status for 30 days. (The Constitution gives the President ten days, Sundays excepted, from
the day a bill arrives. CRS IN11569 describes bills signed after a Congress ended.) A bill the
President vetoed gets a status of its own, because the rule for reading the last step did not know
the word.

**The page takes the Congress from the rows**, so bills of the 120th can join the list in January.

**A newer CBO estimate shows by itself.** Where congress.gov links a CBO estimate that was published
after I last read CBO's page for the bill, the row says so with the link, and the job's log says it
too. The amount does not change until somebody opens the document. The job also warns when
congress.gov links CBO estimates to a listed bill and the one on the list is not among them. That is
the kind of mistake that filled the old page.

**A failed night shows.** The export and the commit run whether or not congress.gov answers. When
the newest reading is more than three days old, the job fails, so that GitHub writes to the owner.

**The database stays where it is, and the job leaves it alone.** The older app still opens it, and
its page already prints the date of the copy and a notice when the copy is old. That notice says a
refresh is pending, which stops being true, so it will name the website's page instead.

**Two bills join the list**, read in CBO's documents on December 26: S. 3385 (+$82,898 million over
2026 to 2035, as introduced) and H.R. 11321 (+$155 million over 2027 to 2036, as passed by the House).

## 3. What this lane does not do

- It does not follow every bill. The page prints none of the others.
- It does not remove the language-model prototype (`provision_mapper.py`, `auto_scorer.py`,
  `plausibility.py`, `database.py`). Nothing has run it since the nightly job stopped scoring. The
  functions that only fed the old crawl go, because they carry the fault in point 1.
- It does not touch the statuses on the proposal pages that name bills of the 119th Congress
  (`fiscal_model/policy_status.py`). They need the same change by January 3 and get their own pull
  request. (They came into this lane while building. See section 6, point 5.)

## 4. How it is checked

congress.gov's API is not reachable from the place where this is built, and running the workflow
would commit to `main`. The tests therefore use the replies printed in the API's own documentation,
and none of them opens a connection. The first real run is the night after the merge. On that
morning somebody has to look at four things: that the job finished, that every listed bill was read,
what its log says about CBO estimates, and that the page shows the new date.

The first status file is copied from the database for the 19 bills already listed, each with the day
it was last read.

## 5. What should come out

- No score, comparison, average or amount moves.
- 21 rows instead of 19. The two new ones show no status until the first night.
- `site_data/tracker/index.json` loses `bills`, the count of bills in the database, and gains the
  date of each reading.
- On January 4, 2027, every listed bill that is not law reads "Lapsed", except one that both
  chambers have passed. A test runs the export's rule for that day.

## 6. Changes to this plan while building (December 26, 2026)

1. **H.R. 11321 does not add $155 million to the deficit**, as §2 says. That is the spending. CBO
   counts as much new revenue, so the effect on the deficit is zero, and the list says so.
2. **The job fails when any listed bill has gone three days without a reading**, and not only when
   the newest reading is that old. One bill that congress.gov stops giving would otherwise go
   unnoticed behind the others.
3. **The tests use the shape of a real reply.** The API's documentation prints its examples in XML
   only. The names in the JSON reply come from replies that other public projects keep in their
   tests, for `latestAction` and `cboCostEstimates`. I could not confirm how a law's number is given
   there, so the number is read from the last step ("Became Public Law No: 119-21.") and not stored.
4. **A bill on the page can link to CBO's document or to CBO's page for it.** congress.gov links the
   page. The job's warning about a listed estimate that is not among the linked ones therefore also
   accepts an estimate of the same day.
5. **The statuses on the proposal pages are in this lane after all.** They go out of date on the same
   day. Ten notes named a pending bill in words that stop being true ("The closest bill, the Death
   Tax Repeal Act, would end the estate tax"). Each now says which Congress the bill belongs to and
   its years, so it stays true after January 3. Two other sentences spoke of a bill "in Congress" and
   "in the Senate" and now give the bill's year. A test holds every such note to it.

## 7. December's laws beside what the site calls today's law

The scores start from CBO's February 2026 projection and the law of July 2025. I read what Congress
finished in December for anything that changes a tax, a credit or a program the site scores, and
found nothing that makes a page wrong.

| Bill | On December 26, 2026 | What it changes that the site scores |
|---|---|---|
| H.R. 1520, funding to March 19, 2027 | Law, December 12 (P.L. 119-163) | Nothing. It leaves the rest of the 2022 law's IRS money alone and has [no tax provision](https://www.bdo.com/insights/tax/congress-punts-tax-priorities-funds-irs-through-march) |
| H.R. 2347, permitting | Law, December 3 (P.L. 119-155) | Nothing. It has one small tax exclusion |
| H.R. 11270, the farm bill | [Law, December 23](https://www.whitehouse.gov/briefings-statements/2026/12/congressional-bill-h-r-11270-signed-into-law/) | Nothing. The site scores no farm or food program. I found no CBO estimate |
| H.R. 11373, tax administration and retirement corrections | Passed. I found no signature | Nothing. [PwC](https://www.pwc.com/us/en/services/tax/library/congress-passes-limited-year-end-tax-bill.html) and [Thomson Reuters](https://tax.thomsonreuters.com/news/retirement-reforms-clear-congress-in-year-end-package/) name no change in a rate, a credit, the estate tax, the AMT or IRS funding |
| H.R. 11321, health programs | Passed. I found no signature | One list price in Build. It adds [325 residency positions](https://www.hfma.org/payment-reimbursement-and-managed-care/health-care-extenders-improvement-act/), and CBO's option on graduate medical education was priced before that. It changes no premium credit, insulin cap or negotiated price |
| H.R. 9237, veterans' benefits | Passed. I found no signature | Nothing. The tracker's notes on five bills mention it |

## 8. Outcome (December 26, 2026)

The job, the export and the page work as section 2 says, with the five changes in section 6. The
page lists 21 bills. Nineteen keep the last step they had, now with the day it was read, which for
twelve of them is before December. The two new ones read "Not checked yet". The What changed page
names both. No score, comparison, average or amount moved. The export adds one snapshot, because a
snapshot keeps the sentence that says how today's law treats the 2022 law's IRS money.

The number of the Congress and the day it ends are no longer typed anywhere on the page. A test
asks the export for January 4, 2027: the listed bills that are not law read "Lapsed", each with how
far it came.

Checks: all 7,142 Python tests passed on the job and the page, with 6 skipped, and the 829 that read
the export or the changed statuses passed again afterwards. The type check is clean on the 31 files
it covers, and the website's 595 tests and all 82 page views of the layout check pass. I read the
tracker page at two widths and the older app's page.

Still open:

- **The first real run**, the night after the merge. Section 4 says what to look at. Nothing here
  has talked to congress.gov yet.
- The final text of H.R. 9237 is not checked, so four of the notes speak of its June 2026 text.
- If congress.gov's API fails for days, the Government Publishing Office publishes the same records
  as files and asks for no key (`govinfo.gov/bulkdata/BILLSTATUS`).
