"""Build's values tags are current, and the line behind "who pays" has a source.

``scripts/derive_policy_tags.py`` writes the tags that pick Build's starting
packages. Nothing used to check them, and by December 2026 the committed file was
ten merges old. These tests derive every tag again and compare.

``planning/lanes/REVIEW_values_labels.md``.
"""

from __future__ import annotations

import math
import statistics
from pathlib import Path

import pytest

from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.composer.composer import _build_preset_policy, _scorer_for
from fiscal_model.composer.progressivity import (
    INCIDENCE_FALLBACKS,
    PROPORTIONAL_TOP_QUINTILE_SHARE,
    PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES,
    TOP_QUINTILE_GROUP,
    incidence_family,
)
from fiscal_model.policy_tags_generated import POLICY_TAGS, TAG_SOURCES
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.published_distributions import number, read_table
from fiscal_model.result_views import distribution_view
from scripts import derive_policy_tags as script

WRITE_THEM_AGAIN = (
    "Run: python scripts/derive_policy_tags.py. Then read Build's five starting packages "
    "beside their cards, because the tags pick them."
)


@pytest.fixture(scope="module")
def derived():
    return script.derive_all()


class TestTheCommittedTags:
    def test_match_a_fresh_derivation(self, derived):
        tags, sources, _ = derived
        assert tags == POLICY_TAGS, WRITE_THEM_AGAIN
        assert sources == TAG_SOURCES, WRITE_THEM_AGAIN

    def test_are_the_file_the_script_writes(self, derived):
        tags, sources, _ = derived
        written = script.GENERATED_PATH.read_text(encoding="utf-8")
        assert written == script._render_module(tags, sources), WRITE_THEM_AGAIN


class TestTheLine:
    """A proportional tax puts on the top fifth its own share of after-tax income."""

    def test_families_come_from_the_treasurys_table(self):
        tenths = read_table("treasury_2025_extension.csv")[:10]
        after_tax = [
            number(row["cash_income_pct"]) * (1 - number(row["tax_rate_after_pct"]) / 100)
            for row in tenths
        ]
        top_fifth = math.fsum(after_tax[-2:]) / math.fsum(after_tax)
        assert pytest.approx(top_fifth, abs=0.005) == PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES

    def test_builds_page_states_the_three_figures(self):
        """The sentence under "Why these choices?" gives the figures as text."""
        page = Path(__file__).parents[1] / "web" / "components" / "PackageBuilder.tsx"
        text = page.read_text(encoding="utf-8")
        assert f"{PROPORTIONAL_TOP_QUINTILE_SHARE:.0%} among households" in text
        assert f"{PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES:.0%} among families" in text
        assert script.NEUTRAL_BAND == 0.05 and "at least five points" in text

    def test_the_calculators_tables_give_their_own(self, derived):
        _, _, rows = derived
        lines = {
            row["preset_id"]: row["proportional_share"]
            for row in rows
            if row["incidence_source"] in ("microsim", "synthetic")
        }
        assert len(lines) >= 20
        for preset_id, line in lines.items():
            assert line == pytest.approx(0.616, abs=0.01), preset_id

        root = Path(__file__).parents[1]
        page = (root / "web" / "components" / "PackageBuilder.tsx").read_text(encoding="utf-8")
        usual = statistics.median(lines.values())
        assert f"about {usual:.0%} among the tax returns in my own tables" in page
        methods = (root / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
        lowest, highest = min(lines.values()), max(lines.values())
        assert f"| {lowest:.0%} to {highest:.0%}, from the same table |" in methods

    @pytest.mark.parametrize(
        "preset_id",
        ["tcja-rates-only", "ss-payroll-rate-13-4", "car-loan-interest-deduction-permanent"],
    )
    def test_the_burden_is_the_one_on_the_proposals_page(self, derived, preset_id):
        """The tags read the same equal fifths as the "Who pays" tables."""
        label = resolve_preset(preset_id)
        policy, use_real_data = _build_preset_policy(label, PRESET_POLICIES[label])
        score = _scorer_for(policy, use_real_data).score_policy(policy, dynamic=False)
        fifths = distribution_view(policy, score)["groupings"]["quintile"]["groups"]
        top = fifths[-1]
        assert top["name"] == TOP_QUINTILE_GROUP
        returns = math.fsum(fifth["returns_millions"] for fifth in fifths)
        assert top["returns_millions"] / returns == pytest.approx(0.20, abs=0.005)
        _, _, rows = derived
        row = next(row for row in rows if row["preset_id"] == preset_id)
        # A payroll rate that rises in steps is read in its first year here and on the page in
        # its last. By then the maximum is higher and pay has caught up with other incomes, so the
        # top fifth bears 50.6% on the page and 49.9% here.
        near = {"abs": 0.01} if preset_id == "ss-payroll-rate-13-4" else {"rel": 1e-6}
        assert row["top_quintile_share"] == pytest.approx(top["share_of_total"], **near)

    def test_each_share_is_held_to_the_people_it_counts(self, derived):
        _, _, rows = derived
        line = {row["preset_id"]: row["proportional_share"] for row in rows}
        # Published by the Treasury, the Joint Committee, the Tax Policy Center and
        # Borenstein and Davis, who rank families or tax returns, or added up family
        # by family with no taxes in the table.
        for preset_id in (
            "tcja-full-extension",
            "ctc-expansion-2021",
            "corporate-28pct",
            "gilti-reform",
            "estate-repeal",
            "ev-credit-repeal",
        ):
            assert line[preset_id] == PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES, preset_id
        # Published by CBO or the Bureau of Labor Statistics, who rank households.
        for preset_id in (
            "aca-ptc-repeal",
            "cap-employer-health-exclusion",
            "step-up-basis-eliminate",
            "tariff-universal-10pct",
        ):
            assert line[preset_id] == PROPORTIONAL_TOP_QUINTILE_SHARE, preset_id

    def test_cbos_shares_would_put_the_two_deductions_one_step_higher(self, derived):
        """The top fifth's share is about the same there. The line it is held against is not.

        The calculator's tables give the top fifth 85% to 86% of what ending either
        deduction costs, and CBO gives it 78% and 84% of the two tax breaks in 2019. A
        proportional tax puts 62% on that fifth among tax returns and 48% among CBO's
        households, so the calculator's figures are 1 to 2 points short of "strongly"
        and CBO's are well past it.
        """
        tags, _, rows = derived
        own = {row["preset_id"]: row for row in rows}
        tax_breaks = {row["tax_break"]: row for row in read_table("cbo_2019_tax_breaks.csv")}
        for preset_id, name in (
            ("mortgage-deduction-eliminate", "mortgage_interest"),
            ("salt-deduction-eliminate", "state_and_local_taxes"),
        ):
            top_fifth = number(tax_breaks[name]["highest"]) / 100
            assert top_fifth == pytest.approx(own[preset_id]["top_quintile_share"], abs=0.08)
            tag = script.progressivity_tag(top_fifth, PROPORTIONAL_TOP_QUINTILE_SHARE, -1.0)
            assert (tag, tags[preset_id]["progressivity"]) == ("strong_progressive", "progressive")
            assert own[preset_id]["top_quintile_share"] - own[preset_id][
                "proportional_share"
            ] == pytest.approx(0.23, abs=0.015), name


class TestTheTypedShares:
    def test_only_the_taxes_above_the_cap_take_its_share(self):
        """Raising the retirement age does not fall on wages above the cap."""
        family = {
            preset["payroll_type"]: incidence_family(preset)
            for preset in PRESET_POLICIES.values()
            if preset.get("is_payroll")
        }
        assert {kind for kind, name in family.items() if name == "payroll_above_cap"} == {
            "cap_90",
            "donut_250k",
            "eliminate_cap",
        }
        assert {kind for kind, name in family.items() if name == "unclassified"} == {
            "chained_cpi",
            "cover_state_local",
            "rate_13_4",
            "retirement_age_68",
        }

    def test_the_one_assumption_says_so(self):
        assert "assumption" in INCIDENCE_FALLBACKS["compliance"].note


class TestTheScript:
    @pytest.mark.parametrize(
        ("was", "now", "stops"),
        [
            ("engine:microsim", "engine:synthetic", True),
            ("engine:microsim", "fallback:corporate", True),
            ("engine:microsim", "not_modeled:no_incidence_family", True),
            ("engine:published", "fallback:corporate", True),
            # A better table is not a failure.
            ("engine:microsim", "engine:score", False),
            ("engine:microsim", "engine:published", False),
            # Nothing measured was lost.
            ("engine:synthetic", "fallback:employer_health", False),
            ("fallback:niit", "engine:synthetic", False),
            ("", "engine:synthetic", False),
        ],
    )
    def test_stops_only_when_a_measured_share_is_lost(self, was, now, stops):
        assert script.is_degraded(was, now) is stops

    def test_a_report_prints_and_writes_nothing(self, derived, monkeypatch, capsys, tmp_path):
        target = tmp_path / "policy_tags_generated.py"
        monkeypatch.setattr(script, "GENERATED_PATH", target)
        monkeypatch.setattr(script, "derive_all", lambda allow_degraded=False: derived)
        assert script.main(["--report"]) == 0
        assert "ss-donut-250k" in capsys.readouterr().out
        assert not target.exists()
