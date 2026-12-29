"""Tax-filing units in the Census Bureau's household survey, by CBO's published rules.

The Annual Social and Economic Supplement (ASEC) of the Current Population Survey asks
households, and a tax return belongs to a filer, a spouse and their dependents. CBO publishes
the Stata programs that sort the one into the other
(https://github.com/US-CBO/CPS-tax-filing-units, commit 94266abe). This module follows those
rules step by step. CBO also publishes how many people of each kind its programs find for the
income years 2022 to 2024, and ``tests/test_tax_units.py`` holds this module to those counts.

The survey has one row per person. :func:`assign` returns the same rows with

``unit``
    the person number (``p_seq``) of the head of the person's tax unit;
``status``
    :data:`HEAD`, :data:`SPOUSE`, :data:`CHILD` (a qualifying child) or :data:`RELATIVE`
    (another dependent).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import work_numbers

HEAD, SPOUSE, CHILD, RELATIVE = 1, 2, 3, 4

# A person's place in the household (HHDFMX in the survey). A subfamily is a family that
# lives with relatives, such as a daughter with her own child at her parents'.
_HOUSEHOLDER, _HOUSEHOLDERS_SPOUSE, _HOUSEHOLDER_WITHOUT_FAMILY = 1, 2, 49
_NOT_IN_SUBFAMILY = (4, 7, 9, 12, 25, 29, 31, 34, 37, 40, 42, 45)
_SUBFAMILY_HEAD = (3, 5, 8, 10, 23, 26, 30, 32, 35, 38, 41, 43)
_SUBFAMILY_SPOUSE = (6, 11, 27, 33, 39, 44)
_SUBFAMILY_CHILD = (24, 36)
_UNRELATED_HEAD, _UNRELATED_SPOUSE, _UNRELATED_CHILD = 46, 47, 48
_UNRELATED_PERSON, _GROUP_QUARTERS = 50, 51

#: A family's kind (FTYPE).
_RELATED_SUBFAMILY = 3

# How a person is related to the householder (PERRP). "With" and "without" say whether the
# person has relatives of their own in the household.
_PARTNER_WITH, _PARTNER_WITHOUT = (43, 46), (44, 47)
_OWN_CHILD_OR_GRANDCHILD, _SIBLING_OR_OTHER_RELATIVE = (48, 49), (51, 52)
_FOSTER_CHILD = 53
_LODGER_WITH, _LODGER_WITHOUT = (54, 56), (55, 57)
_GUEST_WITH, _GUEST_WITHOUT = 58, 59

#: Most income a qualifying relative may have, and the standard deduction of a married person
#: who files alone. CBO's list (``1b_config.do``), by income year.
INCOME_LIMITS: dict[int, tuple[int, int]] = {
    2018: (4150, 12000),
    2019: (4200, 12200),
    2020: (4300, 12400),
    2021: (4300, 12550),
    2022: (4400, 12950),
    2023: (4700, 13850),
    2024: (5050, 14600),
    2025: (5200, 15750),
}

#: A partner is a dependent only when the householder has more than this many times their income.
PARTNER_INCOME_FACTOR = 2

_PERSON_COLUMNS = (
    "ph_seq", "p_seq", "marsupwt", "a_lineno", "a_age", "a_sex", "a_maritl", "a_spouse",
    "pepar1", "pepar2", "hhdfmx", "perrp", "phf_seq", "a_famrel", "ern_val", "ern_srce",
    "ws_val", "se_val", "frm_val", "oi_val", "oi_off", "trdint_val", "div_val", "rnt_val",
    "ann_val", "dst_val1", "dst_val2", "dst_val1_yng", "dst_val2_yng", "pen_val1", "pen_val2",
    "pen_sc1", "pen_sc2", "sur_val1", "sur_val2", "sur_sc1", "sur_sc2", "dis_val1", "dis_val2",
    "dis_sc1", "dis_sc2", "dsab_val", "ss_val", "ssi_val", "vet_val", "vet_typ1", "uc_val",
    "cap_val", "prnlfsch", "pyrsn", "rsnnotw", "resnss1", "resnss2", "resnssi1", "resnssi2",
    "pedisdrs", "pedisear", "pediseye", "pedisout", "pedisphy", "pedisrem", "a_ftpt",
    *work_numbers.PERSON_COLUMNS,
)
_FAMILY_COLUMNS = ("fh_seq", "ffpos", "ftype", "fheadidx")


def read_persons(folder: str | Path, survey_year: int) -> pd.DataFrame:
    """The survey's persons with their family's type and head, and their household's weight.

    ``folder`` holds the Census Bureau's three files of one March survey.
    """
    short = f"{survey_year % 100:02d}"
    folder = Path(folder)

    def read(name: str, columns: tuple[str, ...]) -> pd.DataFrame:
        wanted = {c.upper() for c in columns}
        frame = pd.read_csv(folder / f"{name}{short}.csv", usecols=lambda c: c.upper() in wanted)
        frame.columns = [c.lower() for c in frame.columns]
        return frame

    persons = read("pppub", _PERSON_COLUMNS).rename(columns={"ph_seq": "h_seq", "phf_seq": "ffpos"})
    families = read("ffpub", _FAMILY_COLUMNS).rename(columns={"fh_seq": "h_seq"})
    households = read(
        "hhpub", ("h_seq", "hsup_wgt", "gestfips", "h_numper", *work_numbers.HOUSEHOLD_COLUMNS)
    )
    persons = persons.merge(families, on=["h_seq", "ffpos"], how="left", validate="m:1")
    persons = persons.merge(households, on="h_seq", how="inner", validate="m:1")
    if persons["fheadidx"].isna().any():
        raise ValueError("a person has no family record")
    return persons.sort_values(["h_seq", "p_seq"], ignore_index=True)


def add_incomes(p: pd.DataFrame) -> pd.DataFrame:
    """Each person's income by CBO's categories, and ``gross_income`` as its programs count it."""
    p = p.copy()
    oi, off = p["oi_val"], p["oi_off"]
    p["wage"] = p["ern_val"] * (p["ern_srce"] == 1) + p["ws_val"] + oi * off.isin((15, 16))
    p["farm"] = p["ern_val"] * (p["ern_srce"] == 3) + p["frm_val"] + oi * (off == 18)
    p["self_employment"] = (
        p["ern_val"] * (p["ern_srce"] == 2) + p["se_val"] + oi * (off == 17) + p["farm"]
    )
    p["interest"] = p["trdint_val"] + oi * (off == 5)
    p["dividends"] = p["div_val"] + oi * (off == 6)
    p["rents"] = p["rnt_val"] + oi * (off == 7)
    p["estates_trusts"] = oi * (off == 8)
    p["annuities"] = p["ann_val"] + oi * (off == 13)
    p["unemployment"] = p["uc_val"] + oi * off.isin((11, 12))
    p["distributions"] = p["dst_val1"] + p["dst_val2"]
    pensions = oi * (off == 2)
    railroad = 0.0 * oi
    for x in ("1", "2"):
        sur, sur_from = p["sur_val" + x], p["sur_sc" + x]
        pen, pen_from = p["pen_val" + x], p["pen_sc" + x]
        dis, dis_from = p["dis_val" + x], p["dis_sc" + x]
        p["estates_trusts"] += sur * (sur_from == 8)
        p["annuities"] += sur * (sur_from == 9)
        # Private, federal, state and local, and military pensions; a survivor's and a
        # disabled person's pension from the same payers.
        pensions = pensions + pen * pen_from.isin((0, 1, 2, 3, 4, 5, 6, 8))
        pensions = pensions + sur * sur_from.isin((1, 2, 3, 4, 10))
        pensions = pensions + dis * dis_from.isin((2, 3, 4, 5, 10))
        railroad = railroad + pen * (pen_from == 7) + sur * (sur_from == 5) + dis * (dis_from == 6)
        p["unemployment"] += dis * (dis_from == 9)
    p["pensions"] = pensions
    p["social_security"] = p["ss_val"] + oi * (off == 1) + railroad
    p["alimony"] = oi * (off == 20)
    p["capital_gains"] = p["cap_val"]
    before = (
        p["wage"] + p["self_employment"] + p["interest"] + p["dividends"] + p["rents"]
        + p["estates_trusts"] + p["annuities"] + p["distributions"] + p["pensions"]
        + p["unemployment"]
    )
    # One person at a time, with the limits that CBO's program gives each marital status.
    couple = p["a_maritl"].isin((1, 2))
    first = np.where(p["a_maritl"] == 2, 0.0, np.where(couple, 32_000.0, 25_000.0))
    second = np.where(couple, 44_000.0, 34_000.0)
    p["gross_income"] = before + taxable_benefits(before, p["social_security"], first, second)
    return p


def taxable_benefits(
    income: pd.Series, benefits: pd.Series, first: np.ndarray, second: np.ndarray
) -> np.ndarray:
    """The part of Social Security benefits that is taxed (section 86 of the tax code).

    ``income`` is everything else on the return. Up to half of the benefits count once that
    income and half the benefits pass ``first``, and up to 85% once they pass ``second``.
    """
    half = 0.5 * benefits
    combined = np.maximum(income + half, 0.0)
    low = np.minimum(half, 0.5 * (combined - first))
    below_second = np.minimum(half, 0.5 * (second - first))
    high = np.minimum(0.85 * benefits, 0.85 * (combined - second) + below_second)
    return np.maximum(np.where(combined > second, high, np.where(combined > first, low, 0.0)), 0.0)


def taxed_benefits(income: Any, benefits: Any, couple: np.ndarray) -> np.ndarray:
    """:func:`taxable_benefits` by the two thresholds of a couple or of anybody else."""
    first = np.where(couple, 32_000.0, 25_000.0)
    second = np.where(couple, 44_000.0, 34_000.0)
    return taxable_benefits(income, benefits, first, second)


def _flag_dependents(p: pd.DataFrame, income_year: int) -> pd.DataFrame:
    """Who could be a qualifying child (``qc``) or a qualifying relative (``qr``)."""
    limit, separate = INCOME_LIMITS[income_year]
    gross = p["gross_income"]
    married = (p["a_spouse"] > 0) & p["a_maritl"].isin((1, 2))
    own = p[["h_seq", "a_lineno", "gross_income"]].rename(
        columns={"a_lineno": "a_spouse", "gross_income": "spouse_gross"}
    )
    spouse = p[["h_seq", "a_spouse"]].merge(own, on=["h_seq", "a_spouse"], how="left")
    spouse_gross = np.where(married, spouse["spouse_gross"].fillna(0.0), 0.0)
    studying = (p["prnlfsch"] == 1) | (p["rsnnotw"] == 4) | (p["pyrsn"] == 3)
    disability = (
        p["ssi_val"] * (p["resnssi1"].isin((1, 2)) | p["resnssi2"].isin((1, 2)))
        + p["ss_val"] * ((p["resnss1"] == 2) | (p["resnss2"] == 2))
        + p["dsab_val"] * ((p["dis_sc1"] > 0) | (p["dis_sc2"] > 0))
        + p["vet_val"] * (p["vet_typ1"] == 1)
    )
    difficulty = p[["pedisdrs", "pedisear", "pediseye", "pedisout", "pedisphy", "pedisrem"]].eq(1).any(axis=1)
    disabled = (difficulty | (disability > 0) | (p["rsnnotw"] == 1)) & (
        p["wage"] + p["self_employment"] <= limit
    )
    # A couple whose income is above the deduction files its own return.
    files = (married & (np.maximum(gross, spouse_gross) > separate)) | (
        (p["a_maritl"] == 3) & (gross > separate)
    )
    young = (p["a_age"] < 19) | ((p["a_age"] < 24) & studying)
    p["qc"] = (young | disabled) & ~files
    p["qr"] = (gross < limit) & ~files
    return p


def _within(p: pd.DataFrame, values, keys="h_seq", how: str = "max") -> np.ndarray:
    """A household's (or another group's) largest, smallest or summed value, on each person."""
    by = [p[k] for k in keys] if isinstance(keys, list) else p[keys]
    return pd.Series(values, index=p.index).groupby(by).transform(how).to_numpy()


def _is_parent_of(p: pd.DataFrame, which) -> np.ndarray:
    """Whether a person is a parent of the household's person that ``which`` marks."""
    found = np.zeros(len(p), dtype=bool)
    for parent in ("pepar1", "pepar2"):
        line = _within(p, np.where(which, p[parent], -1))
        found |= line == p["a_lineno"].to_numpy()
    return found


def _first_pass(p: pd.DataFrame) -> pd.DataFrame:
    """Everybody's tax unit from their place in the household (``4b`` of CBO's programs)."""
    fam, rel = p["hhdfmx"], p["perrp"]
    qc, qr = p["qc"], p["qr"]
    own, head = p["p_seq"].to_numpy(), p["fheadidx"].to_numpy()
    unit = np.zeros(len(p), dtype=int)
    status = np.zeros(len(p), dtype=int)

    def put(where, kind, to) -> None:
        where = np.asarray(where)
        status[where] = kind
        unit[where] = to[where] if isinstance(to, np.ndarray) else to

    put(fam == _HOUSEHOLDER, HEAD, 1)
    put(fam == _HOUSEHOLDER_WITHOUT_FAMILY, HEAD, own)
    put(fam == _HOUSEHOLDERS_SPOUSE, SPOUSE, head)
    # Children (codes to 12), grandchildren (to 34) and other relatives of the householder
    # who have no family of their own there.
    only = fam.isin(_NOT_IN_SUBFAMILY)
    line = only & (fam <= 34)
    foster = (fam == _UNRELATED_PERSON) & (rel == _FOSTER_CHILD)
    put(line & qc, CHILD, head)
    put(line & ~qc & qr, RELATIVE, head)
    put(line & ~qc & ~qr, HEAD, own)
    put(foster & qc, CHILD, 1)
    put(foster & ~qc & qr, RELATIVE, 1)
    put(foster & ~qc & ~qr, HEAD, own)
    others = only & (fam > 34)
    parent = _is_parent_of(p, fam == _HOUSEHOLDER) | _is_parent_of(p, fam == _HOUSEHOLDERS_SPOUSE)
    kin = rel.isin(_SIBLING_OR_OTHER_RELATIVE)
    put(others & qc & kin & ~parent, CHILD, head)
    apart = ~qc | parent | ~kin
    put(others & qr & apart, RELATIVE, head)
    put(others & ~qr & apart, HEAD, own)
    # Unrelated subfamilies, and people in group quarters.
    put(fam == _UNRELATED_HEAD, HEAD, own)
    put(fam == _UNRELATED_SPOUSE, SPOUSE, head)
    put(fam == _UNRELATED_CHILD, CHILD, head)
    quarters, place = fam == _GROUP_QUARTERS, p["a_famrel"]
    young = quarters & place.isin((3, 4))
    put(quarters & place.isin((0, 1)), HEAD, own)
    put(quarters & (place == 2), SPOUSE, head)
    put(young & qc, CHILD, head)
    put(young & ~qc & qr, RELATIVE, head)
    put(young & ~qc & ~qr, HEAD, own)
    # Partners, roomers and others who are related to nobody in the household's family.
    alone = fam == _UNRELATED_PERSON
    lead = fam == _within(p, fam, how="min")
    lead_qr = _within(p, (qr & lead).astype(int)) == 1
    lead_gross = _within(p, np.where(lead, p["gross_income"], 0.0))
    partner = alone & rel.isin(_PARTNER_WITHOUT)
    supported = partner & qr & ~lead_qr & (lead_gross > p["gross_income"] * PARTNER_INCOME_FACTOR)
    put(supported, RELATIVE, 1)
    put(partner & ~supported, HEAD, own)
    put(alone & rel.isin(_PARTNER_WITH), HEAD, own)
    put(alone & rel.isin(_LODGER_WITH + _LODGER_WITHOUT), HEAD, own)
    guest = alone & (rel == _GUEST_WITH)
    put(guest & ~qc & ~qr, HEAD, own)
    status[np.asarray(guest & qc)] = CHILD
    status[np.asarray(guest & ~qc & qr)] = RELATIVE
    waiting = np.asarray(guest & (qc | qr))
    _place_guests(p, unit, status, waiting)
    last = alone & (rel == _GUEST_WITHOUT)
    put(last & qr & (p["a_age"] < 19), CHILD, 1)
    put(last & ~(qr & (p["a_age"] < 19)), HEAD, own)
    # Related subfamilies.
    put(fam.isin(_SUBFAMILY_HEAD), HEAD, own)
    put(fam.isin(_SUBFAMILY_SPOUSE), SPOUSE, head)
    small = fam.isin(_SUBFAMILY_CHILD)
    put(small & qc, CHILD, head)
    put(small & ~qc & qr, RELATIVE, head)
    put(small & ~qc & ~qr, HEAD, own)
    if (status == 0).any() or (unit == 0).any():
        raise ValueError("a person has no tax unit")
    p["unit"], p["status"] = unit, status
    return p


def _place_guests(p: pd.DataFrame, unit: np.ndarray, status: np.ndarray, waiting: np.ndarray) -> None:
    """Dependents who have relatives in the household outside its family.

    They go to the partner, else to the head of an unrelated family, a roomer or another guest
    with relatives, whoever has the highest income of the first kind that there is.
    """
    fam, rel, gross = p["hhdfmx"], p["perrp"], p["gross_income"]
    alone = fam == _UNRELATED_PERSON
    unplaced = waiting.copy()
    kinds = (
        (alone & rel.isin(_PARTNER_WITH), False),
        (fam == _UNRELATED_HEAD, True),
        (alone & rel.isin(_LODGER_WITH), True),
        (alone & (rel == _GUEST_WITH) & ~p["qc"] & ~p["qr"], True),
    )
    qr = p["qr"].to_numpy()
    for kind, richest in kinds:
        if richest:
            top = _within(p, gross.where(kind))
            kind = kind & (gross == top)
        to = _within(p, p["p_seq"].where(kind), how="min")
        now = unplaced & ~np.isnan(to)
        parent = _is_parent_of(p, p["p_seq"].to_numpy() == to)
        unit[now] = to[now].astype(int)
        status[now & parent & qr] = RELATIVE
        status[now & parent & ~qr] = HEAD
        unplaced &= ~now
        unplaced |= now & parent & ~qr
    # Whoever has become a filer on the way gets a return of their own. CBO's program puts the
    # one such person of this survey on the householder's return.
    unit[unplaced] = np.where(status == HEAD, p["p_seq"], 1)[unplaced]


def _collapse_subfamilies(p: pd.DataFrame, income_year: int) -> None:
    """A related family whose head could be the householder's dependent joins that return."""
    limit, separate = INCOME_LIMITS[income_year]
    family = ["h_seq", "ffpos"]
    unit, status = p["unit"].to_numpy().copy(), p["status"].to_numpy().copy()
    own, head = p["p_seq"].to_numpy(), p["fheadidx"].to_numpy()
    qc, qr = p["qc"].to_numpy(), p["qr"].to_numpy()
    leads = own == head
    earned = (p["wage"] + p["self_employment"]).to_numpy()
    reference = (p["ftype"] == _RELATED_SUBFAMILY) & p["hhdfmx"].isin(_SUBFAMILY_HEAD)
    related = _within(p, reference.astype(int), family) == 1
    children = _within(p, (status == CHILD).astype(int), ["h_seq", "unit"], "sum")
    kin = p["perrp"].isin(_OWN_CHILD_OR_GRANDCHILD + _SIBLING_OR_OTHER_RELATIVE).to_numpy()
    child = related & leads & kin & qc
    child &= ~((earned > limit) & (children > 0)) & ~((earned > separate) & (children == 0))
    relative = related & leads & ~child & qr & ~(earned > limit)
    child_family = _within(p, child.astype(int), family) == 1
    relative_family = _within(p, relative.astype(int), family) == 1
    joins = child_family | relative_family
    new_unit, new_status = unit.copy(), status.copy()
    new_unit[joins & leads] = 1
    new_status[joins & leads & child_family] = CHILD
    new_status[joins & leads & relative_family] = RELATIVE
    rest = joins & ~leads & (unit == head)
    adults = rest & np.isin(status, (SPOUSE, RELATIVE))
    young = rest & (status == CHILD)
    for where, kind in (
        (adults & qr, RELATIVE), (young & qc, CHILD), (young & ~qc & qr, RELATIVE),
    ):
        new_unit[where], new_status[where] = 1, kind
    alone = (adults & ~qr) | (young & ~qc & ~qr)
    new_unit[alone], new_status[alone] = own[alone], HEAD
    p["unit"], p["status"] = new_unit, new_status


def _quota(giver, taker, most=2):
    """How many children go from a return with ``giver`` of them to one with ``taker``."""
    moved = np.where(giver >= 4, np.clip(np.minimum(most, 2 - taker), 0, 2), 0)
    room = np.asarray(most) >= 1
    moved = np.where((giver == 3) & (taker < 2) & room, 1, moved)
    return np.where((giver == 2) & (taker == 0) & room, 1, moved)


def _move_youngest(p: pd.DataFrame, source, to, quota) -> None:
    """Moves up to ``quota`` children, the youngest first, to the return ``to``."""
    moved = np.zeros(len(p))
    for _ in range(2):
        mine = (p["status"] == CHILD).to_numpy() & (p["unit"].to_numpy() == source)
        age = p["a_age"].where(mine)
        youngest = mine & (age == _within(p, age, how="min")).to_numpy() & (quota > moved)
        first = _within(p, p["p_seq"].where(youngest), how="min")
        goes = youngest & (p["p_seq"].to_numpy() == first)
        p.loc[goes, "unit"] = to[goes].astype(int)
        moved = moved + _within(p, goes.astype(int), how="sum")


def _count_children(p: pd.DataFrame, unit) -> np.ndarray:
    mine = (p["status"] == CHILD).to_numpy() & (p["unit"].to_numpy() == unit)
    return np.minimum(_within(p, mine.astype(int), how="sum"), 5)


def _share_with_subfamilies(p: pd.DataFrame) -> None:
    """Up to two children move between the householder's return and a related family's."""
    leads = p["fheadidx"] == p["p_seq"]
    for place in range(2, int(p["ffpos"].max()) + 1):
        here = leads & (p["ffpos"] == place)
        family = _within(p, p["fheadidx"].where(here))
        related = _within(p, (here & (p["ftype"] == _RELATED_SUBFAMILY) & (p["status"] == HEAD)).astype(int)) == 1
        ours, theirs = _count_children(p, 1), _count_children(p, family)
        give, take = _quota(ours, theirs) * related, _quota(theirs, ours) * related
        _move_youngest(p, 1, family, give)
        _move_youngest(p, family, np.ones(len(p)), take)


def _share_with_partner(p: pd.DataFrame) -> None:
    """Up to two children move between the householder's return and an unmarried partner's."""
    partner = p["perrp"].isin(_PARTNER_WITH + _PARTNER_WITHOUT)
    lives_here = _within(p, (partner & (p["hhdfmx"] == _UNRELATED_PERSON)).astype(int)) == 1
    unit = _within(p, p["unit"].where(partner))
    files = _within(p, p["status"].where(partner)) == HEAD
    earns = _within(p, p["wage"].where(partner)) > 0
    lead = p["p_seq"] == 1
    lead_line = _within(p, p["a_lineno"].where(lead, 0), how="sum")
    partner_line = _within(p, p["a_lineno"].where(partner, 0), how="sum")
    child = (p["status"] == CHILD).to_numpy()

    def children_of(line) -> np.ndarray:
        theirs = child & ((p["pepar1"].to_numpy() == line) | (p["pepar2"].to_numpy() == line))
        return _within(p, theirs.astype(int), how="sum")

    ours, theirs = _count_children(p, 1), _count_children(p, unit)
    there = ~np.isnan(unit)
    give = _quota(ours, theirs, children_of(partner_line)) * (there & files & earns)
    lead_earns = _within(p, p["wage"].where(lead)) > 0
    take = _quota(theirs, ours, children_of(lead_line)) * (there & lead_earns)
    _move_youngest(p, 1, unit, give * lives_here)
    _move_youngest(p, unit, _within(p, p["unit"].where(lead)), take)


def assign(persons: pd.DataFrame, income_year: int, passes: int = 3) -> pd.DataFrame:
    """Everybody's tax unit, after ``passes`` of CBO's three rounds of moving dependents."""
    p = _first_pass(_flag_dependents(persons.copy(), income_year))
    if passes >= 1:
        _collapse_subfamilies(p, income_year)
    if passes >= 2:
        _share_with_subfamilies(p)
    if passes >= 3:
        _share_with_partner(p)
    return p
