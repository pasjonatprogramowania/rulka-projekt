from __future__ import annotations

import pytest

from tactical_sim.models import ModelParams
from tactical_sim.movement import cell_speed_kmh, open_speed_kmh, step_speed_kmh, step_time_s


def model() -> ModelParams:
    return ModelParams(v0_kmh=10, v_max_kmh=50, v_min_kmh=10)


def test_open_speed_ramps_to_vmax() -> None:
    params = model()
    assert open_speed_kmh(0, 1000, params) == 10
    assert open_speed_kmh(500, 1000, params) == 30
    assert open_speed_kmh(1000, 1000, params) == 50


def test_open_speed_zero_beyond_route() -> None:
    assert open_speed_kmh(1001, 1000, model()) == 0
    assert open_speed_kmh(0, 0, model()) == 0


def test_forest_speed_is_quarter_of_v0() -> None:
    assert cell_speed_kmh("forest", 500, 1000, model()) == 2.5
    assert cell_speed_kmh("water", 500, 1000, model()) == 0


def test_step_speed_is_arithmetic_mean_of_two_cells() -> None:
    # las: 2.5 km/h; teren otwarty przy 200/1000 trasy: 10 + 40 * 0.2 = 18 km/h
    assert step_speed_kmh("forest", "open", 0, 200, 1000, model()) == pytest.approx(10.25)


def test_step_time_uses_speed() -> None:
    assert step_time_s(36, 1000) == pytest.approx(100.0)
    assert step_time_s(0, 1000) == float("inf")
