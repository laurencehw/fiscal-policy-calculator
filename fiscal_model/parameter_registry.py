"""Live registry of the parameters the calculator's scoring paths read.

Every entry pairs metadata (id, module, unit, provenance, source, code location)
with a zero-argument reader that fetches the live value from the object the
scoring path actually uses: a module constant, a dataclass field default, a
constructor/function default, or a data loader. No numeric value is retyped
here, so exported figures cannot drift from the engine.
"""

from __future__ import annotations

import dataclasses
import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

REGISTRY_SCHEMA = "fiscal-policy-calculator/parameters/v1"

_CBO_TARIFF_MODEL = "CBO, Conventional Tariff Analysis Model"
_KEY_METHODS = "CBO working paper 2026-01"
_LABOR_SUPPLY = "CBO working paper 2026-06"
_RULES_OF_THUMB = "CBO's rules of thumb, April 2026"

MODULE_ORDER: tuple[str, ...] = (
    "individual_income",
    "receipts_timing",
    "household_file",
    "capital_gains",
    "corporate",
    "buyback_tax",
    "carbon_tax",
    "tariffs",
    "demand_feedback",
    "work_feedback",
    "rates_feedback",
    "budget_feedback",
    "supply_feedback",
)

VALID_UNITS: frozenset[str] = frozenset(
    {"elasticity", "multiplier", "share", "rate", "ratio", "years", "formula"}
)

VALID_PROVENANCES: frozenset[str] = frozenset(
    {"literature", "agency", "calibrated", "assumption"}
)


def _dataclass_default(cls: type[Any], field_name: str) -> float:
    for item in dataclasses.fields(cls):
        if item.name == field_name:
            return float(item.default)
    raise KeyError(f"{cls.__name__} has no dataclass field {field_name!r}")


def _signature_default(fn: Callable[..., Any], param_name: str) -> float:
    param = inspect.signature(fn).parameters[param_name]
    if param.default is inspect.Parameter.empty:
        raise ValueError(f"{fn} parameter {param_name!r} has no default")
    return float(param.default)


@dataclass(frozen=True)
class ParameterSpec:
    """Declarative specification for one parameter in the registry."""

    id: str
    name: str
    module: str
    unit: str
    provenance: str
    source: str
    notes: str
    source_file: str
    source_symbol: str
    in_methods_table: bool
    reader: Callable[[], float | None]
    formatter: Callable[[float | None], str]


def _read_eti() -> float:
    from fiscal_model.policies_core import TaxPolicy

    return _dataclass_default(TaxPolicy, "taxable_income_elasticity")


def _read_eti_below_top() -> float:
    from fiscal_model import behavioral_weight

    return float(behavioral_weight.OTHER_ELASTICITY)


def _read_arrival(name: str) -> Callable[[], float]:
    def _read() -> float:
        from fiscal_model import receipts_timing

        return float(getattr(receipts_timing, name).share)

    return _read


def _read_paid_by_september() -> float:
    from fiscal_model import payroll

    return float(payroll.PAID_BY_SEPTEMBER)


def _read_share_without_number() -> float:
    from fiscal_model.microsim import work_numbers

    return float(work_numbers.SHARE_WITHOUT_NUMBER)


def _read_mortgage_paid_down() -> float:
    from fiscal_model import tax_expenditures_core as core

    rule = core.OFFSET_MAGNITUDES[(core.TaxExpenditureType.MORTGAGE_INTEREST, "eliminate")]
    if rule.share is None:
        raise ValueError("The response to ending the deduction for mortgage interest is a share")
    return float(rule.share)


def _read_legacy_weight() -> float:
    from fiscal_model import behavioral_weight

    return float(behavioral_weight.LEGACY_WEIGHT)


def _read_cg_persistent() -> float:
    from fiscal_model.policies_core import CapitalGainsPolicy

    return _dataclass_default(CapitalGainsPolicy, "persistent_elasticity")


def _read_cg_transitory() -> float:
    from fiscal_model.policies_core import CapitalGainsPolicy

    return _dataclass_default(CapitalGainsPolicy, "transitory_elasticity")


def _read_cg_reference_rate() -> float:
    from fiscal_model.policies_core import CapitalGainsPolicy

    return _dataclass_default(CapitalGainsPolicy, "elasticity_reference_rate")


def _read_corporate_base_per_receipt() -> float:
    from fiscal_model import corporate

    return float(corporate.BASE_PER_DOLLAR_OF_RECEIPTS)


def _read_corporate_credit_factor() -> float:
    from fiscal_model import corporate

    return float(corporate.marginal_credit_factor())


def _read_corp_profit_shifting() -> float:
    from fiscal_model import corporate

    return float(corporate.PROFIT_SHIFTING_SEMI_ELASTICITY)


def _read_corp_same_fy_share() -> float:
    from fiscal_model import corporate

    return float(corporate.ESTIMATED_PAYMENT_SAME_FY_SHARE)


def _read_buyback_constant(name: str) -> Callable[[], float]:
    def read() -> float:
        from fiscal_model import buyback_tax

        return float(getattr(buyback_tax, name))

    return read


def _read_carbon_same_fiscal_year() -> float:
    from fiscal_model import carbon_tax

    return float(carbon_tax.IN_THE_SAME_FISCAL_YEAR)


def _read_tariff_constant(name: str) -> Callable[[], float]:
    def read() -> float:
        from fiscal_model import tariff_model

        return float(getattr(tariff_model, name))

    return read


def _read_tariff_offset(year: int) -> Callable[[], float]:
    def read() -> float:
        from fiscal_model import tariff_model

        return tariff_model.offset_rate(year)

    return read


def _read_tariff_elasticity() -> float:
    from fiscal_model import tariff_model

    return tariff_model.mean_elasticity()


def _read_tariff_response_2026() -> float:
    from fiscal_model import tariff_model

    return tariff_model.response_size(2026)


def _read_tariff_response_first_year() -> float:
    from fiscal_model import tariff_model

    return tariff_model.response_size(tariff_model.TODAY.year, tariff_model.TODAY.year)


def _read_published(name: str) -> Callable[[], float]:
    def _reader() -> float:
        from fiscal_model import economic_feedback

        return economic_feedback.published(name)

    return _reader


def _read_worked_out(name: str) -> Callable[[], float]:
    def _reader() -> float:
        from fiscal_model import economic_feedback

        return economic_feedback.worked_out(name)

    return _reader


def _read_feedback(function: str) -> Callable[[], float]:
    def _reader() -> float:
        from fiscal_model import economic_feedback

        return float(getattr(economic_feedback, function)())

    return _reader


def _read_output_in_two_years() -> float:
    from fiscal_model import economic_feedback

    return float(economic_feedback.output_by_quarter().sum())


def _read_labor_share() -> float:
    from fiscal_model import constants

    return float(constants.LABOR_SHARE)


def _read_capital_share() -> float:
    from fiscal_model import constants

    return float(constants.CAPITAL_SHARE)


def _read_corp_depreciation() -> float:
    from fiscal_model.models.olg.parameters import OLGParameters

    return _dataclass_default(OLGParameters, "delta")


def _read_corp_ky_ratio() -> float:
    from fiscal_model.models.olg import calibration

    return _signature_default(calibration.calibrate_beta, "target_ky_ratio")


def _read_formula() -> None:
    return None


def _require_number(value: float | None) -> float:
    if value is None:
        raise ValueError("Expected a numeric parameter value")
    return value


def _fmt_fixed(decimals: int) -> Callable[[float | None], str]:
    def _format(value: float | None) -> str:
        return f"{_require_number(value):.{decimals}f}"

    return _format


def _fmt_pct(decimals: int = 0) -> Callable[[float | None], str]:
    def _format(value: float | None) -> str:
        return f"{_require_number(value):.{decimals}%}"

    return _format


def _fmt_text(text: str) -> Callable[[float | None], str]:
    def _format(_value: float | None) -> str:
        return text

    return _format


def _fmt_in(template: str, scale: float = 1.0) -> Callable[[float | None], str]:
    """The value inside a few words, such as ``"{:.0f} years"``."""

    def _format(value: float | None) -> str:
        return template.format(scale * _require_number(value))

    return _format


def _fmt_refinanced(_value: float | None) -> str:
    from fiscal_model.economic_feedback import refinanced_since

    share = refinanced_since()
    return f"{share[0]:.0%} in the first year, {share[4]:.0%} in the fifth, {share[9]:.0%} in the tenth"


def _fmt_cents_per_dollar(value: float | None) -> str:
    return f"{round(_require_number(value) * 100)} cents per dollar"


def _fmt_tenths_of_a_cent(value: float | None) -> str:
    return f"{100 * _require_number(value):.1f} cents per dollar"


def _fmt_corporate_base(value: float | None) -> str:
    return f"CBO's corporate receipts path \u00d7 {_require_number(value):.2f} base per dollar of receipts"


def _published(
    name: str,
    title: str,
    module: str,
    unit: str,
    source: str,
    notes: str,
    formatter: Callable[[float | None], str],
    in_methods_table: bool = False,
) -> ParameterSpec:
    """A number that CBO printed: a row of ``published_responses.csv``."""
    return ParameterSpec(
        id=name,
        name=title,
        module=module,
        unit=unit,
        provenance="agency",
        source=source,
        notes=notes,
        source_file="fiscal_model/data_files/economic_feedback/published_responses.csv",
        source_symbol=name,
        in_methods_table=in_methods_table,
        reader=_read_published(name),
        formatter=formatter,
    )


REGISTRY: tuple[ParameterSpec, ...] = (
    # Individual income tax
    ParameterSpec(
        id="eti",
        name="Elasticity of taxable income",
        module="individual_income",
        unit="elasticity",
        provenance="literature",
        source="Saez, Slemrod and Giertz (2012)",
        notes=(
            "For people whose income reaches the top bracket, when an individual income tax "
            "rate changes. api.py passes the same default for generic presets and custom "
            "requests. A payroll tax uses the same number for how strongly everybody's pay "
            "moves into untaxed benefits, which is an assumption."
        ),
        source_file="fiscal_model/policies_core.py",
        source_symbol="TaxPolicy.taxable_income_elasticity",
        in_methods_table=True,
        reader=_read_eti,
        formatter=_fmt_fixed(2),
    ),
    ParameterSpec(
        id="eti_below_top",
        name="Elasticity of taxable income below the top bracket",
        module="individual_income",
        unit="elasticity",
        provenance="agency",
        source="Joint Committee on Taxation, JCX-2-17, part IV",
        notes=(
            "The middle of the 0.00 to 0.06 that the Joint Committee's staff measured where the "
            "old 15% bracket ended. For the brackets from 24% to 35% it is an assumption."
        ),
        source_file="fiscal_model/behavioral_weight.py",
        source_symbol="OTHER_ELASTICITY",
        in_methods_table=True,
        reader=_read_eti_below_top,
        formatter=_fmt_fixed(2),
    ),
    ParameterSpec(
        id="eti_weight",
        name="Weight on the elasticity, rate changes",
        module="individual_income",
        unit="formula",
        provenance="literature",
        source=(
            "Saez, Slemrod and Giertz (2012), eq. 3; CBO publication 53724 and its income by "
            "tax bracket; IRS tax returns"
        ),
        notes=(
            "Computed for each proposal and year from CBO's tax rates and its projection of the "
            "income in each bracket. IRS returns say how that income is spread. People below "
            "the top bracket count at 12%, because their elasticity is 0.03 beside 0.25."
        ),
        source_file="fiscal_model/rate_base.py",
        source_symbol="base_above",
        in_methods_table=True,
        reader=_read_formula,
        formatter=_fmt_text(
            "old rate / (1 \u2212 old rate) \u00d7 all income of the people above the threshold "
            "/ their income above it"
        ),
    ),
    ParameterSpec(
        id="eti_weight_other",
        name="Weight on the elasticity, other income tax changes",
        module="individual_income",
        unit="multiplier",
        provenance="assumption",
        source="",
        notes=(
            "Flat weight applied to non-rate income tax changes and fallback cases "
            "where the bracket-specific weight does not apply."
        ),
        source_file="fiscal_model/behavioral_weight.py",
        source_symbol="LEGACY_WEIGHT",
        in_methods_table=False,
        reader=_read_legacy_weight,
        formatter=_fmt_fixed(1),
    ),
    ParameterSpec(
        id="mortgage_paid_down",
        name="Taken off because homeowners pay down their loans",
        module="individual_income",
        unit="share",
        provenance="literature",
        source="Poterba and Sinai (2008), NBER Working Paper 14253",
        notes=(
            "For an end to the deduction for mortgage interest. In the study it raises $72.4 billion "
            "at the law of 2003 if nobody reacts, and $61.9 billion once homeowners use some of their "
            "savings to pay down the loan. The same share comes off every year of the score."
        ),
        source_file="fiscal_model/tax_expenditures_core.py",
        source_symbol="OFFSET_MAGNITUDES",
        in_methods_table=False,
        reader=_read_mortgage_paid_down,
        formatter=_fmt_pct(1),
    ),
    # When income-tax money arrives
    ParameterSpec(
        id="arrival_rates",
        name="Paid in the same fiscal year: tax rates and the standard deduction",
        module="receipts_timing",
        unit="share",
        provenance="agency",
        source="Joint Committee on Taxation, JCX-67-17, rows A.1 to A.3",
        notes=(
            "The part of a tax year that arrives in the fiscal year of the same number. The rest "
            "arrives in the next one. Read from the last amounts of the 2017 law's rate cuts, which "
            "ended after 2025."
        ),
        source_file="fiscal_model/receipts_timing.py",
        source_symbol="RATES",
        in_methods_table=False,
        reader=_read_arrival("RATES"),
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="arrival_itemized",
        name="Paid in the same fiscal year: itemized deductions",
        module="receipts_timing",
        unit="share",
        provenance="agency",
        source="Joint Committee on Taxation, JCX-67-17, row D.1",
        notes=(
            "Read in the same way from the last amounts of the 2017 law's limits on itemized "
            "deductions."
        ),
        source_file="fiscal_model/receipts_timing.py",
        source_symbol="ITEMIZED_DEDUCTIONS",
        in_methods_table=False,
        reader=_read_arrival("ITEMIZED_DEDUCTIONS"),
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="arrival_child_credit",
        name="Paid in the same fiscal year: a child credit claimed on the return",
        module="receipts_timing",
        unit="share",
        provenance="agency",
        source="Joint Committee on Taxation, JCX-67-17, row C.1",
        notes=(
            "Read in the same way from the last amounts of the 2017 law's larger child credit. Part "
            "of it is refunded after the year has ended."
        ),
        source_file="fiscal_model/receipts_timing.py",
        source_symbol="CHILD_CREDIT",
        in_methods_table=False,
        reader=_read_arrival("CHILD_CREDIT"),
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="arrival_refunded_credit",
        name="Paid in the same fiscal year: credits that are mostly refunded",
        module="receipts_timing",
        unit="share",
        provenance="agency",
        source="Tax Policy Center, methodology for model revenue estimates",
        notes=(
            "Used for the earned income tax credit of workers without children, which families "
            "receive after they file."
        ),
        source_file="fiscal_model/receipts_timing.py",
        source_symbol="REFUNDED_CREDIT",
        in_methods_table=False,
        reader=_read_arrival("REFUNDED_CREDIT"),
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="arrival_paid_monthly",
        name="Paid in the same fiscal year: a credit paid every month",
        module="receipts_timing",
        unit="share",
        provenance="assumption",
        source="",
        notes=(
            "Nine of a calendar year's twelve monthly payments fall in the fiscal year of the "
            "same number."
        ),
        source_file="fiscal_model/receipts_timing.py",
        source_symbol="PAID_MONTHLY",
        in_methods_table=False,
        reader=_read_arrival("PAID_MONTHLY"),
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="arrival_minimum_tax",
        name="Paid in the same fiscal year: the alternative minimum tax",
        module="receipts_timing",
        unit="share",
        provenance="agency",
        source="Joint Committee on Taxation, JCX-67-17, row G",
        notes=(
            "In the first year of a change it is 10%, because people learn what they owe when they "
            "file."
        ),
        source_file="fiscal_model/receipts_timing.py",
        source_symbol="MINIMUM_TAX",
        in_methods_table=False,
        reader=_read_arrival("MINIMUM_TAX"),
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="arrival_gains",
        name="Paid in the same fiscal year: tax on capital gains",
        module="receipts_timing",
        unit="share",
        provenance="agency",
        source="CBO, letter on receipts from capital gains, February 23, 2006",
        notes=(
            "The share that fits CBO's tax by calendar year beside its receipts by fiscal year best, "
            "for 1990 to 2005."
        ),
        source_file="fiscal_model/receipts_timing.py",
        source_symbol="GAINS",
        in_methods_table=False,
        reader=_read_arrival("GAINS"),
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="arrival_gains_at_death",
        name="Paid in the same fiscal year: tax on gains at death",
        module="receipts_timing",
        unit="share",
        provenance="agency",
        source="IRS Publication 559 (2025)",
        notes=(
            "The last return of someone who has died is due in April of the next year."
        ),
        source_file="fiscal_model/receipts_timing.py",
        source_symbol="GAINS_AT_DEATH",
        in_methods_table=False,
        reader=_read_arrival("GAINS_AT_DEATH"),
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="arrival_wages",
        name="Part of a year's pay that is paid by the end of September",
        module="receipts_timing",
        unit="share",
        provenance="assumption",
        source="",
        notes=(
            "Pay is taken to be even over the year. The Social Security maximum counts a worker's "
            "pay from January on. So 58% of a year's tax above it is paid by the end of September, "
            "and 78% of the tax below it."
        ),
        source_file="fiscal_model/payroll.py",
        source_symbol="PAID_BY_SEPTEMBER",
        in_methods_table=False,
        reader=_read_paid_by_september,
        formatter=_fmt_pct(0),
    ),
    # Who can claim the child credit and the earned income credit
    ParameterSpec(
        id="share_without_ssn",
        name="Share of immigrants without a sign of legal residence who have no Social Security number",
        module="household_file",
        unit="share",
        provenance="assumption",
        source="",
        notes=(
            "Pew Research Center counts 14.0 million people without legal status in 2023, and about "
            "6.0 million of them had some protection from deportation. Of those, 5.0 million are taken "
            "to have a work permit and the number that comes with it. The 1.0 million who were released "
            "at the border are not among them. The weights keep the IRS's number of returns without "
            "such a number either way. With 50% or 80% in place of 64%, the scores of the proposals on "
            "the child credit and the earned income credit move by less than 1%."
        ),
        source_file="fiscal_model/microsim/work_numbers.py",
        source_symbol="SHARE_WITHOUT_NUMBER",
        in_methods_table=False,
        reader=_read_share_without_number,
        formatter=_fmt_pct(0),
    ),
    # Capital gains
    ParameterSpec(
        id="cg_elasticity_persistent",
        name="Capital gains realization elasticity, persistent",
        module="capital_gains",
        unit="elasticity",
        provenance="agency",
        source="U.S. Treasury, as reported in CRS R41364 (2026), Table 1",
        notes=(
            "Lasting realizations response to the tax rate, read at the 22% "
            "reference rate, so revenue peaks at a combined top rate near 31%. "
            "The Joint Committee on Taxation uses 0.68. The studies that CRS "
            "R48562 compares run from 0.22 to 0.98 at the same rate."
        ),
        source_file="fiscal_model/policies_core.py",
        source_symbol="CapitalGainsPolicy.persistent_elasticity",
        in_methods_table=True,
        reader=_read_cg_persistent,
        formatter=_fmt_fixed(2),
    ),
    ParameterSpec(
        id="cg_elasticity_transitory",
        name="Capital gains realization elasticity, first year",
        module="capital_gains",
        unit="elasticity",
        provenance="assumption",
        source="",
        notes=(
            "Added to the persistent response in the first year only, for long-term "
            "gains, because people can choose when to sell. The size is from Dowd, "
            "McClelland and Muthitacharoen (2015), who measure something slightly "
            "different: the whole response to a tax rate that changes for one year."
        ),
        source_file="fiscal_model/policies_core.py",
        source_symbol="CapitalGainsPolicy.transitory_elasticity",
        in_methods_table=True,
        reader=_read_cg_transitory,
        formatter=_fmt_fixed(2),
    ),
    ParameterSpec(
        id="cg_reference_rate",
        name="Capital gains elasticity reference rate",
        module="capital_gains",
        unit="rate",
        provenance="agency",
        source="CRS R48562 Table 4",
        notes=(
            "The tax rate at which both elasticities are read. CRS converts the "
            "estimates that it compares to the same rate."
        ),
        source_file="fiscal_model/policies_core.py",
        source_symbol="CapitalGainsPolicy.elasticity_reference_rate",
        in_methods_table=True,
        reader=_read_cg_reference_rate,
        formatter=_fmt_pct(0),
    ),
    # Corporate tax
    ParameterSpec(
        id="corporate_base_per_receipt_dollar",
        name="Corporate base",
        module="corporate",
        unit="ratio",
        provenance="agency",
        source="IRS SOI Table 11; Treasury Monthly Treasury Statement",
        notes=(
            "IRS SOI Table 11 credit-realized statutory base (TY2022) divided by "
            "Treasury Monthly Treasury Statement net corporate receipts (FY2022). "
            "It scales the corporate receipts CBO projects."
        ),
        source_file="fiscal_model/corporate.py",
        source_symbol="BASE_PER_DOLLAR_OF_RECEIPTS",
        in_methods_table=True,
        reader=_read_corporate_base_per_receipt,
        formatter=_fmt_corporate_base,
    ),
    ParameterSpec(
        id="corporate_credit_factor",
        name="Corporate marginal credit factor",
        module="corporate",
        unit="ratio",
        provenance="calibrated",
        source="Calibrated to Tax Foundation and PWBM",
        notes=(
            "Scales the credit-realized corporate base for section 38(c) credit "
            "carryforwards so a +1pp step matches the mean of Tax Foundation and "
            "PWBM; JCT's four Options rows are held out."
        ),
        source_file="fiscal_model/corporate.py",
        source_symbol="marginal_credit_factor",
        in_methods_table=False,
        reader=_read_corporate_credit_factor,
        formatter=_fmt_fixed(3),
    ),
    ParameterSpec(
        id="corp_profit_shifting_semi_elasticity",
        name="Corporate profit-shifting semi-elasticity",
        module="corporate",
        unit="elasticity",
        provenance="literature",
        source=(
            'Heckemeyer & Overesch, "Multinationals\' profit response to tax '
            'differentials: effect size and shifting channels" '
            "(ZEW Discussion Paper 13-045, 2013; Canadian Journal of Economics 50(4), 2017)"
        ),
        notes=(
            "Derived-mode behavioral response: each percentage point increase in the "
            "statutory corporate rate reduces reported pre-tax profits by this percentage."
        ),
        source_file="fiscal_model/corporate.py",
        source_symbol="PROFIT_SHIFTING_SEMI_ELASTICITY",
        in_methods_table=False,
        reader=_read_corp_profit_shifting,
        formatter=_fmt_fixed(1),
    ),
    ParameterSpec(
        id="corp_estimated_payment_same_fy",
        name="Corporate estimated-payment share in same fiscal year",
        module="corporate",
        unit="share",
        provenance="agency",
        source="IRC section 6655(c)(2)",
        notes=(
            "Share of a calendar-year corporate tax liability change collected in "
            "the same federal fiscal year; the remainder falls in the next fiscal year."
        ),
        source_file="fiscal_model/corporate.py",
        source_symbol="ESTIMATED_PAYMENT_SAME_FY_SHARE",
        in_methods_table=False,
        reader=_read_corp_same_fy_share,
        formatter=_fmt_pct(0),
    ),
    # The tax on stock buybacks
    ParameterSpec(
        id="buyback_fewer_per_point",
        name="Fall in buybacks for each point of tax",
        module="buyback_tax",
        unit="rate",
        provenance="literature",
        source="Bargeron, Bonaime, Guo, Moore, Obernberger & Zhou (2024), SSRN 4981522",
        notes=(
            "The study finds 5% to 10% fewer buybacks after the first point of tax. This is the "
            "middle. Giving every further point the same effect is an assumption."
        ),
        source_file="fiscal_model/buyback_tax.py",
        source_symbol="FEWER_BUYBACKS_PER_POINT",
        in_methods_table=False,
        reader=_read_buyback_constant("FEWER_BUYBACKS_PER_POINT"),
        formatter=_fmt_pct(1),
    ),
    ParameterSpec(
        id="buyback_more_dividends_per_point",
        name="Rise in dividends for each point of tax",
        module="buyback_tax",
        unit="rate",
        provenance="literature",
        source="Tax Policy Center, Matheson & Brosy (December 2021)",
        notes="Their estimate for the first point, given to every further point.",
        source_file="fiscal_model/buyback_tax.py",
        source_symbol="MORE_DIVIDENDS_PER_POINT",
        in_methods_table=False,
        reader=_read_buyback_constant("MORE_DIVIDENDS_PER_POINT"),
        formatter=_fmt_pct(1),
    ),
    ParameterSpec(
        id="buyback_dividends_per_dollar",
        name="Dividends for each dollar of taxed buybacks",
        module="buyback_tax",
        unit="ratio",
        provenance="literature",
        source="S&P Dow Jones Indices, release of December 18, 2025",
        notes=(
            "The S&P 500 companies over the twelve months to September 2025. Their tax came to "
            "0.40% of operating earnings, which gives the buybacks that the 1% was paid on."
        ),
        source_file="fiscal_model/buyback_tax.py",
        source_symbol="DIVIDENDS_PER_TAXED_DOLLAR",
        in_methods_table=False,
        reader=_read_buyback_constant("DIVIDENDS_PER_TAXED_DOLLAR"),
        formatter=_fmt_fixed(2),
    ),
    ParameterSpec(
        id="buyback_dividend_tax_gap",
        name="Income tax on dividends, above that on buybacks",
        module="buyback_tax",
        unit="rate",
        provenance="literature",
        source="Tax Policy Center, Brosy & Rosenthal (March 2024), table 3",
        notes=(
            "Averaged over everyone who holds U.S. stock. Foreign holders and accounts that pay "
            "no tax own most of it."
        ),
        source_file="fiscal_model/buyback_tax.py",
        source_symbol="TAX_GAP_PER_DOLLAR",
        in_methods_table=False,
        reader=_read_buyback_constant("TAX_GAP_PER_DOLLAR"),
        formatter=_fmt_tenths_of_a_cent,
    ),
    # The carbon tax
    ParameterSpec(
        id="carbon_same_fiscal_year",
        name="Carbon tax that arrives in the fiscal year of the same number",
        module="carbon_tax",
        unit="share",
        provenance="agency",
        source="Joint Committee on Taxation, JCX-54R-19 and JCX-24-20",
        notes=(
            "Of two increases in the tax on coal that ran for the calendar years 2020 and 2021, "
            "$240 million of $309 million arrive in the fiscal year of the same number."
        ),
        source_file="fiscal_model/data_files/energy/fuel_taxes_of_one_year.csv",
        source_symbol="IN_THE_SAME_FISCAL_YEAR",
        in_methods_table=False,
        reader=_read_carbon_same_fiscal_year,
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="carbon_response",
        name="Fall in CO2 when energy costs more",
        module="carbon_tax",
        unit="formula",
        provenance="agency",
        source="CBO, Carbon Price Model",
        notes=(
            "CBO drew the equations from a study of 2018 with more than a dozen models of the "
            "energy system. The response grows with the years since the start, most of all for "
            "electric power."
        ),
        source_file="fiscal_model/carbon_tax.py",
        source_symbol="sensitivity",
        in_methods_table=False,
        reader=_read_formula,
        formatter=_fmt_text("CBO's equation for each of three groups, by year and price"),
    ),
    # Tariffs
    ParameterSpec(
        id="tariff_same_fiscal_year",
        name="Duties that fall in the fiscal year of the same number",
        module="tariffs",
        unit="share",
        provenance="agency",
        source=_CBO_TARIFF_MODEL,
        notes="The rest of a calendar year's duties falls in the next fiscal year.",
        source_file="fiscal_model/tariff_model.py",
        source_symbol="SAME_FISCAL_YEAR",
        in_methods_table=False,
        reader=_read_tariff_constant("SAME_FISCAL_YEAR"),
        formatter=_fmt_fixed(4),
    ),
    ParameterSpec(
        id="tariff_absorbed_abroad",
        name="Part of an added tariff that sellers abroad absorb",
        module="tariffs",
        unit="share",
        provenance="agency",
        source=_CBO_TARIFF_MODEL,
        notes="Sellers abroad lower their prices by this share of the added duty.",
        source_file="fiscal_model/tariff_model.py",
        source_symbol="ABSORBED_ABROAD",
        in_methods_table=False,
        reader=_read_tariff_constant("ABSORBED_ABROAD"),
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="tariff_elasticity_between_countries",
        name="Elasticity between countries that sell the same good",
        module="tariffs",
        unit="elasticity",
        provenance="agency",
        source=_CBO_TARIFF_MODEL,
        notes=(
            "Each industry has a figure of its own. This is their average, weighted by 2024 "
            "imports, once the response is complete."
        ),
        source_file="fiscal_model/tariff_model.py",
        source_symbol="mean_elasticity()",
        in_methods_table=False,
        reader=_read_tariff_elasticity,
        formatter=_fmt_fixed(2),
    ),
    ParameterSpec(
        id="tariff_between_goods",
        name="Divisor for moves between the goods of an industry",
        module="tariffs",
        unit="ratio",
        provenance="agency",
        source=_CBO_TARIFF_MODEL,
        notes="An industry's elasticity between countries, divided by this.",
        source_file="fiscal_model/tariff_model.py",
        source_symbol="BETWEEN_GOODS",
        in_methods_table=False,
        reader=_read_tariff_constant("BETWEEN_GOODS"),
        formatter=_fmt_fixed(1),
    ),
    ParameterSpec(
        id="tariff_between_imports_and_home",
        name="Divisor for moves between imports and goods made here",
        module="tariffs",
        unit="ratio",
        provenance="agency",
        source=_CBO_TARIFF_MODEL,
        notes="An industry's elasticity between countries, divided by this.",
        source_file="fiscal_model/tariff_model.py",
        source_symbol="BETWEEN_IMPORTS_AND_HOME",
        in_methods_table=False,
        reader=_read_tariff_constant("BETWEEN_IMPORTS_AND_HOME"),
        formatter=_fmt_fixed(1),
    ),
    ParameterSpec(
        id="tariff_response_2026",
        name="Response to the tariffs in force, reached by 2026",
        module="tariffs",
        unit="share",
        provenance="agency",
        source=f"{_CBO_TARIFF_MODEL}, after Boehm, Levchenko & Pandalai-Nayar (2023)",
        notes=(
            "The path counts from the middle of 2025, when most of these tariffs or the ones "
            "they replaced began. It grows each year and is complete in 2034."
        ),
        source_file="fiscal_model/tariff_model.py",
        source_symbol="response_size(2026)",
        in_methods_table=False,
        reader=_read_tariff_response_2026,
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="tariff_response_first_year",
        name="Response to a new tariff, reached in its first year",
        module="tariffs",
        unit="share",
        provenance="agency",
        source=f"{_CBO_TARIFF_MODEL}, after Boehm, Levchenko & Pandalai-Nayar (2023)",
        notes="It grows each year and is complete in the tenth.",
        source_file="fiscal_model/tariff_model.py",
        source_symbol="response_size(year, begins=year)",
        in_methods_table=False,
        reader=_read_tariff_response_first_year,
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="tariff_offset_2025",
        name="Income and payroll taxes lost to a tariff or carbon tax, 2025",
        module="tariffs",
        unit="rate",
        provenance="agency",
        source="JCT, via CBO's tariff model",
        notes=(
            "Start of JCT's published offset path (2025OffsetPostHR1.csv in CBO's "
            "Conventional Tariff Analysis Model). Each year of a score uses its own rate."
        ),
        source_file="fiscal_model/tariff_model.py",
        source_symbol="offset_rate(2025)",
        in_methods_table=True,
        reader=_read_tariff_offset(2025),
        formatter=_fmt_fixed(3),
    ),
    ParameterSpec(
        id="tariff_offset_2035",
        name="Income and payroll taxes lost to a tariff or carbon tax, 2035",
        module="tariffs",
        unit="rate",
        provenance="agency",
        source="JCT, via CBO's tariff model",
        notes="End of JCT's published offset path. Each year of a score uses its own rate.",
        source_file="fiscal_model/tariff_model.py",
        source_symbol="offset_rate(2035)",
        in_methods_table=True,
        reader=_read_tariff_offset(2035),
        formatter=_fmt_fixed(3),
    ),
    ParameterSpec(
        id="tariff_economy",
        name="What a tariff does to the economy",
        module="tariffs",
        unit="formula",
        provenance="agency",
        source="CBO on the tariffs of 2025",
        notes=(
            "In June 2025 CBO found output 0.6% lower in 2035, and $300 billion of the savings lost "
            "with it, for tariffs that lower deficits by $2.5 trillion before interest over 11 years. "
            "A tariff page takes the same part of that for each dollar it raises. The amount includes "
            "changes in interest rates."
        ),
        source_file="fiscal_model/economic_feedback.py",
        source_symbol="tariff_estimate",
        in_methods_table=False,
        reader=_read_formula,
        formatter=_fmt_text("CBO's own estimate, in proportion to the money raised"),
    ),
    # The view with economic feedback: demand
    _published(
        "output_quarter_1",
        "Output from a dollar of demand, in the quarter it is spent",
        "demand_feedback",
        "multiplier",
        _KEY_METHODS,
        "The next quarters add 0.23 and 0.03. From the fourth on output falls back, as the "
        "Federal Reserve and prices adjust.",
        _fmt_fixed(2),
    ),
    ParameterSpec(
        id="output_in_two_years",
        name="Output from a dollar of demand, over two years",
        module="demand_feedback",
        unit="multiplier",
        provenance="agency",
        source=_KEY_METHODS,
        notes=(
            "The eight quarters together. A permanent change counts in full for two years, then "
            "for 75%, 50% and 25%, and from the sixth year on not at all."
        ),
        source_file="fiscal_model/economic_feedback.py",
        source_symbol="output_by_quarter()",
        in_methods_table=True,
        reader=_read_output_in_two_years,
        formatter=_fmt_fixed(2),
    ),
    _published(
        "spent_purchases",
        "Share spent: the government's own purchases",
        "demand_feedback",
        "share",
        _KEY_METHODS,
        "Every dollar the government spends on goods and services is demand.",
        _fmt_pct(0),
    ),
    _published(
        "spent_lowest_third",
        "Share spent: the lowest third of households",
        "demand_feedback",
        "share",
        _KEY_METHODS,
        "Where the calculator can work out each household's tax, a proposal gets the three shares "
        "by the households whose taxes change.",
        _fmt_pct(0),
        in_methods_table=True,
    ),
    _published(
        "spent_middle_third",
        "Share spent: the middle third",
        "demand_feedback",
        "share",
        _KEY_METHODS,
        "Also used for the 2025 law's deductions for tips, overtime, older people and car loans.",
        _fmt_pct(0),
        in_methods_table=True,
    ),
    _published(
        "spent_top_third",
        "Share spent: the top third",
        "demand_feedback",
        "share",
        _KEY_METHODS,
        "Also used for taxes on companies, estates and capital, because most of that money comes "
        "from the top third.",
        _fmt_pct(0),
        in_methods_table=True,
    ),
    _published(
        "spent_broad",
        "Share spent: a broad change",
        "demand_feedback",
        "share",
        _KEY_METHODS,
        "For money whose households are not worked out. It is the middle of the range that CBO "
        "gives for all tax changes and transfers of the 2025 law, 0.32 to 0.51.",
        _fmt_pct(0),
    ),
    _published(
        "spent_benefits",
        "Share spent: benefits and grants",
        "demand_feedback",
        "share",
        "CBO on the spending caps of 2023",
        "For Social Security benefits and the credits for clean energy and electric cars.",
        _fmt_pct(0),
    ),
    _published(
        "spent_premium_help",
        "Share spent: help with health premiums",
        "demand_feedback",
        "share",
        _KEY_METHODS,
        "For the credits that lower premiums.",
        _fmt_pct(0),
    ),
    _published(
        "spent_providers",
        "Share spent: payments to health providers",
        "demand_feedback",
        "share",
        _KEY_METHODS,
        "For payments that no service depends on. The drug pages use it.",
        _fmt_pct(0),
    ),
    # Work
    _published(
        "work_tenth_1",
        "Response of hours, lowest tenth of earners",
        "work_feedback",
        "elasticity",
        _LABOR_SUPPLY,
        "Percent more hours when a worker keeps 1% more of the last dollar of pay after income "
        "tax. The nine other tenths run from 0.28 down to 0.22.",
        _fmt_fixed(2),
        in_methods_table=True,
    ),
    _published(
        "work_tenth_10",
        "Response of hours, highest tenth",
        "work_feedback",
        "elasticity",
        _LABOR_SUPPLY,
        "The same for the four highest tenths.",
        _fmt_fixed(2),
        in_methods_table=True,
    ),
    _published(
        "work_second_earner",
        "Response of hours, second earners",
        "work_feedback",
        "elasticity",
        _LABOR_SUPPLY,
        "For the spouse who earns less.",
        _fmt_fixed(2),
    ),
    _published(
        "work_income",
        "Response of hours to income",
        "work_feedback",
        "elasticity",
        _LABOR_SUPPLY,
        "Percent more hours for 1% more income after tax. People with more money work a little less.",
        _fmt_fixed(2),
    ),
    _published(
        "work_years",
        "Years until work has changed in full",
        "work_feedback",
        "years",
        _KEY_METHODS,
        "A third of the change comes in each year.",
        _fmt_in("{:.0f} years"),
    ),
    _published(
        "output_from_hours",
        "Output from more hours",
        "work_feedback",
        "share",
        _KEY_METHODS,
        "Percent of output for 1% more hours worked.",
        _fmt_in("{:.1f}% for 1% more hours"),
        in_methods_table=True,
    ),
    _published(
        "jobs_from_hours",
        "Hours that come from more people at work",
        "work_feedback",
        "share",
        _KEY_METHODS,
        "The rest comes from people who work longer. The number of jobs counts the first part.",
        _fmt_pct(0),
    ),
    # Interest rates and capital
    _published(
        "normal_rate_from_debt",
        "Interest rates and government debt",
        "rates_feedback",
        "ratio",
        _KEY_METHODS,
        "How much debt equal to 1% of GDP raises the short-term rate that the Federal Reserve "
        "steers toward.",
        _fmt_in("{:.1f} basis points per point of GDP", 100.0),
        in_methods_table=True,
    ),
    _published(
        "long_rate_from_debt",
        "The premium on 10-year rates",
        "rates_feedback",
        "ratio",
        _KEY_METHODS,
        "What the same debt adds to the 10-year rate beside the average of the short-term rates "
        "expected over ten years.",
        _fmt_in("{:.1f} basis points per point of GDP", 100.0),
    ),
    ParameterSpec(
        id="rate_from_hours",
        name="Interest rates and the workforce",
        module="rates_feedback",
        unit="ratio",
        provenance="agency",
        source=_RULES_OF_THUMB,
        notes="In CBO's example a labor force that is 1% smaller lowers most Treasury rates by this much.",
        source_file="fiscal_model/economic_feedback.py",
        source_symbol="rate_from_hours()",
        in_methods_table=False,
        reader=_read_feedback("rate_from_hours"),
        formatter=_fmt_in("{:.0f} basis points for 1% more hours", 100.0),
    ),
    _published(
        "funds_rate_step",
        "How fast the Federal Reserve moves",
        "rates_feedback",
        "share",
        _KEY_METHODS,
        "The part of the way toward the normal rate that the federal funds rate goes in a quarter.",
        _fmt_in("{:.0%} of the way each quarter"),
    ),
    ParameterSpec(
        id="unemployment_from_output",
        name="Unemployment and output",
        module="rates_feedback",
        unit="ratio",
        provenance="agency",
        source="CBO's output gap and unemployment gap, 1965 to 2019",
        notes=(
            "Points of unemployment for output that is 1% higher because of demand. It is the line "
            "that fits the two series best. The Federal Reserve answers it with one point of the "
            "funds rate for each point."
        ),
        source_file="fiscal_model/data_files/economic_feedback/from_cbo_data.csv",
        source_symbol="unemployment_from_output",
        in_methods_table=False,
        reader=_read_worked_out("unemployment_from_output"),
        formatter=_fmt_in("{:.2f} point for 1% more output"),
    ),
    _published(
        "investment_from_long_rate",
        "Investment and the 10-year rate",
        "rates_feedback",
        "ratio",
        _KEY_METHODS,
        "Private investment when the 10-year rate is one point higher. The capital stock follows "
        "investment over many years.",
        _fmt_in("{:.1f}% for one point"),
        in_methods_table=True,
    ),
    _published(
        "output_from_capital",
        "Output from more capital",
        "rates_feedback",
        "share",
        _KEY_METHODS,
        "Percent of output for 1% more capital. The two pages on the corporate rate and the page on "
        "equipment add a calculation of their own, listed at the end of this page.",
        _fmt_in("{:.1f}% for 1% more capital"),
        in_methods_table=True,
    ),
    # The budget
    ParameterSpec(
        id="revenue_per_dollar_output",
        name="Revenue from extra output",
        module="budget_feedback",
        unit="rate",
        provenance="agency",
        source=_RULES_OF_THUMB,
        notes=(
            "Worked out from two of CBO's examples, a smaller labor force and slower growth of "
            "productivity: revenue and the benefits that move with pay, over the output lost. "
            "They give 16.6 and 18.3 cents."
        ),
        source_file="fiscal_model/economic_feedback.py",
        source_symbol="feedback_per_dollar()",
        in_methods_table=True,
        reader=_read_feedback("feedback_per_dollar"),
        formatter=_fmt_cents_per_dollar,
    ),
    ParameterSpec(
        id="refinanced_since",
        name="Debt that pays the new rate",
        module="budget_feedback",
        unit="formula",
        provenance="agency",
        source=_RULES_OF_THUMB,
        notes=(
            "A change in rates reaches the debt as it is refinanced. The shares are worked out from "
            "what CBO says 0.1 point more on all Treasury rates costs in each year."
        ),
        source_file="fiscal_model/economic_feedback.py",
        source_symbol="refinanced_since()",
        in_methods_table=True,
        reader=_read_formula,
        formatter=_fmt_refinanced,
    ),
    ParameterSpec(
        id="interest_on_added_debt",
        name="Interest on added debt",
        module="budget_feedback",
        unit="rate",
        provenance="agency",
        source="CBO's budget file of February 2026",
        notes=(
            "The rate behind the interest that CBO adds to four scenarios for discretionary spending. "
            "From 2027 on it is between 3.72% and 3.87% in every one of them."
        ),
        source_file="fiscal_model/data_files/economic_feedback/from_cbo_data.csv",
        source_symbol="interest_on_added_debt",
        in_methods_table=True,
        reader=_read_worked_out("interest_on_added_debt"),
        formatter=_fmt_in("{:.1f}% a year"),
    ),
    # The capital of companies
    ParameterSpec(
        id="labor_share",
        name="Labor share",
        module="supply_feedback",
        unit="share",
        provenance="agency",
        source="BLS",
        notes=(
            "Labor's share of output in the Cobb-Douglas production function, one minus "
            "the capital share. The calculation for companies' capital reads the capital share."
        ),
        source_file="fiscal_model/constants.py",
        source_symbol="LABOR_SHARE",
        in_methods_table=True,
        reader=_read_labor_share,
        formatter=_fmt_fixed(2),
    ),
    ParameterSpec(
        id="capital_share",
        name="Capital share",
        module="supply_feedback",
        unit="share",
        provenance="agency",
        source="BLS",
        notes=(
            "Read by the calculation for companies' capital, which only the pages on the corporate "
            "rate and on equipment have. The model behind the Generations page uses the same value."
        ),
        source_file="fiscal_model/constants.py",
        source_symbol="CAPITAL_SHARE",
        in_methods_table=True,
        reader=_read_capital_share,
        formatter=_fmt_fixed(2),
    ),
    ParameterSpec(
        id="corp_depreciation",
        name="Corporate capital depreciation rate",
        module="supply_feedback",
        unit="rate",
        provenance="agency",
        source="BEA Fixed Asset Accounts",
        notes=(
            "The part of the capital stock that wears out in a year. It sets how fast capital "
            "follows a change in taxes or in interest rates."
        ),
        source_file="fiscal_model/models/olg/parameters.py",
        source_symbol="OLGParameters.delta",
        in_methods_table=True,
        reader=_read_corp_depreciation,
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="corp_capital_output_ratio",
        name="Corporate capital-to-output ratio",
        module="supply_feedback",
        unit="ratio",
        provenance="agency",
        source="BEA Fixed Asset Accounts",
        notes=(
            "Capital over a year's output. It sets the baseline cost of using capital in the "
            "calculation for companies."
        ),
        source_file="fiscal_model/models/olg/calibration.py",
        source_symbol="calibrate_beta(target_ky_ratio)",
        in_methods_table=True,
        reader=_read_corp_ky_ratio,
        formatter=_fmt_fixed(1),
    ),
    ParameterSpec(
        id="c_corp_capital_share",
        name="C-corporation share of capital",
        module="supply_feedback",
        unit="formula",
        provenance="agency",
        source="CBO publication 53724",
        notes=(
            "Read back each year from CBO's capital-weighted effective marginal "
            "tax rates on C-corporations, pass-throughs, business, housing and overall capital."
        ),
        source_file="fiscal_model/supply_channel.py",
        source_symbol="c_corp_capital_share",
        in_methods_table=True,
        reader=_read_formula,
        formatter=_fmt_text("Read back from CBO's marginal tax rates"),
    ),
)


def _serialize(spec: ParameterSpec) -> dict[str, Any]:
    value = spec.reader()
    return {
        "id": spec.id,
        "name": spec.name,
        "module": spec.module,
        "value": value,
        "unit": spec.unit,
        "display": spec.formatter(value),
        "provenance": spec.provenance,
        "source": spec.source,
        "notes": spec.notes,
        "source_file": spec.source_file,
        "source_symbol": spec.source_symbol,
        "in_methods_table": spec.in_methods_table,
    }


def registry_payload() -> dict[str, Any]:
    """Build the JSON-ready parameter registry by reading live values at call time."""
    return {
        "schema": REGISTRY_SCHEMA,
        "parameters": [_serialize(spec) for spec in REGISTRY],
    }


__all__ = [
    "MODULE_ORDER",
    "REGISTRY",
    "REGISTRY_SCHEMA",
    "VALID_PROVENANCES",
    "VALID_UNITS",
    "ParameterSpec",
    "registry_payload",
]
