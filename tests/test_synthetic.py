"""Tests for the synthetic head-on case: checked on synthetic data.

These tests confirm that the synthetic generator and its known answer agree. They measure
nothing about accuracy on real conjunctions.
"""

import math

import numpy as np
import pytest
from synthetic import DEFAULT_SEED, HeadOnCase, sample_relative_positions

N_SAMPLES = 1_000_000
TOLERANCE_STANDARD_ERRORS = 5.0  # decision S3


@pytest.mark.parametrize(
    ("sigma", "hard_body_radius"),
    [
        (100.0, 20.0),  # Pc about 2e-2
        (50.0, 50.0),  # Pc about 0.39
        (1000.0, 15.0),  # Pc about 1.1e-4, near the 1e-4 maneuver threshold
    ],
)
def test_head_on_sampled_share_matches_closed_form(sigma: float, hard_body_radius: float) -> None:
    case = HeadOnCase(sigma=sigma, hard_body_radius=hard_body_radius)
    positions = sample_relative_positions(case, N_SAMPLES)
    inside = np.hypot(positions[:, 0], positions[:, 1]) <= hard_body_radius
    share = float(inside.mean())

    standard_error = math.sqrt(case.pc * (1.0 - case.pc) / N_SAMPLES)
    assert abs(share - case.pc) <= TOLERANCE_STANDARD_ERRORS * standard_error, (
        f"sampled share {share:.6g} vs closed form {case.pc:.6g} "
        f"(tolerance {TOLERANCE_STANDARD_ERRORS} x {standard_error:.3g})"
    )


def test_closed_form_reference_values() -> None:
    # R = sigma: Pc = 1 - exp(-1/2).
    assert HeadOnCase(sigma=10.0, hard_body_radius=10.0).pc == pytest.approx(1 - math.exp(-0.5))
    # Tiny R/sigma: Pc is about R^2 / (2 sigma^2); expm1 keeps this precise.
    tiny = HeadOnCase(sigma=1e6, hard_body_radius=1.0)
    assert tiny.pc == pytest.approx(0.5e-12, rel=1e-9)


def test_closed_form_grows_with_radius() -> None:
    # Radii up to 5 sigma: beyond about 8.6 sigma, 1 - exp(-R^2/2 sigma^2) rounds to 1.0.
    pcs = [HeadOnCase(sigma=100.0, hard_body_radius=r).pc for r in (1.0, 10.0, 100.0, 500.0)]
    assert all(a < b for a, b in zip(pcs, pcs[1:], strict=False))
    assert pcs[0] > 0.0 and pcs[-1] < 1.0


def test_sampling_is_repeatable_with_fixed_seed() -> None:
    case = HeadOnCase(sigma=100.0, hard_body_radius=20.0)
    first = sample_relative_positions(case, 1000)
    second = sample_relative_positions(case, 1000, seed=DEFAULT_SEED)
    other = sample_relative_positions(case, 1000, seed=DEFAULT_SEED + 1)
    np.testing.assert_array_equal(first, second)
    assert not np.array_equal(first, other)


@pytest.mark.parametrize(
    ("sigma", "hard_body_radius"),
    [(0.0, 1.0), (-1.0, 1.0), (1.0, 0.0), (math.nan, 1.0), (1.0, math.inf)],
)
def test_head_on_case_rejects_bad_inputs(sigma: float, hard_body_radius: float) -> None:
    with pytest.raises(ValueError):
        HeadOnCase(sigma=sigma, hard_body_radius=hard_body_radius)


def test_sampling_rejects_non_positive_n() -> None:
    with pytest.raises(ValueError):
        sample_relative_positions(HeadOnCase(sigma=1.0, hard_body_radius=1.0), 0)
