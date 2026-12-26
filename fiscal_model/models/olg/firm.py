"""
The firm: what capital and work produce, and what each is paid.

    output   Y = A · K^α · L^(1−α)
    return   r = α · Y / K − δ
    wage     w = (1 − α) · Y / L

Capital and work are each paid what the last unit of them adds to output, so the two
payments and the depreciation of capital use up all of it.
"""

from __future__ import annotations

import numpy as np


def factor_prices(K, L, alpha: float, delta: float, tfp: float = 1.0):
    """
    Return on capital after depreciation, and the wage, for a capital stock and an amount of work.

    ``K`` and ``L`` can be numbers or arrays. Returns ``(r, w)``.
    """
    K = np.maximum(K, 1e-10)
    L = np.maximum(L, 1e-10)
    capital_per_worker = K / L
    r = alpha * tfp * capital_per_worker ** (alpha - 1.0) - delta
    w = (1.0 - alpha) * tfp * capital_per_worker**alpha
    return r, w


def output(K, L, alpha: float, tfp: float = 1.0):
    """Output Y = A · K^α · L^(1−α), for numbers or arrays."""
    K = np.maximum(K, 1e-10)
    L = np.maximum(L, 1e-10)
    return tfp * K**alpha * L ** (1.0 - alpha)
