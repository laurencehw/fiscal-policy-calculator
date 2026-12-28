"""
What is left of the older step from a score to a macro model.

``policy_to_scenario`` booked every change as receipts unless the policy's type had the word
"spending" in its name, so a change in the defense budget reached the model as a tax. The
step that every page uses is :func:`fiscal_model.dynamic_view.build_macro_scenario`.

The module stays so that an import of the old name says where to look.
"""

from typing import NoReturn


def __getattr__(name: str) -> NoReturn:
    if name == "policy_to_scenario":
        # An AttributeError would lose its message in ``from ... import``.
        raise ImportError(
            "policy_to_scenario was removed in December 2026. Use "
            "fiscal_model.dynamic_view.build_macro_scenario(policy, result, is_spending_policy)."
        )
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
