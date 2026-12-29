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

MODULE_ORDER: tuple[str, ...] = (
    "individual_income",
    "receipts_timing",
    "capital_gains",
    "corporate",
    "buyback_tax",
    "tariffs",
    "demand_feedback",
    "supply_feedback",
)

VALID_UNITS: frozenset[str] = frozenset(
    {"elasticity", "multiplier", "share", "rate", "ratio", "formula"}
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


def _read_frbus_default(param_name: str) -> Callable[[], float]:
    def _reader() -> float:
        from fiscal_model.models.macro_adapter_frbus import FRBUSAdapterLite

        return _signature_default(FRBUSAdapterLite.__init__, param_name)

    return _reader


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


def _fmt_multiplier_decay(value: float | None) -> str:
    num = _require_number(value)
    return f"{num:.2f} (fading {1.0 - num:.0%} a year)"


def _fmt_crowding_out(value: float | None) -> str:
    return f"{_require_number(value):.0%} per $1T of deficits added or avoided"


def _fmt_cents_per_dollar(value: float | None) -> str:
    return f"{round(_require_number(value) * 100)} cents per dollar"


def _fmt_tenths_of_a_cent(value: float | None) -> str:
    return f"{100 * _require_number(value):.1f} cents per dollar"


def _fmt_corporate_base(value: float | None) -> str:
    return f"CBO's corporate receipts path \u00d7 {_require_number(value):.2f} base per dollar of receipts"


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
    # Capital gains
    ParameterSpec(
        id="cg_elasticity_persistent",
        name="Capital gains realization elasticity, persistent",
        module="capital_gains",
        unit="elasticity",
        provenance="literature",
        source="Dowd, McClelland and Muthitacharoen (2015); CRS R48562",
        notes=(
            "Lasting realizations response to the tax rate, defined at the 22% "
            "reference rate, so revenue peaks at a combined top rate near 31%."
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
        provenance="literature",
        source="Dowd, McClelland and Muthitacharoen (2015); CRS R48562",
        notes=(
            "First-year retiming response on realized long-term gains, "
            "defined at the 22% reference rate."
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
        notes="The tax rate the persistent and transitory realization elasticities are evaluated at.",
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
        name="Tariff income and payroll offset, 2025",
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
        name="Tariff income and payroll offset, 2035",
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
    # Demand-side feedback
    ParameterSpec(
        id="spending_multiplier_y1",
        name="Spending multiplier, year 1",
        module="demand_feedback",
        unit="multiplier",
        provenance="calibrated",
        source="FRB/US calibration",
        notes=(
            "First-year output effect per dollar of federal outlays in FRB/US-Lite, "
            "the adapter the site's dynamic view instantiates with default arguments."
        ),
        source_file="fiscal_model/models/macro_adapter_frbus.py",
        source_symbol="FRBUSAdapterLite.__init__(spending_multiplier)",
        in_methods_table=True,
        reader=_read_frbus_default("spending_multiplier"),
        formatter=_fmt_fixed(1),
    ),
    ParameterSpec(
        id="multiplier_decay",
        name="Annual multiplier retention",
        module="demand_feedback",
        unit="share",
        provenance="calibrated",
        source="FRB/US calibration",
        notes="Share of each year's fiscal impulse carried into the next year in FRB/US-Lite.",
        source_file="fiscal_model/models/macro_adapter_frbus.py",
        source_symbol="FRBUSAdapterLite.__init__(multiplier_decay)",
        in_methods_table=True,
        reader=_read_frbus_default("multiplier_decay"),
        formatter=_fmt_multiplier_decay,
    ),
    ParameterSpec(
        id="tax_multiplier_y1",
        name="Tax multiplier, year 1",
        module="demand_feedback",
        unit="multiplier",
        provenance="calibrated",
        source="FRB/US calibration",
        notes=(
            "First-year output effect per dollar of higher federal receipts in "
            "FRB/US-Lite; negative because a tax increase lowers output and a cut raises it."
        ),
        source_file="fiscal_model/models/macro_adapter_frbus.py",
        source_symbol="FRBUSAdapterLite.__init__(tax_multiplier)",
        in_methods_table=True,
        reader=_read_frbus_default("tax_multiplier"),
        formatter=_fmt_fixed(1),
    ),
    ParameterSpec(
        id="demand_retention",
        name="Demand effect kept each year",
        module="demand_feedback",
        unit="share",
        provenance="calibrated",
        source="FRB/US calibration (monetary offset)",
        notes=(
            "Annual retention of the demand effect as the Federal Reserve leans "
            "against the impulse and output returns to potential."
        ),
        source_file="fiscal_model/models/macro_adapter_frbus.py",
        source_symbol="FRBUSAdapterLite.__init__(monetary_offset)",
        in_methods_table=True,
        reader=_read_frbus_default("monetary_offset"),
        formatter=_fmt_pct(0),
    ),
    ParameterSpec(
        id="crowding_out",
        name="Crowding out",
        module="demand_feedback",
        unit="rate",
        provenance="assumption",
        source="",
        notes=(
            "No study is behind this value. Each $1 trillion that a proposal adds to "
            "deficits lowers output by this share of the demand effect, and each "
            "$1 trillion of deficit reduction raises output by as much. The most it can "
            "take away or give back is the whole effect."
        ),
        source_file="fiscal_model/models/macro_adapter_frbus.py",
        source_symbol="FRBUSAdapterLite.__init__(crowding_out)",
        in_methods_table=True,
        reader=_read_frbus_default("crowding_out"),
        formatter=_fmt_crowding_out,
    ),
    ParameterSpec(
        id="revenue_per_dollar_output",
        name="Revenue from extra output",
        module="demand_feedback",
        unit="rate",
        provenance="agency",
        source="CBO",
        notes=(
            "Combined federal revenue-to-GDP feedback ratio applied to both "
            "demand-side and supply-side output changes in FRB/US-Lite."
        ),
        source_file="fiscal_model/models/macro_adapter_frbus.py",
        source_symbol="FRBUSAdapterLite.__init__(marginal_tax_rate)",
        in_methods_table=True,
        reader=_read_frbus_default("marginal_tax_rate"),
        formatter=_fmt_cents_per_dollar,
    ),
    # Supply-side feedback
    ParameterSpec(
        id="labor_share",
        name="Labor share",
        module="supply_feedback",
        unit="share",
        provenance="agency",
        source="BLS",
        notes=(
            "Labor's share of output in the Cobb-Douglas production function, one minus "
            "the capital share. The corporate capital channel reads the capital share."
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
            "Read by the corporate capital channel in dynamic scoring. "
            "The model behind the Generations page uses the same value."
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
        notes="Annual capital depreciation rate read by the corporate capital channel in dynamic scoring.",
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
        notes="Target K/Y ratio read by the corporate capital channel to set the baseline user cost of capital.",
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
