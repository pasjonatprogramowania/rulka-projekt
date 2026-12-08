from __future__ import annotations

import math

import pytest

from tactical_sim.combat import (
    detection_rate,
    hit_probability,
    kill_probability,
    norm_cdf,
    sigma_at_range,
    split_rate,
)
from tactical_sim.models import ModelParams, default_unit, default_weapon_catalog
from tests.helpers import stationary_duel


def test_norm_cdf_known_values() -> None:
    assert norm_cdf(0) == pytest.approx(0.5)
    assert norm_cdf(1.96) == pytest.approx(0.975, abs=0.001)


def test_detection_rate_inverse_square_law() -> None:
    params = ModelParams(mu_ref=0.02, r_ref_m=1000, pow_ref_m2=12)
    unit = default_unit("u1", "Cel", "enemy", "czolgi", 5, 5)
    unit.width_m = 6
    unit.height_m = 2
    assert detection_rate(unit, 1000, params) == pytest.approx(0.02)
    assert detection_rate(unit, 2000, params) == pytest.approx(0.005)
    unit.width_m = 6
    unit.height_m = 4
    assert detection_rate(unit, 1000, params) == pytest.approx(0.08)


def test_hit_probability_matches_erf_formula() -> None:
    width, height, sigma_s, sigma_w = 7.0, 3.5, 2.0, 1.2
    expected = (2 * 0.5 * (1 + math.erf((width / (2 * sigma_s)) / math.sqrt(2))) - 1) * (
        2 * 0.5 * (1 + math.erf((height / (2 * sigma_w)) / math.sqrt(2))) - 1
    )
    assert hit_probability(width, height, sigma_s, sigma_w) == pytest.approx(expected)


def test_hit_probability_bounds_and_monotonicity() -> None:
    close = hit_probability(7, 3.5, 0.5, 0.5)
    far = hit_probability(7, 3.5, 3.0, 2.0)
    assert 0 <= far <= close <= 1
    assert hit_probability(7, 3.5, 0.05, 0.05) >= 0.999


def test_sigma_grows_linearly_with_range() -> None:
    assert sigma_at_range(1.0, 1000, 1000) == 1.0
    assert sigma_at_range(1.0, 2000, 1000) == 2.0


def test_kill_probability_and_split() -> None:
    catalog = default_weapon_catalog()
    assert kill_probability(catalog["ppk"], "armor") == pytest.approx(0.68)
    assert split_rate(1.2, 3) == pytest.approx(0.4)
    assert split_rate(1.2, 0) == 0


def test_target_area_used_for_detection() -> None:
    scenario = stationary_duel()
    target = scenario.units[1]
    rate = detection_rate(target, 600, scenario.model)
    assert rate > detection_rate(target, 1200, scenario.model)
