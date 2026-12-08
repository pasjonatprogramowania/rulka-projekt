from __future__ import annotations

import heapq
import math

import pytest

from tactical_sim.terrain import Coord, Grid
from tests.helpers import grid_scenario


def make_grid(cols: int = 8, rows: int = 8) -> Grid:
    return Grid.from_scenario(grid_scenario(cols, rows))


def test_water_blocks_movement_but_not_los() -> None:
    scenario = grid_scenario(4, 1)
    scenario.terrain[1] = "water"
    grid = Grid.from_scenario(scenario)
    assert grid.passable(0, 0)
    assert not grid.passable(1, 0)
    assert grid.has_los((0, 0), (3, 0))


def test_forest_blocks_los() -> None:
    scenario = grid_scenario(4, 1)
    scenario.terrain[1] = "forest"
    grid = Grid.from_scenario(scenario)
    assert not grid.has_los((0, 0), (3, 0))
    assert grid.passable(1, 0)


def test_los_includes_endpoints() -> None:
    scenario = grid_scenario(3, 3)
    scenario.terrain[0] = "forest"
    grid = Grid.from_scenario(scenario)
    assert not grid.has_los((0, 0), (2, 2))
    assert not grid.has_los((2, 2), (0, 0))


def _closed_supercover(a: Coord, b: Coord, size: int) -> set[Coord]:
    """Dokładne domknięte superpokrycie: przecięcie odcinka z każdym kwadratem."""

    x0, y0 = a
    x1, y1 = b
    dx = x1 - x0
    dy = y1 - y0
    cells: set[Coord] = set()
    for cy in range(size):
        for cx in range(size):
            lo, hi = 0.0, 1.0
            hit = True
            for p_value, q_value in (
                (-dx, x0 - (cx - 0.5)),
                (dx, (cx + 0.5) - x0),
                (-dy, y0 - (cy - 0.5)),
                (dy, (cy + 0.5) - y0),
            ):
                if p_value == 0:
                    if q_value < 0:
                        hit = False
                        break
                else:
                    t = q_value / p_value
                    if p_value < 0:
                        if t > hi:
                            hit = False
                            break
                        lo = max(lo, t)
                    else:
                        if t < lo:
                            hit = False
                            break
                        hi = min(hi, t)
            if hit and lo <= hi + 1e-12:
                cells.add((cx, cy))
    return cells


def test_los_matches_closed_supercover() -> None:
    grid = make_grid(8, 8)
    for x0 in range(8):
        for y0 in range(8):
            for x1 in range(8):
                for y1 in range(8):
                    assert set(grid.los_cells((x0, y0), (x1, y1))) == _closed_supercover(
                        (x0, y0), (x1, y1), 8
                    )


def test_los_is_symmetric_for_all_pairs() -> None:
    grid = make_grid(8, 8)
    for x0 in range(8):
        for y0 in range(8):
            for x1 in range(8):
                for y1 in range(8):
                    assert set(grid.los_cells((x0, y0), (x1, y1))) == set(grid.los_cells((x1, y1), (x0, y0)))


def test_corner_forest_blocks_los_in_both_directions() -> None:
    scenario = grid_scenario(12, 12)
    scenario.terrain[3 * 12 + 1] = "forest"
    grid = Grid.from_scenario(scenario)
    assert not grid.has_los((0, 0), (1, 7))
    assert not grid.has_los((1, 7), (0, 0))


def test_corner_forest_blocks_diagonal_los() -> None:
    for forest in [(1, 0), (0, 1)]:
        scenario = grid_scenario(3, 3)
        scenario.terrain[forest[1] * 3 + forest[0]] = "forest"
        grid = Grid.from_scenario(scenario)
        assert not grid.has_los((0, 0), (2, 2))


def test_a_star_avoids_water() -> None:
    scenario = grid_scenario(5, 5)
    for y in range(5):
        if y != 2:
            scenario.terrain[y * 5 + 2] = "water"
    grid = Grid.from_scenario(scenario)
    route = grid.a_star((0, 0), (4, 0))
    assert route is not None
    assert route[0] == (0, 0) and route[-1] == (4, 0)
    assert all(grid.passable(x, y) for x, y in route)


def test_a_star_prefers_open_over_forest_at_equal_length() -> None:
    scenario = grid_scenario(4, 3)
    for x in range(4):
        scenario.terrain[x] = "forest"
    grid = Grid.from_scenario(scenario)
    route = grid.a_star((0, 0), (3, 0))
    assert route is not None
    assert route[-1] == (3, 0)
    assert not any(grid.cell(x, y) == "forest" for x, y in route[1:-1])


def test_a_star_returns_none_when_wall_blocks() -> None:
    scenario = grid_scenario(5, 5)
    for y in range(5):
        scenario.terrain[y * 5 + 2] = "water"
    grid = Grid.from_scenario(scenario)
    assert grid.a_star((0, 0), (4, 0)) is None


def test_diagonal_cannot_cut_water_corner() -> None:
    scenario = grid_scenario(2, 2)
    scenario.terrain[1] = "water"
    scenario.terrain[2] = "water"
    grid = Grid.from_scenario(scenario)
    assert grid.a_star((0, 0), (1, 1)) is None


def test_route_length_and_distance() -> None:
    grid = make_grid()
    assert grid.route_length_m([(0, 0), (1, 0), (1, 1)]) == 400
    assert grid.centre_distance_m((0, 0), (3, 4)) == 1000


def _edge_cost(grid: Grid, a: Coord, b: Coord) -> float:
    for nx, ny, cost in grid.neighbours(*a):
        if (nx, ny) == b:
            return cost
    raise AssertionError("krawędź nie istnieje")


def _dijkstra_cost(grid: Grid, start: Coord, goal: Coord) -> float:
    best: dict[Coord, float] = {start: 0.0}
    heap: list[tuple[float, Coord]] = [(0.0, start)]
    while heap:
        distance, current = heapq.heappop(heap)
        if current == goal:
            return distance
        if distance > best.get(current, math.inf):
            continue
        for nx, ny, cost in grid.neighbours(*current):
            neighbour = (nx, ny)
            candidate = distance + cost
            if candidate < best.get(neighbour, math.inf):
                best[neighbour] = candidate
                heapq.heappush(heap, (candidate, neighbour))
    raise AssertionError("brak trasy")


def test_a_star_cost_matches_dijkstra_optimum() -> None:
    scenario = grid_scenario(12, 10)
    for x, y in [(3, 2), (3, 3), (3, 4), (7, 6), (8, 6), (8, 7)]:
        scenario.terrain[y * 12 + x] = "forest"
    for x, y in [(5, 5), (6, 5), (5, 6)]:
        scenario.terrain[y * 12 + x] = "water"
    grid = Grid.from_scenario(scenario)
    route = grid.a_star((0, 0), (11, 9))
    assert route is not None
    cost = sum(_edge_cost(grid, a, b) for a, b in zip(route, route[1:], strict=False))
    assert cost == pytest.approx(_dijkstra_cost(grid, (0, 0), (11, 9)))


def test_path_steps_are_adjacent() -> None:
    grid = make_grid(10, 10)
    route = grid.a_star((0, 0), (9, 9))
    assert route is not None
    for (x0, y0), (x1, y1) in zip(route, route[1:], strict=False):
        assert max(abs(x1 - x0), abs(y1 - y0)) == 1
