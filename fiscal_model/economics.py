"""
What is left of the library's older economic model.

Until December 2026 this module held ``EconomicModel``, a model of what a policy does to
output, jobs, interest rates and revenue. Only ``score_policy(dynamic=True)`` ran it. Its
multipliers and elasticities had no source, no page reported it, and it gave another answer
than the view with economic feedback on the website. That view is
:func:`fiscal_model.dynamic_view.run_dynamic_view`, and its numbers are ones that CBO has
published (``data_files/economic_feedback/``).

The module stays so that an import of one of its old names says where to look.
"""

from typing import NoReturn

#: The names that this module used to have.
REMOVED = ("DynamicEffects", "EconomicConditions", "EconomicModel")


def __getattr__(name: str) -> NoReturn:
    if name in REMOVED:
        # An AttributeError would lose its message in ``from ... import``.
        raise ImportError(
            f"{name} was removed in December 2026. Score the policy, then call "
            "fiscal_model.dynamic_view.run_dynamic_view(policy, result) for the view with "
            "economic feedback that the website shows."
        )
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
