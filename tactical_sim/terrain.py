"""Model terenu: sieć kwadratów, przejezdność, linia widoczności i A*."""

from __future__ import annotations

import heapq
import math
from collections.abc import Iterator
from dataclasses import dataclass

from tactical_sim.models import Scenario, Terrain

Coord = tuple[int, int]
NEIGHBOURS_8: tuple[tuple[int, int], ...] = (
    (1, 0),
    (-1, 0),
    (0, 1),
    (0, -1),
    (1, 1),
    (1, -1),
    (-1, 1),
    (-1, -1),
)


@dataclass(frozen=True)
class Grid:
    """Niemutowalna siatka terenu z kosztami czasu wynikającymi z prędkości."""

    cols: int
    rows: int
    cell_size_m: float
    terrain: tuple[Terrain, ...]
    v0_kmh: float
    v_max_kmh: float

    @classmethod
    def from_scenario(cls, scenario: Scenario) -> Grid:
        return cls(
            cols=scenario.map.cols,
            rows=scenario.map.rows,
            cell_size_m=scenario.map.cell_size_m,
            terrain=tuple(scenario.terrain),
            v0_kmh=scenario.model.v0_kmh,
            v_max_kmh=scenario.model.v_max_kmh,
        )

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.cols and 0 <= y < self.rows

    def cell(self, x: int, y: int) -> Terrain:
        if not self.in_bounds(x, y):
            raise IndexError(f"kwadrat ({x}, {y}) poza siatką")
        return self.terrain[y * self.cols + x]

    def passable(self, x: int, y: int) -> bool:
        return self.in_bounds(x, y) and self.cell(x, y) != "water"

    def forest(self, x: int, y: int) -> bool:
        return self.in_bounds(x, y) and self.cell(x, y) == "forest"

    def los_cells(self, start: Coord, goal: Coord) -> list[Coord]:
        """Superpokrycie odcinka start-cel (DDA; dotknięte narożniki też należą)."""

        if start == goal:
            return [start]
        x, y = start
        dx = goal[0] - x
        dy = goal[1] - y
        step_x = 1 if dx > 0 else -1
        step_y = 1 if dy > 0 else -1
        delta_x = 1.0 / abs(dx) if dx else math.inf
        delta_y = 1.0 / abs(dy) if dy else math.inf
        t_max_x = 0.5 * delta_x if dx else math.inf
        t_max_y = 0.5 * delta_y if dy else math.inf
        cells: list[Coord] = [start]
        while (x, y) != goal:
            if t_max_x < t_max_y:
                x += step_x
                t_max_x += delta_x
            elif t_max_y < t_max_x:
                y += step_y
                t_max_y += delta_y
            else:
                # Odcinek przechodzi przez narożnik: oba kwadraty styku blokują LOS.
                x += step_x
                y += step_y
                t_max_x += delta_x
                t_max_y += delta_y
                for candidate in ((x - step_x, y), (x, y - step_y), (x, y)):
                    if self.in_bounds(*candidate) and candidate not in cells:
                        cells.append(candidate)
                continue
            cell = (x, y)
            if cell not in cells:
                cells.append(cell)
        return cells

    def has_los(self, start: Coord, goal: Coord) -> bool:
        """Las na odcinku blokuje widoczność; woda nie blokuje widoczności."""

        return not any(self.forest(x, y) for x, y in self.los_cells(start, goal))

    def _nominal_speed_kmh(self, x: int, y: int) -> float:
        if not self.passable(x, y):
            return 0.0
        if self.cell(x, y) == "forest":
            return 0.25 * self.v0_kmh
        return self.v_max_kmh

    def neighbours(self, x: int, y: int) -> Iterator[tuple[int, int, float]]:
        """Sąsiedzi z kosztem czasu w sekundach; bez ścinania narożnika wody."""

        for dx, dy in NEIGHBOURS_8:
            nx, ny = x + dx, y + dy
            if not self.passable(nx, ny):
                continue
            diagonal = dx != 0 and dy != 0
            if diagonal and (not self.passable(x + dx, y) or not self.passable(x, y + dy)):
                continue
            speed = self._nominal_speed_kmh(nx, ny)
            if speed <= 0:
                continue
            distance = self.cell_size_m * (math.sqrt(2) if diagonal else 1.0)
            yield nx, ny, distance / (speed / 3.6)

    def a_star(self, start: Coord, goal: Coord) -> list[Coord] | None:
        """Najkrótsza czasowo trasa; None gdy cel jest nieosiągalny."""

        if not self.passable(*start) or not self.passable(*goal):
            return None
        if start == goal:
            return [start]

        def heuristic(node: Coord) -> float:
            dx = abs(node[0] - goal[0])
            dy = abs(node[1] - goal[1])
            distance = math.hypot(dx, dy) * self.cell_size_m
            return distance / (self.v_max_kmh / 3.6)

        open_heap: list[tuple[float, int, Coord]] = [(heuristic(start), 0, start)]
        best: dict[Coord, float] = {start: 0.0}
        came: dict[Coord, Coord] = {}
        counter = 1
        while open_heap:
            _, _, current = heapq.heappop(open_heap)
            if current == goal:
                path = [current]
                while current in came:
                    current = came[current]
                    path.append(current)
                return list(reversed(path))
            for nx, ny, cost in self.neighbours(*current):
                neighbour = (nx, ny)
                candidate = best[current] + cost
                if candidate < best.get(neighbour, math.inf):
                    best[neighbour] = candidate
                    came[neighbour] = current
                    counter += 1
                    heapq.heappush(open_heap, (candidate + heuristic(neighbour), counter, neighbour))
        return None

    def route_length_m(self, route: list[Coord]) -> float:
        total = 0.0
        for (x0, y0), (x1, y1) in zip(route, route[1:], strict=False):
            step = math.hypot(x1 - x0, y1 - y0) * self.cell_size_m
            total += step
        return total

    def centre_distance_m(self, a: Coord, b: Coord) -> float:
        return math.hypot(b[0] - a[0], b[1] - a[1]) * self.cell_size_m


def speed_ms(kmh: float) -> float:
    return kmh / 3.6


def model_grid(scenario: Scenario) -> Grid:
    return Grid.from_scenario(scenario)


def route_between(scenario: Scenario, start: Coord, goal: Coord) -> list[Coord] | None:
    return Grid.from_scenario(scenario).a_star(start, goal)


__all__ = ["Coord", "Grid", "model_grid", "route_between", "speed_ms"]
