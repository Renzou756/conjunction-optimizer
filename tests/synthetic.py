"""Synthetic test cases with known answers.

CI uses synthetic data only (see `docs/ci_plan.md`). Every case here returns its inputs
together with the answer the code under test must reproduce. Tests built on these cases are
"checked on synthetic data": they show that the code does the math correctly, and say nothing
about accuracy on real conjunctions.

Phase 1 holds only the head-on case. The CDM table generator is built in Phase 2, after the
real training file's header has been read (Phase 1 decision S0, the user's choice). Later
phases add their own cases in their own PRs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

DEFAULT_SEED = 20261217
"""Fixed seed for every random draw, so a failing test repeats exactly (decision S2)."""


@dataclass(frozen=True)
class HeadOnCase:
    """Head-on encounter with zero miss distance in the encounter plane.

    The combined position uncertainty of the two objects is an isotropic 2D Gaussian with
    standard deviation `sigma` (metres) in each axis, centred on the miss point (the origin).
    A collision happens when the relative position falls inside the hard-body circle of
    radius `hard_body_radius` (metres).
    """

    sigma: float
    hard_body_radius: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.sigma) and self.sigma > 0):
            raise ValueError(f"sigma must be a positive finite number, got {self.sigma}")
        if not (math.isfinite(self.hard_body_radius) and self.hard_body_radius > 0):
            raise ValueError(
                f"hard_body_radius must be a positive finite number, got {self.hard_body_radius}"
            )

    @property
    def pc(self) -> float:
        """Known answer: Pc = 1 - exp(-R^2 / (2 sigma^2)).

        The squared distance from the origin, divided by sigma^2, follows a chi-squared
        distribution with 2 degrees of freedom, whose CDF is 1 - exp(-x/2). `expm1` keeps
        precision when Pc is tiny.
        """
        ratio = self.hard_body_radius / self.sigma
        return -math.expm1(-0.5 * ratio * ratio)


def sample_relative_positions(case: HeadOnCase, n: int, seed: int = DEFAULT_SEED) -> np.ndarray:
    """Draw `n` relative positions (metres) in the encounter plane, shape (n, 2)."""
    if n <= 0:
        raise ValueError(f"n must be positive, got {n}")
    rng = np.random.default_rng(seed)
    return rng.standard_normal((n, 2)) * case.sigma
