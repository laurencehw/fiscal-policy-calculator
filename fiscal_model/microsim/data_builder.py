"""Build the household file: the tax returns that the people in a Census survey could file.

The survey is the Annual Social and Economic Supplement of March 2024, which asks about 2023.
:mod:`fiscal_model.microsim.tax_units` sorts its people into returns by CBO's published rules,
and this module adds up what each return reports.

One row per return
------------------
``wages``, ``self_employment`` (farms included), ``interest_income``, ``dividend_income``,
``capital_gains``, ``retirement_income`` (pensions, annuities and withdrawals), ``unemployment``
and ``other_income`` (rents, estates and trusts, alimony) belong to the filer and the spouse.
``wages_spouse`` is the spouse's part of ``wages``, because Social Security's maximum counts each
person's wages alone.
``agi`` is their sum and the taxable part of ``social_security``. The deductions that come
before that line on the tax form, about 1% of income, are left out.

A dependent with income of their own has a row too. There ``claimed`` is 1, ``member_count`` is
0 because the person already counts on the family's return, and the standard deduction is
smaller. ``student_head`` and ``student_spouse`` mark those who were enrolled full time at a
school or college in the month of the survey.

``head_of_household`` marks an unmarried filer with a dependent, unless somebody else in the
home has more income. The law gives that status to a person who pays more than half of what
the home costs (26 U.S.C. 2(b)). The survey does not ask who pays, so income stands in for it,
with all of Social Security in it. CBO's programs give the status to every unmarried filer with
a dependent. The parents that this leaves out are single filers with children.

Dependents
----------
``children`` counts qualifying children under 17, who bring the child credit. The bands
``dependents_under_6`` to ``dependents_19_and_over`` count qualifying children by age. The last
one holds students up to 23 and disabled children of any age, who count for the earned income
credit. ``dependent_count`` also has the other relatives.

Who may have no Social Security number
--------------------------------------
``filer_may_lack_number`` is 1 where the filer, and the spouse of a couple, are not citizens and
their answers show no sign of legal residence. The columns that end in ``_may_lack_number`` count
the children of each band for whom that holds. :mod:`fiscal_model.microsim.work_numbers` has the
signs and says what is made of them.

Households
----------
CBO ranks households, so each row keeps ``household_id``, ``household_weight`` and
``household_persons`` as the Census Bureau gives them. ``member_count`` adds up to
``household_persons`` in every household.

Source (owner Decision 4)
-------------------------
The survey is fetched by script at build time and never vendored.
``scripts/fetch_cps_asec.py`` downloads the archive to a cache outside the repository and
checks its SHA-256. Run

    python -m fiscal_model.microsim.data_builder --fetch

to fetch, check, extract and build, or pass ``--data-dir DIR`` for an extract you have. Only
the derived file is under version control, beside a ``*.provenance.json`` that names the
archive. The provenance is not a header inside the CSV because several callers read the file
with a bare ``pandas.read_csv``.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from . import tax_units, work_numbers

#: The March survey the file is made from, and the year of its incomes.
SURVEY_YEAR = 2024
INCOME_YEAR = 2023

# ---------------------------------------------------------------------------
# Identity of the source archive
# ---------------------------------------------------------------------------
#
# These live in the package rather than in ``scripts/fetch_cps_asec.py``, and
# the script imports them from here. The archive's identity is part of the
# derived file's provenance, which every install must be able to state; the
# fetching is a build-time action that only a checkout needs. Putting the
# constants in the script and reading them back would make writing provenance
# depend on ``scripts/`` being present.

#: Census landing page for the 2024 ASEC public-use files.
ASEC_LANDING_PAGE = (
    "https://www.census.gov/data/datasets/2024/demo/cps/cps-asec-2024.html"
)

#: Census Bureau URL for the 2024 ASEC public-use CSV archive.
ASEC_2024_URL = (
    "https://www2.census.gov/programs-surveys/cps/datasets/2024/march/"
    "asecpub24csv.zip"
)

#: Archive filename inside the cache directory.
ASEC_2024_ARCHIVE = "asecpub24csv.zip"

#: SHA-256 of the archive as published (Last-Modified 2024-09-10,
#: Content-Length 148,664,101), verified 2026-09-02.
ASEC_2024_SHA256 = "cdb39cdac34bef99dd0940ab28e306f692404c2eea44d85dfd634214872a0a09"

#: Expected size in bytes, checked before the (slower) hash.
ASEC_2024_BYTES = 148_664_101

#: The members the builder reads: people, households and families. The replicate-weight file is
#: not extracted, because nothing in this repository reads it.
ASEC_2024_MEMBERS = ("pppub24.csv", "hhpub24.csv", "ffpub24.csv")


def _fetch_module():
    """Import ``scripts/fetch_cps_asec.py`` lazily.

    It lives in ``scripts/`` rather than the package because *fetching* is a
    build-time action, not a runtime dependency: nothing an app user runs
    imports it, and only ``--fetch`` calls this. Writing provenance does not,
    which is why the archive constants above are the package's own.
    """
    import importlib.util

    path = Path(__file__).resolve().parents[2] / "scripts" / "fetch_cps_asec.py"
    spec = importlib.util.spec_from_file_location("fetch_cps_asec", path)
    if spec is None or spec.loader is None:  # pragma: no cover - packaging guard
        raise RuntimeError(f"Cannot load the CPS fetch script from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


#: What a return reports, from the categories in :func:`tax_units.add_incomes`.
INCOME_CATEGORIES: dict[str, tuple[str, ...]] = {
    "wages": ("wage",),
    "self_employment": ("self_employment",),
    "interest_income": ("interest",),
    "dividend_income": ("dividends",),
    "capital_gains": ("capital_gains",),
    "retirement_income": ("pensions", "annuities", "distributions"),
    "unemployment": ("unemployment",),
    "other_income": ("rents", "estates_trusts", "alimony"),
}

#: Income under the tax on net investment income.
INVESTMENT_CATEGORIES = ("interest", "dividends", "capital_gains", "rents", "estates_trusts")

#: Qualifying children by age: the first year of each band and the first year after it.
AGE_BANDS: dict[str, tuple[int, int]] = {
    "dependents_under_6": (0, 6),
    "dependents_6_to_16": (6, 17),
    "dependents_age_17": (17, 18),
    "dependents_age_18": (18, 19),
    "dependents_19_and_over": (19, 200),
}

#: The survey's code for people enrolled full time (``A_FTPT``).
_FULL_TIME = 1

OUTPUT_COLUMNS = [
    "id",
    "household_id",
    "household_weight",
    "household_persons",
    "member_count",
    "dependent_count",
    *AGE_BANDS,
    "weight",
    *INCOME_CATEGORIES,
    "investment_income",
    "social_security",
    "children",
    "married",
    "head_of_household",
    "claimed",
    "age_head",
    "age_spouse",
    "student_head",
    "student_spouse",
    "wages_spouse",
    "state_fips",
    "agi",
    *work_numbers.SURVEY_COLUMNS,
]


def _reported(people: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """What the people of each return report together, and its adjusted gross income."""
    parts = {part for parts in INCOME_CATEGORIES.values() for part in parts}
    totals = people.groupby(keys)[[*sorted(parts), "social_security"]].sum()
    reported = pd.DataFrame(
        {name: totals[list(parts)].sum(axis=1) for name, parts in INCOME_CATEGORIES.items()}
    )
    income = reported.sum(axis=1)
    reported["investment_income"] = totals[list(INVESTMENT_CATEGORIES)].sum(axis=1)
    reported["social_security"] = totals["social_security"]
    couple = (people["status"] == tax_units.SPOUSE).groupby([people[k] for k in keys]).any()
    first = np.where(couple, 32_000.0, 25_000.0)
    second = np.where(couple, 44_000.0, 34_000.0)
    taxed = tax_units.taxable_benefits(income, totals["social_security"], first, second)
    return reported.assign(married=couple.astype(int), agi=income + taxed)


def construct_tax_units(persons: pd.DataFrame, income_year: int = INCOME_YEAR) -> pd.DataFrame:
    """One row for every return that the survey's people could file.

    ``persons`` comes from :func:`tax_units.read_persons`. A return's weight is that of its
    first filer (``MARSUPWT``, with two implied decimals like the household's).
    """
    people = tax_units.assign(tax_units.add_incomes(persons), income_year)
    people["may_lack_number"] = work_numbers.may_lack_number(people)
    unit = ["h_seq", "unit"]
    filer = people["status"].isin((tax_units.HEAD, tax_units.SPOUSE))
    child = people["status"] == tax_units.CHILD

    members = people.groupby(unit)
    by_unit = [people[key] for key in unit]
    counts = {
        "member_count": members.size(),
        "dependent_count": (~filer).groupby(by_unit).sum(),
    }
    for band, (first, after) in AGE_BANDS.items():
        inside = child & (people["a_age"] >= first) & (people["a_age"] < after)
        counts[band] = inside.groupby(by_unit).sum()
        may_lack = inside & people["may_lack_number"]
        counts[work_numbers.CHILD_MAY_LACK[band]] = may_lack.groupby(by_unit).sum()
    spouse = people["status"] == tax_units.SPOUSE
    counts["age_spouse"] = people["a_age"].where(spouse, 0).groupby(by_unit).max()
    counts["student_spouse"] = (spouse & (people["a_ftpt"] == _FULL_TIME)).groupby(by_unit).max()
    counts["wages_spouse"] = people["wage"].where(spouse, 0).groupby(by_unit).sum()
    family = _reported(people[filer], unit).join(pd.DataFrame(counts))
    family["claimed"] = 0
    money = family[list(INCOME_CATEGORIES)].sum(axis=1) + family["social_security"]
    has_the_most = money >= money.groupby(level="h_seq").transform("max")
    family["head_of_household"] = (
        (family["married"] == 0) & (family["dependent_count"] > 0) & has_the_most
    ).astype(int)

    # A dependent with income of their own can file as well, on a row without members.
    earns = ~filer & ((people["gross_income"] != 0) | (people["wage"] != 0))
    dependent = people[earns].assign(unit=people["p_seq"])
    own = _reported(dependent, unit).assign(claimed=1, married=0)

    returns = pd.concat([family, own]).fillna(0).sort_index().reset_index()
    first_filer = people.set_index(["h_seq", "p_seq"])[
        ["a_age", "a_ftpt", "marsupwt", "hsup_wgt", "h_numper", "gestfips", "may_lack_number"]
    ]
    returns = returns.join(first_filer, on=unit)
    returns = returns.assign(
        id=returns["h_seq"] * 100 + returns["unit"],
        household_id=returns["h_seq"],
        household_weight=returns["hsup_wgt"] / 100.0,
        household_persons=returns["h_numper"],
        weight=returns["marsupwt"] / 100.0,
        children=returns["dependents_under_6"] + returns["dependents_6_to_16"],
        age_head=returns["a_age"],
        student_head=returns["a_ftpt"] == _FULL_TIME,
        state_fips=returns["gestfips"],
        filer_may_lack_number=returns["may_lack_number"],
    )[OUTPUT_COLUMNS]
    whole = [column for column in OUTPUT_COLUMNS if "weight" not in column]
    returns[whole] = returns[whole].round().astype(int)
    return returns


#: The dependent age bands that make up an EITC qualifying-child count:
#: under 19, or under 24 and a full-time student (IRC §32(c)(3)).
EITC_QUALIFYING_BANDS = (
    "dependents_under_6",
    "dependents_6_to_16",
    "dependents_age_17",
    "dependents_age_18",
    "dependents_19_and_over",
)


def _weighted_millions(clean_df: pd.DataFrame, columns: tuple[str, ...]) -> float:
    """Weighted sum of ``columns`` in millions, 0.0 when any is absent.

    Callers hand this function partial frames (the validation tests build one
    by hand), so a missing column means "not measured", not an error.
    """
    if clean_df.empty or any(column not in clean_df.columns for column in columns):
        return 0.0
    total = sum(clean_df[column] for column in columns)
    return float((total * clean_df["weight"]).sum() / 1e6)


#: Columns the household layer needs to exist at all.
HOUSEHOLD_LAYER_COLUMNS = (
    "household_id",
    "household_weight",
    "household_persons",
    "member_count",
)


def _household_frame(clean_df: pd.DataFrame) -> pd.DataFrame:
    """Collapse the tax-unit frame to one row per household.

    ``household_weight`` and ``household_persons`` are constant within a
    household by construction, so ``first`` reads the value rather than
    aggregating one. ``member_count`` is summed because it is the tax unit's own
    size and the units partition the household roster.

    Partial frames (the validation tests build some by hand) return an empty
    frame rather than raising: a missing column means "not measured".
    """
    if clean_df.empty or not set(HOUSEHOLD_LAYER_COLUMNS) <= set(clean_df.columns):
        return pd.DataFrame(
            columns=["household_weight", "household_persons", "member_count"]
        )
    return clean_df.groupby("household_id", sort=True).agg(
        household_weight=("household_weight", "first"),
        household_persons=("household_persons", "first"),
        member_count=("member_count", "sum"),
    )


def summarize_tax_units(clean_df: pd.DataFrame) -> dict[str, float]:
    """Return headline validation metrics for the built microdata file."""
    households = int(clean_df["household_id"].nunique()) if not clean_df.empty else 0
    by_household = _household_frame(clean_df)
    return {
        "records_created": float(len(clean_df)),
        "unique_households": float(households),
        "avg_units_per_household": float(len(clean_df) / households) if households else 0.0,
        "weighted_tax_units": float(clean_df["weight"].sum()) if not clean_df.empty else 0.0,
        "weighted_wages_billions": (
            float((clean_df["wages"] * clean_df["weight"]).sum() / 1e9) if not clean_df.empty else 0.0
        ),
        "weighted_agi_billions": (
            float((clean_df["agi"] * clean_df["weight"]).sum() / 1e9) if not clean_df.empty else 0.0
        ),
        "weighted_children_millions": (
            float((clean_df["children"] * clean_df["weight"]).sum() / 1e6) if not clean_df.empty else 0.0
        ),
        "weighted_dependents_millions": _weighted_millions(
            clean_df, ("dependent_count",)
        ),
        "weighted_dependents_under_6_millions": _weighted_millions(
            clean_df, ("dependents_under_6",)
        ),
        "weighted_eitc_qualifying_children_millions": _weighted_millions(
            clean_df, EITC_QUALIFYING_BANDS
        ),
        "weighted_households": (
            float(by_household["household_weight"].sum())
            if not by_household.empty
            else 0.0
        ),
        "weighted_household_persons": (
            float(
                (
                    by_household["household_weight"]
                    * by_household["household_persons"]
                ).sum()
            )
            if not by_household.empty
            else 0.0
        ),
        # Tax units partition the household roster, so this must be zero. It is
        # the check that says the household layer can be rebuilt from the
        # tax-unit file by a groupby without losing or duplicating anybody.
        "households_with_roster_mismatch": (
            float(
                (
                    by_household["member_count"] != by_household["household_persons"]
                ).sum()
            )
            if not by_household.empty
            else 0.0
        ),
    }


def validate_tax_units(clean_df: pd.DataFrame) -> list[str]:
    """Return builder warnings for obviously implausible aggregate outcomes."""
    warnings: list[str] = []
    summary = summarize_tax_units(clean_df)

    if clean_df["id"].duplicated().any():
        warnings.append("Duplicate tax-unit IDs detected.")
    if (clean_df["weight"] <= 0).any():
        warnings.append("Non-positive tax-unit weights detected.")
    if summary["avg_units_per_household"] < 1.0 or summary["avg_units_per_household"] > 2.5:
        warnings.append("Average units per household fell outside the expected range.")
    if summary["weighted_tax_units"] < 50_000_000 or summary["weighted_tax_units"] > 200_000_000:
        warnings.append("Weighted tax units fell outside the expected range.")
    if summary["weighted_agi_billions"] < summary["weighted_wages_billions"]:
        warnings.append("Weighted AGI fell below weighted wages, which is unlikely.")
    if summary["households_with_roster_mismatch"] > 0:
        warnings.append(
            "Tax-unit member counts do not sum to the household roster in "
            f"{int(summary['households_with_roster_mismatch']):,} households; a "
            "household layer built off this file would lose or double-count people."
        )
    if summary["weighted_households"] and not (
        100_000_000 <= summary["weighted_households"] <= 160_000_000
    ):
        warnings.append("Weighted households fell outside the expected range.")

    return warnings


def write_provenance(
    output_path: Path,
    *,
    summary: dict[str, float],
    warnings: list[str],
    archive_sha256: str | None = None,
) -> Path:
    """Write the sidecar recording where this microdata file came from.

    A JSON sidecar rather than a comment header inside the CSV: several
    callers read the file with a bare ``pandas.read_csv`` and a ``#`` line
    would break them. The extract directory is deliberately not recorded —
    it is a machine-local cache path, not provenance.
    """
    sidecar = output_path.with_suffix(".provenance.json")
    payload = {
        "built_on": date.today().isoformat(),
        "builder": "fiscal_model.microsim.data_builder",
        "source": (
            "U.S. Census Bureau, Current Population Survey, Annual Social and "
            "Economic Supplement (ASEC), March 2024, public-use microdata"
        ),
        "source_url": ASEC_LANDING_PAGE,
        "archive_url": ASEC_2024_URL,
        "archive_sha256": archive_sha256 or ASEC_2024_SHA256,
        "person_file": "pppub24.csv",
        "household_file": "hhpub24.csv",
        "family_file": "ffpub24.csv",
        "tax_unit_rules": (
            "Congressional Budget Office, CPS-tax-filing-units, commit "
            "94266abed3a80e98d7f59a6a61ebfc4017defb3d (public domain), "
            "https://github.com/US-CBO/CPS-tax-filing-units"
        ),
        "output_columns": list(OUTPUT_COLUMNS),
        "summary": summary,
        "warnings": warnings,
        "note": (
            "The raw archive is fetched by scripts/fetch_cps_asec.py and is "
            "never vendored (owner Decision 4). Rebuild with "
            "`python -m fiscal_model.microsim.data_builder --fetch`. The "
            "extract directory is deliberately not recorded here: it is a "
            "machine-local cache path, not provenance."
        ),
    }
    sidecar.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return sidecar


def build_tax_microdata(
    data_dir: str,
    output_file: str = "tax_microdata_2024.csv",
    output_dir: str | Path | None = None,
    *,
    archive_sha256: str | None = None,
) -> pd.DataFrame | None:
    """
    Ingest CPS ASEC 2024 CSV files and create a clean tax-unit microdata file.

    Args:
        data_dir: Path to the directory with pppub24.csv, hhpub24.csv and ffpub24.csv
        output_file: Name of the output CSV file
        output_dir: Where to write it. Defaults to
            ``data_dir/../../fiscal_model/microsim`` so an in-tree
            ``data/asecpub24csv`` extract still writes to the package; pass it
            explicitly when building from a cache outside the repository.
        archive_sha256: Digest of the source archive, recorded in the sidecar.
    """
    print("--- CPS ASEC DATA BUILDER ---")
    print(f"Source: {data_dir}")

    try:
        persons = tax_units.read_persons(data_dir, SURVEY_YEAR)
    except FileNotFoundError as exc:
        print(f"ERROR: Could not find files. {exc}")
        return None

    print(f"Sorting {len(persons):,} people into tax returns...")
    clean_df = construct_tax_units(persons)

    summary = summarize_tax_units(clean_df)
    warnings = validate_tax_units(clean_df)

    if output_dir is None:
        output_dir = os.path.join(Path(data_dir).parent.parent, "fiscal_model", "microsim")
    output_path = Path(output_dir) / output_file
    print(f"Saving to {output_path}...")
    clean_df.to_csv(output_path, index=False, lineterminator="\n")
    sidecar = write_provenance(
        output_path,
        summary=summary,
        warnings=warnings,
        archive_sha256=archive_sha256,
    )
    print(f"   Provenance written to {sidecar}")

    print("\n--- SUMMARY ---")
    print(f"Records Created: {int(summary['records_created']):,}")
    print(f"Unique Households: {int(summary['unique_households']):,}")
    print(f"Average Units per Household: {summary['avg_units_per_household']:.2f}")
    print(f"Weighted Tax Units: {summary['weighted_tax_units']:,.0f}")
    print(f"Total Weighted Wages: ${summary['weighted_wages_billions']:,.1f}B")
    print(f"Total Weighted AGI: ${summary['weighted_agi_billions']:,.1f}B")
    print(f"Weighted Children <17: {summary['weighted_children_millions']:,.1f}M")
    print(f"Weighted Dependents: {summary['weighted_dependents_millions']:,.1f}M")
    print(
        "Weighted Dependents <6: "
        f"{summary['weighted_dependents_under_6_millions']:,.1f}M"
    )
    print(
        "Weighted EITC qualifying children: "
        f"{summary['weighted_eitc_qualifying_children_millions']:,.1f}M"
    )
    print(f"Weighted Households: {summary['weighted_households']:,.0f}")
    print(f"Weighted Persons in Households: {summary['weighted_household_persons']:,.0f}")
    print(
        "Households whose tax units do not sum to the roster: "
        f"{int(summary['households_with_roster_mismatch']):,}"
    )
    for warning in warnings:
        print(f"WARNING: {warning}")
    print("Done.")

    return clean_df


def main(argv: list[str] | None = None) -> int:
    """CLI entry point: fetch (optionally) and rebuild the tax-unit file."""
    project_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Build the CPS ASEC tax-unit file.")
    parser.add_argument(
        "--fetch",
        action="store_true",
        help=(
            "Fetch and verify the Census archive first (owner Decision 4). "
            "Implies --data-dir <cache>/extracted."
        ),
    )
    parser.add_argument(
        "--data-dir",
        default=None,
        help="Directory holding pppub24.csv, hhpub24.csv and ffpub24.csv.",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Where to write the tax-unit CSV (default: the installed package).",
    )
    parser.add_argument("--output-file", default="tax_microdata_2024.csv")
    args = parser.parse_args(argv)

    archive_sha256 = None
    if args.fetch:
        data_dir = str(_fetch_module().ensure_cps_asec())
        archive_sha256 = ASEC_2024_SHA256
        output_dir = args.output_dir or str(Path(__file__).resolve().parent)
    else:
        data_dir = args.data_dir or str(project_root / "data" / "asecpub24csv")
        output_dir = args.output_dir
        if not Path(data_dir).exists():
            print(f"Data directory not found at {data_dir}")
            print(
                "Run `python -m fiscal_model.microsim.data_builder --fetch` to "
                "download it (148 MB, cached outside the repository), or pass "
                "--data-dir."
            )
            return 1

    result = build_tax_microdata(
        data_dir,
        output_file=args.output_file,
        output_dir=output_dir,
        archive_sha256=archive_sha256,
    )
    return 0 if result is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
