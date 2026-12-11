"""Lane BT1, step 1: what the two gains-at-death constructions measure.

Prints one reconciliation table and changes nothing.  Every model figure is
read from ``CapitalGainsBaseline``; the Treasury figures are transcribed from
Office of Tax Analysis, "The Step-Up Basis of Capital Gains at Death" (2014),
https://home.treasury.gov/system/files/131/Step-Up-Basis-2014.pdf, pages 1-2,
and are a check on the flow, never an input and never a target.

    python scripts/gains_at_death_reconciliation.py [--year 2025] [--json]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fiscal_model.data.capital_gains import CapitalGainsBaseline

#: Treasury OTA (2014), 2010 deaths, 2010 Survey of Consumer Finances portfolios
#: of living families of about the same age combined with CDC deaths by age.
TREASURY_2014 = {
    "year": 2010,
    "deaths_75_plus_millions": 1.391,  # p. 2, CDC
    "deaths_under_75_millions": 1.1,  # p. 2
    "net_worth_75_plus_billions": 800.0,  # p. 2, "after adjusting average net worth for the married decedents"
    "residence_gains_75_plus_billions": 135.0,  # p. 2, 17.3% of net worth
    "other_real_estate_gains_75_plus_billions": 50.0,  # p. 2, 6.5%
    "business_financial_gains_75_plus_billions": 70.0,  # p. 2, 8.6%
    "taxable_gains_ex_residence_75_plus_billions": 115.0,  # p. 2, after loss carryforwards
    "average_marginal_rate": 0.14,  # p. 2
    "tax_expenditure_75_plus_billions": 16.1,  # p. 2
    "tax_expenditure_under_75_billions": 11.1,  # p. 2
}


def reconciliation(year: int = 2025) -> dict[str, object]:
    base = CapitalGainsBaseline()
    params = base._parameters
    net_worth = base.household_net_worth_billions(year)
    stock = base.accrued_gains_stock_billions(year)
    exit_rate = base.death_exit_rate()
    flow_pw = base.gains_at_death_billions(year)
    estates_pw = net_worth * params["estate_flow_rate"]
    flow_stock = stock * exit_rate
    estates_stock = net_worth * exit_rate
    households = params["households_millions"] * 1e6

    t = TREASURY_2014
    deflator = (1.0 + params["household_net_worth_growth_rate"]) ** (year - int(t["year"]))
    t_gains_75 = (
        t["residence_gains_75_plus_billions"]
        + t["other_real_estate_gains_75_plus_billions"]
        + t["business_financial_gains_75_plus_billions"]
    )
    t_taxable_all = (t["tax_expenditure_75_plus_billions"] + t["tax_expenditure_under_75_billions"]) / t[
        "average_marginal_rate"
    ]
    return {
        "year": year,
        "household_net_worth_billions": net_worth,
        "stock": {
            "accrued_gains_billions": stock,
            "share_of_net_worth": params["accrued_gain_share_of_net_worth"],
            "unit": "dollars; every household and every asset in DFA net worth",
        },
        "construction_estate_flow": {
            "estates_billions": estates_pw,
            "estates_share_of_net_worth": params["estate_flow_rate"],
            "gain_share_of_estates": params["gain_share_of_estates"],
            "gains_at_death_billions": flow_pw,
            "implied_exit_of_stock": flow_pw / stock,
            "unit": "dollars; estates that do not pass to a surviving spouse; 1998 SCF",
        },
        "construction_stock_times_mortality": {
            "estates_billions": estates_stock,
            "exit_rate": exit_rate,
            "gains_at_death_billions": flow_stock,
            "decedent_households": households * exit_rate,
            "unit": "dollars; whole-household wealth at the death of the reference person, spouse or not",
        },
        "ratio_of_the_two_flows": flow_stock / flow_pw,
        "treasury_2014_check": {
            "year": t["year"],
            "net_worth_75_plus_billions": t["net_worth_75_plus_billions"],
            "net_worth_per_decedent_75_plus_dollars": t["net_worth_75_plus_billions"] * 1e3 / t["deaths_75_plus_millions"],
            "gains_75_plus_billions": t_gains_75,
            "gain_share_of_net_worth_75_plus": t_gains_75 / t["net_worth_75_plus_billions"],
            "residence_share_of_gains_75_plus": t["residence_gains_75_plus_billions"] / t_gains_75,
            "taxable_gains_ex_residence_all_ages_billions": t_taxable_all,
            "model_estates_estate_flow_in_2010_billions": estates_pw / deflator,
            "model_estates_stock_times_mortality_in_2010_billions": estates_stock / deflator,
            "model_gains_estate_flow_in_2010_billions": flow_pw / deflator,
            "model_gains_stock_times_mortality_in_2010_billions": flow_stock / deflator,
            "deflator_note": "model figures carried back on the module's own net-worth growth rate; "
            "actual 2010 net worth was below that trend, so the model's 2010 figures are, if anything, overstated",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2025)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    r = reconciliation(args.year)
    if args.json:
        print(json.dumps(r, indent=2))
        return 0
    a, b, t = r["construction_estate_flow"], r["construction_stock_times_mortality"], r["treasury_2014_check"]
    print(f"Gains at death, {r['year']}: two constructions and one outside check (no model change)\n")
    print(f"Household net worth                      ${r['household_net_worth_billions']:>10,.0f}B")
    print(f"1. Stock of accrued gains ({r['stock']['share_of_net_worth']:.1%} of it)    ${r['stock']['accrued_gains_billions']:>10,.0f}B")
    print("2. Flow at death                         estate flow   stock x mortality")
    print(f"   estates                               ${a['estates_billions']:>8,.0f}B   ${b['estates_billions']:>8,.0f}B")
    print(f"   share of net worth                    {a['estates_share_of_net_worth']:>9.3%}   {b['exit_rate']:>9.3%}")
    print(f"   gains                                 ${a['gains_at_death_billions']:>8,.1f}B   ${b['gains_at_death_billions']:>8,.1f}B")
    print(f"   ratio                                 {r['ratio_of_the_two_flows']:.2f}")
    print(f"\nTreasury (2014), {t['year']} deaths")
    print(f"   net worth of decedents 75+            ${t['net_worth_75_plus_billions']:,.0f}B (${t['net_worth_per_decedent_75_plus_dollars']:,.0f} each)")
    print(f"   their unrealized gains                ${t['gains_75_plus_billions']:,.0f}B ({t['gain_share_of_net_worth_75_plus']:.1%} of net worth; {t['residence_share_of_gains_75_plus']:.1%} of it residences)")
    print(f"   taxable gains outside residences, all ages   ${t['taxable_gains_ex_residence_all_ages_billions']:,.0f}B")
    print(f"   module in {t['year']}: estates ${t['model_estates_estate_flow_in_2010_billions']:,.0f}B or ${t['model_estates_stock_times_mortality_in_2010_billions']:,.0f}B; "
          f"gains ${t['model_gains_estate_flow_in_2010_billions']:,.0f}B or ${t['model_gains_stock_times_mortality_in_2010_billions']:,.0f}B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
