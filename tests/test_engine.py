from __future__ import annotations

from tactical_sim.engine import Simulation
from tactical_sim.models import default_unit
from tests.helpers import stationary_duel, two_unit_scenario


def test_same_seed_produces_identical_run() -> None:
    scenario = stationary_duel()
    first = Simulation(scenario, seed=1234)
    second = Simulation(scenario, seed=1234)
    first.run_to_end()
    second.run_to_end()
    first_log = [(event.time_s, event.kind, event.message) for event in first.log]
    second_log = [(event.time_s, event.kind, event.message) for event in second.log]
    assert first_log == second_log


def test_different_seed_changes_run() -> None:
    scenario = stationary_duel()
    first = Simulation(scenario, seed=1)
    second = Simulation(scenario, seed=2)
    first.run_to_end()
    second.run_to_end()
    assert [event.time_s for event in first.log] != [event.time_s for event in second.log]


def test_movement_resets_destruction_process() -> None:
    scenario = two_unit_scenario(distance_cells=3)
    for unit in scenario.units:
        for slot in unit.weapons.values():
            slot.ammo = 0
    sim = Simulation(scenario, seed=7)
    saw_detection = False
    saw_move = False
    for _ in range(2000):
        event = sim.step()
        if event.kind == "detect":
            saw_detection = True
        if event.kind == "move":
            saw_move = True
            break
        if sim.finished:
            break
    assert saw_detection
    assert saw_move
    assert sim.epoch >= 2
    assert all(not unit.detected for unit in sim.units.values())


def test_forest_between_units_blocks_detection() -> None:
    scenario = two_unit_scenario(distance_cells=3, forest_between=True)
    scenario.model.max_time_s = 120
    sim = Simulation(scenario, seed=3)
    sim.run_to_end()
    assert not any(event.kind == "detect" for event in sim.log)


def test_ammo_is_consumed_and_units_can_destroy_each_other() -> None:
    scenario = stationary_duel()
    sim = Simulation(scenario, seed=11)
    sim.run_to_end()
    assert any(event.kind == "shot" for event in sim.log)
    assert any(event.kind == "destroyed" for event in sim.log)
    snapshot = sim.snapshot()
    start_ammo = {unit.id: sum(slot.ammo for slot in unit.weapons.values()) for unit in scenario.units}
    end_ammo = {
        unit["id"]: sum(item["ammo"] for item in unit["weapons"].values()) for unit in snapshot["units"]
    }
    assert any(end_ammo[uid] < start_ammo[uid] for uid in start_ammo)


def test_weapon_range_is_enforced_per_weapon() -> None:
    scenario = two_unit_scenario(distance_cells=10)
    scenario.units = [
        default_unit("w1", "Czołgi", "own", "czolgi", 1, 7),
        default_unit("p1", "Cel", "enemy", "czolgi", 11, 7),
    ]
    scenario.model.mu_ref = 0.2
    scenario.model.max_time_s = 180
    sim = Simulation(scenario, seed=3)
    sim.run_to_end()
    shots = [event for event in sim.log if event.kind == "shot"]
    assert shots
    assert all(event.weapon != "km" for event in shots)
    assert any(event.weapon == "armata" for event in shots)


def test_zero_ammo_blocks_shooting_but_not_detection() -> None:
    scenario = stationary_duel()
    for unit in scenario.units:
        for slot in unit.weapons.values():
            slot.ammo = 0
    sim = Simulation(scenario, seed=13)
    sim.run_to_end()
    assert any(event.kind == "detect" for event in sim.log)
    assert not any(event.kind == "shot" for event in sim.log)


def test_no_mps_blocks_movement() -> None:
    scenario = two_unit_scenario()
    scenario.units = [scenario.units[0]]
    scenario.units[0].mps.current = 0
    sim = Simulation(scenario, seed=5)
    for _ in range(500):
        event = sim.step()
        if event.kind == "blocked_mps":
            break
        if sim.finished:
            break
    assert any(event.kind == "blocked_mps" for event in sim.log)
    assert sim.units["w1"].x == scenario.units[0].x


def test_mps_decreases_during_march() -> None:
    scenario = two_unit_scenario(distance_cells=5)
    scenario.units = [scenario.units[0]]
    sim = Simulation(scenario, seed=9)
    for _ in range(300):
        sim.step()
        if any(event.kind == "move" for event in sim.log):
            break
        if sim.finished:
            break
    assert sim.units["w1"].mps < scenario.units[0].mps.current


def test_snapshot_contains_required_fields() -> None:
    scenario = stationary_duel()
    sim = Simulation(scenario, seed=1)
    snapshot = sim.snapshot()
    assert {"time_s", "finished", "seed", "epoch", "units", "log"} <= set(snapshot)
    unit = snapshot["units"][0]
    assert {"weapons", "mps", "status", "detected", "alive"} <= set(unit)
    assert len(unit["weapons"]) == 5


def test_run_without_enemy_ends_by_time() -> None:
    scenario = stationary_duel()
    scenario.units = [scenario.units[0]]
    scenario.model.max_time_s = 10
    sim = Simulation(scenario, seed=1)
    sim.run_to_end()
    assert sim.finished
