"""Wspólne fabryki scenariuszy testowych."""

from __future__ import annotations

from tactical_sim.models import MapConfig, Scenario, Task, default_unit, empty_scenario


def grid_scenario(cols: int, rows: int, terrain: list[str] | None = None) -> Scenario:
    cells = terrain if terrain is not None else ["open"] * (cols * rows)
    return Scenario(
        name="Test",
        map=MapConfig(cols=cols, rows=rows, cell_size_m=200),
        terrain=cells,  # type: ignore[arg-type]
        units=[],
    )


def two_unit_scenario(distance_cells: int = 3, forest_between: bool = False) -> Scenario:
    scenario = empty_scenario(12, 12)
    scenario.name = "Starcie testowe"
    if forest_between:
        for y in range(0, 12):
            scenario.terrain[y * 12 + 5] = "forest"
    own = default_unit("w1", "Własna", "own", "zmechanizowane", 4, 6)
    own.task = Task(type="attack", target_x=10, target_y=6, start_s=0)
    enemy = default_unit("p1", "Przeciwnik", "enemy", "czolgi", 4 + distance_cells, 6)
    scenario.units = [own, enemy]
    return scenario


def stationary_duel() -> Scenario:
    scenario = empty_scenario(12, 12)
    scenario.name = "Pojedynek"
    scenario.model.max_time_s = 600
    own = default_unit("w1", "Własna", "own", "czolgi", 4, 6)
    enemy = default_unit("p1", "Przeciwnik", "enemy", "czolgi", 7, 6)
    scenario.units = [own, enemy]
    return scenario
