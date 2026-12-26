"""
Extra money for the IRS, scored the way CBO said in 2024 that it does it.

The rules are in Box 1 of "How Changes in Funding for the IRS Affect Revenues"
(CBO, February 2024, publication 59972, https://www.cbo.gov/publication/60037):

* A dollar for enforcement, or for the operations that support it, brings in $6.40
  in total, over several years.
* The return falls 10% for every 10% that this spending rises above a base of about
  $10 billion, and 3% a year after 2026.
* It rises 5% for every 8% that spending on taxpayer services and modernization
  rises above a base of about $3 billion.
* New staff bring in 25% of the full return in their first year, 75% in the second
  and all of it from the third.
* Once the money has run out, about half of what earlier work would still have
  brought in is collected.

The return depends on the level of spending, so each layer of money has its own, and
the revenue from a sum of money adds the layers up.

The report does not say when the $6.40 arrives. Its Table 2 shows what taking back $5
billion in 2031 loses in each later year, and ``share_collected`` reads the timing off
that. ``Reading`` holds three more points the report leaves open. They are settled on
the three cases in Table 2, and ``scripts/irs_funding_tests.py`` compares the result
with six other CBO estimates.

CBO's $6.40 includes what audited people pay in later years and a modest amount from
people who are not audited. Some studies put the second effect much higher. See
``planning/lanes/REVIEW_irs_funding.md``.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import cache, cached_property
from pathlib import Path

from .edition import current_edition
from .policies import PolicyType, TaxPolicy

DATA_DIR = Path(__file__).resolve().parent / "data_files" / "irs_funding"

ENFORCEMENT = "enforcement"
SUPPORT = "operations_support"
SERVICES = "taxpayer_services"
MODERNIZATION = "modernization"

#: The return applies to money for enforcement and for its support together.
AUDIT_ACCOUNTS = (ENFORCEMENT, SUPPORT)
#: Money for these two raises the return on the first two.
HELPING_ACCOUNTS = (SERVICES, MODERNIZATION)

BENCHMARK_RETURN = 6.40
AUDIT_BASE_OVER_2024 = 1.10
HELPING_BASE_OVER_2024 = 1.08
YEARLY_DECLINE = 0.03
DECLINE_AFTER = 2026
FIRST_YEAR_SHARE = 0.25
SECOND_YEAR_SHARE = 0.75
COLLECTED_AFTER_MONEY_ENDS = 0.50
#: "Nearly 20 percent" of the revenue lost in the $5 billion case is lost after 2034.
LOST_AFTER_TABLE = 0.20

#: The 2022 law gave $45.6 billion for enforcement and $25.3 billion for operations
#: support, out of $78.9 billion for the IRS's four accounts.
AUDIT_SHARE_OF_2022_LAW = 0.90

CBO_FEB_2024 = "cbo_feb_2024"
DISCRETIONARY = "discretionary"
MANDATORY = "mandatory"

#: $ billions by fiscal year.
Yearly = Mapping[int, float]
#: $ billions by account and fiscal year.
Money = Mapping[str, Yearly]


@dataclass(frozen=True)
class Reading:
    """Three points CBO's report leaves open.

    ``bases_rise``: the two bases rise with the yearly appropriations. Otherwise they
    stay at their 2024 amounts.

    ``by_steps``: a 10% rise is a tenth of the base each time. Otherwise it is a tenth
    of the level already reached.

    ``cuts_spare_new_staff``: money taken back was paying for trained staff. Otherwise
    it was paying for the mix of new and trained staff the IRS would have had.

    The defaults are the combination that comes closest to Table 2 of the report.
    """

    bases_rise: bool = True
    by_steps: bool = False
    cuts_spare_new_staff: bool = False


def _rows(filename: str) -> list[dict[str, str]]:
    with (DATA_DIR / filename).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


@cache
def irs_outlays(edition: str) -> dict[tuple[str, str], dict[int, float]]:
    """``{(account, kind): {fiscal year: $ billions}}`` in one CBO baseline.

    ``scripts/fetch_irs_outlays.py`` writes a file for each edition. February
    2024's comes from CBO's report on the method.
    """
    name = "2024_report" if edition == CBO_FEB_2024 else edition.removeprefix("cbo_")
    outlays: dict[tuple[str, str], dict[int, float]] = {}
    for row in _rows(f"irs_outlays_{name}.csv"):
        path = outlays.setdefault((row["account"], row["kind"]), {})
        path[int(row["fiscal_year"])] = float(row["millions"]) / 1000.0
    return outlays


@cache
def cbo_estimate(name: str) -> dict[str, dict[int, float]]:
    """``{"money" or "revenue": {fiscal year: $ billions}}`` from one CBO estimate."""
    estimate: dict[str, dict[int, float]] = {}
    for row in _rows("cbo_estimates.csv"):
        if row["estimate"] == name:
            path = estimate.setdefault(row["item"], {})
            path[int(row["fiscal_year"])] = float(row["millions"]) / 1000.0
    return estimate


@cache
def proposal(name: str) -> dict[str, dict[int, float]]:
    """``{item: {fiscal year: $ billions}}`` for a plan in ``proposals.csv``."""
    items: dict[str, dict[int, float]] = {}
    for row in _rows("proposals.csv"):
        if row["proposal"] == name:
            path = items.setdefault(row["item"], {})
            path[int(row["fiscal_year"])] = float(row["millions"]) / 1000.0
    return items


def _total(money: Money, accounts: tuple[str, ...], year: int) -> float:
    return sum(money.get(account, {}).get(year, 0.0) for account in accounts)


def last_year(edition: str) -> int:
    """The last fiscal year of CBO's projection in ``edition``."""
    return max(year for path in irs_outlays(edition).values() for year in path)


def appropriations(edition: str, accounts: tuple[str, ...], year: int) -> float:
    """The yearly appropriations for these accounts, $ billions.

    The first year of the projection stands for the years before it.
    """
    outlays = irs_outlays(edition)
    paths = [outlays.get((account, DISCRETIONARY), {}) for account in accounts]
    first = min(year for path in paths for year in path)
    return sum(path.get(max(year, first), 0.0) for path in paths)


def lasting_money(edition: str) -> dict[str, dict[int, float]]:
    """What is left of the 2022 law's money by account and year, $ billions.

    The two years before the projection are given its first amount, because the staff
    that money paid for were already trained.
    """
    money = {
        account: dict(path)
        for (account, kind), path in irs_outlays(edition).items()
        if kind == MANDATORY
    }
    for path in money.values():
        first = min(path)
        path.update({year: path[first] for year in (first - 2, first - 1)})
    return money


@cache
def share_collected(years_later: int) -> float:
    """Share of a year's work collected in that year (0) or in a later one.

    From the $5 billion case: the revenue lost after 2031 is half of what the work of
    2031 would have brought in, because the money would have ended that year. What is
    lost after 2034 is spread with a constant rate of decay.
    """
    lost = [-value for _, value in sorted(cbo_estimate("rescind_5b")["revenue"].items())]
    lost_later = sum(lost) * LOST_AFTER_TABLE / (1.0 - LOST_AFTER_TABLE)
    in_table = [lost[0], *(value / COLLECTED_AFTER_MONEY_ENDS for value in lost[1:])]
    after_table = lost_later / COLLECTED_AFTER_MONEY_ENDS
    total = sum(in_table) + after_table
    if years_later < len(in_table):
        return in_table[years_later] / total
    decay = after_table / (after_table + in_table[-1])
    return in_table[-1] / total * decay ** (years_later - len(in_table) + 1)


def _change_with_level(
    per_step: float, step: float, level: float, base: float, by_steps: bool
) -> float:
    """``per_step`` compounded for each ``step`` that ``level`` is above ``base``."""
    if level <= base:
        return 1.0
    ratio = level / base
    steps = (ratio - 1.0) / step if by_steps else math.log(ratio) / math.log(1.0 + step)
    return per_step**steps


def _weighted_layers(bottom: float, top: float, base: float, by_steps: bool) -> float:
    """Dollars between two levels of spending, each weighted by its own return.

    A dollar at or below ``base`` counts in full. The return falls 10% for every 10%
    above it, and this is the integral of that curve.
    """
    if top <= bottom:
        return 0.0
    in_full = max(0.0, min(top, base) - bottom)
    low, high = max(bottom, base) / base, max(top, base) / base
    if by_steps:
        rate = -math.log(0.9) / 0.1
        above = (math.exp(-rate * (low - 1.0)) - math.exp(-rate * (high - 1.0))) / rate
    else:
        power = 1.0 + math.log(0.9) / math.log(1.1)
        above = (high**power - low**power) / power
    return in_full + base * above


def _trained_share(money: Yearly, year: int) -> float:
    """Share of the full return that the staff this money pays for can bring in."""
    now = money.get(year, 0.0)
    if now <= 0.0:
        return 1.0
    before = money.get(year - 1, 0.0)
    first_year = max(0.0, now - before)
    second_year = min(max(0.0, before - money.get(year - 2, 0.0)), now - first_year)
    missing = (1.0 - FIRST_YEAR_SHARE) * first_year + (1.0 - SECOND_YEAR_SHARE) * second_year
    return 1.0 - missing / now


def revenue_path(
    audit_money: Yearly,
    helping_money: Yearly,
    years: range,
    *,
    edition: str,
    reading: Reading,
    all_trained: bool,
) -> dict[int, float]:
    """Revenue by fiscal year from money above the yearly appropriations, $ billions."""
    audit_base = AUDIT_BASE_OVER_2024 * appropriations(CBO_FEB_2024, AUDIT_ACCOUNTS, 2024)
    helping_base = HELPING_BASE_OVER_2024 * appropriations(
        CBO_FEB_2024, HELPING_ACCOUNTS, 2024
    )
    work: dict[int, float] = {}
    revenue: dict[int, float] = {}
    for year in years:
        audits = appropriations(edition, AUDIT_ACCOUNTS, year)
        helping = appropriations(edition, HELPING_ACCOUNTS, year)
        if reading.bases_rise:
            audit_base = AUDIT_BASE_OVER_2024 * audits
            helping_base = HELPING_BASE_OVER_2024 * helping
        work[year] = (
            BENCHMARK_RETURN
            * (1.0 - YEARLY_DECLINE) ** max(0, year - DECLINE_AFTER)
            * _change_with_level(
                1.05, 0.08, helping + helping_money[year], helping_base, reading.by_steps
            )
            * _weighted_layers(
                audits, audits + audit_money[year], audit_base, reading.by_steps
            )
            * (1.0 if all_trained else _trained_share(audit_money, year))
        )
        earlier = sum(
            share_collected(year - done) * value for done, value in work.items() if done < year
        )
        if audit_money[year] <= 0.0:
            earlier *= COLLECTED_AFTER_MONEY_ENDS
        revenue[year] = share_collected(0) * work[year] + earlier
    return revenue


@dataclass
class IRSEnforcementPolicy(TaxPolicy):
    """More or less money for the IRS than it has in law.

    ``money`` is the change in what the IRS spends. The score has two sides: that
    money, which is spending, and the revenue it brings in.

    ``already_in_law`` is the lasting money the change is measured against, on top of
    the yearly appropriations. Left out, it is what ``edition`` of CBO's baseline has.
    """

    policy_type: PolicyType = PolicyType.INCOME_TAX
    money: Money = field(default_factory=dict)
    already_in_law: Money | None = None
    edition: str = field(default_factory=current_edition)
    reading: Reading = field(default_factory=Reading)
    #: Money for the IRS does not change a tax rate.
    taxable_income_elasticity: float = 0.0

    def __post_init__(self) -> None:
        unknown = set(self.money) - {*AUDIT_ACCOUNTS, *HELPING_ACCOUNTS}
        if unknown:
            raise ValueError(f"Unknown IRS accounts: {', '.join(sorted(unknown))}")
        super().__post_init__()

    @cached_property
    def _revenue(self) -> dict[int, float]:
        """Extra revenue by fiscal year, $ billions."""
        in_law = (
            lasting_money(self.edition) if self.already_in_law is None else self.already_in_law
        )
        starts = [min(path) for plan in (self.money, in_law) for path in plan.values() if path]
        if not starts:
            return {}
        years = range(min(starts), last_year(self.edition) + 1)
        before, after = (
            [
                # Rounded, so that money taken back in full leaves exactly nothing.
                {
                    year: max(
                        0.0,
                        round(_total(in_law, accounts, year) + _total(change, accounts, year), 6),
                    )
                    for year in years
                }
                for accounts in (AUDIT_ACCOUNTS, HELPING_ACCOUNTS)
            ]
            for change in ({}, self.money)
        )
        only_cuts = all(
            amount <= 0.0 for path in self.money.values() for amount in path.values()
        )
        without, with_change = (
            revenue_path(
                audits,
                helping,
                years,
                edition=self.edition,
                reading=self.reading,
                all_trained=only_cuts and self.reading.cuts_spare_new_staff,
            )
            for audits, helping in (before, after)
        )
        return {year: with_change[year] - without[year] for year in years}

    def revenue_in(self, year: int) -> float:
        """Extra revenue in one fiscal year, before the cost of the money, $ billions."""
        if year > last_year(self.edition):
            raise ValueError(f"CBO's projection of IRS money stops in {last_year(self.edition)}")
        return self._revenue.get(year, 0.0)

    def own_edition(self) -> str | None:
        """The projection of the IRS's budget that the money is added to."""
        return self.edition

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(
        self,
        baseline_revenue: float,
        use_real_data: bool = True,
    ) -> float:
        """The first year. The engine asks for each year separately."""
        return self.revenue_in(self.start_year)

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
        threshold_deflator: float = 1.0,
    ) -> float:
        if year is None:
            return self.estimate_static_revenue_effect(baseline_revenue, use_real_data)
        return self.revenue_in(int(year))

    def outlay_effect_for_year(self, year: int) -> float:
        """The money itself, $ billions."""
        return sum(path.get(year, 0.0) for path in self.money.values())

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """CBO's return on a dollar already allows for how taxpayers respond."""
        return 0.0


def split_like_2022_law(total: Yearly) -> dict[str, dict[int, float]]:
    """Nine tenths for enforcement and its support, one tenth for the rest."""
    return {
        ENFORCEMENT: {
            year: AUDIT_SHARE_OF_2022_LAW * amount for year, amount in total.items()
        },
        SERVICES: {
            year: (1.0 - AUDIT_SHARE_OF_2022_LAW) * amount for year, amount in total.items()
        },
    }


def create_ira_enforcement(
    *, edition: str | None = None, start_year: int = 2026
) -> IRSEnforcementPolicy:
    """The 2022 law's money, in the years CBO expected it to be spent."""
    return IRSEnforcementPolicy(
        name="IRS Funding in the 2022 Law",
        description=(
            "The $80 billion the Inflation Reduction Act of 2022 gave the IRS, spent in "
            "the years CBO expected in September 2022"
        ),
        money=split_like_2022_law(cbo_estimate("law_2022")["money"]),
        already_in_law={},
        edition=edition or current_edition(),
        start_year=start_year,
    )


def create_budget_2025_irs_funding() -> IRSEnforcementPolicy:
    """The plan in President Biden's 2025 budget to carry on the 2022 law's money.

    The budget prints the net effect and the receipts, so the money is their
    difference. It brings in nothing before 2029, so the money before 2030 is counted
    as services and modernization. From 2030 it takes over from the 2022 law's money.
    """
    plan = proposal("budget_fy2025")
    money = {
        year: net - plan["receipts"].get(year, 0.0)
        for year, net in plan["net_deficit"].items()
    }
    split = split_like_2022_law({year: total for year, total in money.items() if year >= 2030})
    split[SERVICES].update({year: total for year, total in money.items() if year < 2030})
    return IRSEnforcementPolicy(
        name="2025 Budget IRS Funding",
        description=(
            "Add $104.3 billion for the IRS over 2025-2034, as President Biden's 2025 "
            "budget proposed"
        ),
        money=split,
        already_in_law={
            account: {year: amount for year, amount in path.items() if year < 2030}
            for account, path in lasting_money(CBO_FEB_2024).items()
        },
        edition=CBO_FEB_2024,
        start_year=2025,
    )


def create_irs_funding_restored(*, start_year: int = 2026) -> IRSEnforcementPolicy:
    """The Stop CHEATERS Act (S. 4298), one year later than written.

    The bill's first amounts are for fiscal 2026, which is over.
    """
    return IRSEnforcementPolicy(
        name="Restore IRS Funding",
        description=(
            "Give the IRS $83.7 billion over 2027-2032: $45.6 billion for enforcement, "
            "$25.4 billion for technology and operations, $9.6 billion for taxpayer "
            "services and $3.1 billion for modernization"
        ),
        money={
            account: {year + 1: amount for year, amount in path.items()}
            for account, path in proposal("s_4298").items()
        },
        start_year=start_year,
    )


def create_high_income_enforcement(*, start_year: int = 2026) -> IRSEnforcementPolicy:
    """Five billion dollars a year for enforcement, from fiscal 2027."""
    return IRSEnforcementPolicy(
        name="Add $5B a Year for IRS Audits",
        description="Give the IRS $5 billion more a year for enforcement from 2027",
        money={ENFORCEMENT: dict.fromkeys(range(2027, last_year(current_edition()) + 1), 5.0)},
        start_year=start_year,
    )
