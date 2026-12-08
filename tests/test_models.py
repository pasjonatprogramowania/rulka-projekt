from __future__ import annotations

import pytest
from pydantic import ValidationError

from tactical_sim.models import (
    WEAPON_IDS,
    ModelParams,
    Scenario,
    Unit,
    WeaponSlot,
    default_unit,
    empty_scenario,
)
from tests.helpers import grid_scenario


def test_empty_scenario_is_valid() -> None:
    scenario = empty_scenario()
    assert scenario.map.cols * scenario.map.rows == len(scenario.terrain)
    assert len(scenario.weapons) == 5
    assert set(scenario.weapons) == set(WEAPON_IDS)
    assert scenario.units == []


def test_terrain_length_must_match_grid() -> None:
    with pytest.raises(ValidationError, match="terrain"):
        Scenario(name="zły", terrain=["open"] * 10)


def test_unit_cannot_start_in_water() -> None:
    scenario = grid_scenario(4, 4)
    scenario.terrain[5] = "water"
    with pytest.raises(ValidationError, match="wodzie"):
        scenario.units.append(default_unit("u1", "Test", "own", "piechota", 1, 1))
        Scenario.model_validate(scenario.model_dump())


def test_task_target_cannot_be_water() -> None:
    scenario = grid_scenario(4, 4)
    scenario.terrain[5] = "water"
    unit = default_unit("u1", "Test", "own", "piechota", 0, 0)
    unit.task = None
    scenario.units.append(unit)
    data = scenario.model_dump()
    data["units"][0]["task"] = {"type": "attack", "target_x": 1, "target_y": 1, "start_s": 0}
    with pytest.raises(ValidationError, match="wodzie"):
        Scenario.model_validate(data)


def test_duplicate_unit_ids_are_rejected() -> None:
    scenario = grid_scenario(6, 6)
    scenario.units.append(default_unit("u1", "A", "own", "piechota", 1, 1))
    with pytest.raises(ValidationError, match="unikalne"):
        Scenario.model_validate(
            {
                **scenario.model_dump(),
                "units": [scenario.units[0].model_dump(), scenario.units[0].model_dump()],
            }
        )


def test_units_cannot_share_a_cell() -> None:
    scenario = grid_scenario(6, 6)
    scenario.units.append(default_unit("u1", "A", "own", "piechota", 2, 2))
    scenario.units.append(default_unit("u2", "B", "enemy", "piechota", 2, 2))
    with pytest.raises(ValidationError, match="zajęty"):
        Scenario.model_validate(scenario.model_dump())


def test_weapon_slots_must_cover_all_five_types() -> None:
    unit = default_unit("u1", "A", "own", "piechota", 1, 1)
    broken = unit.model_dump()
    broken["weapons"].pop("km")
    with pytest.raises(ValidationError, match="środków walki"):
        Unit.model_validate(broken)


def test_ammo_cannot_exceed_normative() -> None:
    with pytest.raises(ValidationError, match="amunicja"):
        WeaponSlot(count=1, count_norm=1, ammo=10, ammo_norm=5)


def test_count_cannot_exceed_normative() -> None:
    with pytest.raises(ValidationError, match="środków walki"):
        WeaponSlot(count=3, count_norm=2, ammo=1, ammo_norm=2)


def test_model_speed_order_is_validated() -> None:
    with pytest.raises(ValidationError, match="prędkości"):
        ModelParams(v0_kmh=80, v_max_kmh=40)


def test_all_affiliation_presets_have_five_weapons() -> None:
    for affiliation in ["piechota", "zmechanizowane", "czolgi", "artyleria", "rozpoznanie"]:
        unit = default_unit("u1", "A", "own", affiliation, 1, 1)
        assert set(unit.weapons) == set(WEAPON_IDS)
        assert unit.mps.current <= unit.mps.norm
