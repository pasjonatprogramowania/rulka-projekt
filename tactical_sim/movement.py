"""Model przemieszczania: prędkość zależna od trasy i terenu."""

from __future__ import annotations

from tactical_sim.models import ModelParams, Terrain


def open_speed_kmh(d_travelled_m: float, route_length_m: float, model: ModelParams) -> float:
    """Wzór v(d) = (v_max - v_min) / D * d + v0; poza trasą prędkość 0.

    D oznacza długość trasy, d(t) przebytą odległość. Źródło podaje 0 dla d > D;
    przyjmujemy, że dotyczy to zakończonej trasy (dokumentacja w DOMAIN_SPEC).
    """

    if route_length_m <= 0 or d_travelled_m < 0:
        return 0.0
    if d_travelled_m > route_length_m:
        return 0.0
    return model.v0_kmh + (model.v_max_kmh - model.v_min_kmh) * (d_travelled_m / route_length_m)


def cell_speed_kmh(
    terrain: Terrain,
    progress_m: float,
    route_length_m: float,
    model: ModelParams,
) -> float:
    if terrain == "water":
        return 0.0
    if terrain == "forest":
        return 0.25 * model.v0_kmh
    return open_speed_kmh(progress_m, route_length_m, model)


def step_speed_kmh(
    from_cell: Terrain,
    to_cell: Terrain,
    progress_m: float,
    step_m: float,
    route_length_m: float,
    model: ModelParams,
) -> float:
    """Średnia arytmetyczna prędkości w dwóch sąsiednich kwadratach."""

    first = cell_speed_kmh(from_cell, progress_m, route_length_m, model)
    second = cell_speed_kmh(to_cell, progress_m + step_m, route_length_m, model)
    return (first + second) / 2.0


def step_time_s(speed_kmh: float, step_m: float) -> float:
    if speed_kmh <= 0:
        return float("inf")
    return step_m / (speed_kmh / 3.6)


__all__ = ["cell_speed_kmh", "open_speed_kmh", "step_speed_kmh", "step_time_s"]
