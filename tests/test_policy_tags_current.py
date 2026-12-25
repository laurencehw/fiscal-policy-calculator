"""Build's values tags are current, and the line behind "who pays" has a source.

``scripts/derive_policy_tags.py`` writes the tags that pick Build's starting
packages. Nothing used to check them, and by December 2026 the committed file was
ten merges old. These tests derive every tag again and compare.

``planning/lanes/REVIEW_values_labels.md``.
"""

from __future__ import annotations

import math

import pytest

from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.composer.composer import _build_preset_policy
from fiscal_model.composer.progressivity import (
    INCIDENCE_FALLBACKS,
    PROPORTIONAL_TOP_QUINTILE_SHARE,
    PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES,
    TOP_QUINTILE_GROUP,
    incidence_family,
)
from fiscal_model.distribution import DistributionalEngine, IncomeGroupType
from fiscal_model.policy_tags_generated import POLICY_TAGS, TAG_SOURCES
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.published_distributions import number, read_table
from fiscal_model.ui.tabs.deficit_target import _DEDUCTION_REPEAL_TAGS
from scripts import derive_policy_tags as script

WRITE_THEM_AGAIN = (
    "Run: python scripts/derive_policy_tags.py. Then read Build's five starting packages "
    "beside their cards, because the tags pick them."
)


@pytest.fixture(scope="module")
def derived():
    return script.derive_all()


def _own_line(preset_id: str) -> float:
    """The top group's share of income after income tax, in the proposal's own table."""
    label = resolve_preset(preset_id)
    policy, _ = _build_preset_policy(label, PRESET_POLICIES[label])
    table = DistributionalEngine().analyze_policy(policy, group_type=IncomeGroupType.QUINTILE)
    left = {
        row.income_group.name: row.income_group.total_agi - row.income_group.baseline_tax
        for row in table.results
    }
    return left[TOP_QUINTILE_GROUP] / math.fsum(left.values())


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

    def test_each_share_is_held_to_the_people_it_counts(self, derived):
        _, _, rows = derived
        line = {row["preset_id"]: row["proportional_share"] for row in rows}
        # Published by the Treasury, the Joint Committee, the Tax Policy Center and
        # Borenstein and Davis, who rank families or tax returns.
        for preset_id in (
            "tcja-full-extension",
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

    def test_no_tag_depends_on_using_cbos_share_for_the_calculators_tables(self, derived):
        """Their top group is not a fifth of households, so its own share differs a little."""
        _, _, rows = derived
        own = {
            "microsim": _own_line("top-rate-39-6"),
            "synthetic": _own_line("ss-payroll-rate-13-4"),
        }
        assert own["microsim"] == pytest.approx(0.46, abs=0.01)
        assert own["synthetic"] == pytest.approx(0.49, abs=0.01)
        checked = 0
        for row in rows:
            if row["incidence_source"] not in own:
                continue
            by_line = {
                script.progressivity_tag(row["top_quintile_share"], line, row["ten_year"])
                for line in (row["proportional_share"], own[row["incidence_source"]])
            }
            assert len(by_line) == 1, f"{row['preset_id']}: {by_line}"
            checked += 1
        assert checked >= 20

    def test_ending_the_two_deductions_is_tagged_by_the_same_rule(self):
        """The engine does not run them, so Build sets their tags by hand."""
        tax_breaks = {row["tax_break"]: row for row in read_table("cbo_2019_tax_breaks.csv")}
        for name in ("mortgage_interest", "state_and_local_taxes"):
            top_fifth = number(tax_breaks[name]["highest"]) / 100
            tag = script.progressivity_tag(top_fifth, PROPORTIONAL_TOP_QUINTILE_SHARE, -1.0)
            assert tag == _DEDUCTION_REPEAL_TAGS["progressivity"], name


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
