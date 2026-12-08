"""Generator dwóch gotowych scenariuszy w JSON i XML (jedyne źródło przykładów)."""

from __future__ import annotations

from pathlib import Path

from tactical_sim.models import Scenario, Task, default_unit, empty_scenario
from tactical_sim.scenario_io import save_scenario_file

OUT = Path(__file__).resolve().parent.parent / "tactical_sim" / "data"


def blank(cols: int, rows: int, name: str, description: str) -> Scenario:
    scenario = empty_scenario(cols, rows)
    scenario.name = name
    scenario.description = description
    return scenario


def set_rect(scenario: Scenario, x0: int, x1: int, y0: int, y1: int, terrain: str) -> None:
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if 0 <= x < scenario.map.cols and 0 <= y < scenario.map.rows:
                scenario.terrain[y * scenario.map.cols + x] = terrain  # type: ignore[call-overload]


def set_ellipse(scenario: Scenario, cx: int, cy: int, rx: int, ry: int, terrain: str) -> None:
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            inside = ((x - cx) / max(rx, 1)) ** 2 + ((y - cy) / max(ry, 1)) ** 2 <= 1.0
            if inside and 0 <= x < scenario.map.cols and 0 <= y < scenario.map.rows:
                scenario.terrain[y * scenario.map.cols + x] = terrain  # type: ignore[call-overload]


def add_unit(
    scenario: Scenario,
    uid: str,
    name: str,
    side: str,
    affiliation: str,
    echelon: str,
    x: int,
    y: int,
    task_type: str | None = None,
    tx: int = 0,
    ty: int = 0,
    start: float = 0.0,
) -> None:
    item = default_unit(uid, name, side, affiliation, x, y)  # type: ignore[arg-type]
    item.echelon = echelon  # type: ignore[assignment]
    if task_type is not None:
        item.task = Task(type=task_type, target_x=tx, target_y=ty, start_s=start)  # type: ignore[arg-type]
    scenario.units.append(item)


def build_przyklad_1() -> Scenario:
    scenario = blank(
        30,
        20,
        "Przełamanie na Bemowie",
        "Scenariusz ćwiczebny: dwie kompanie zmechanizowane natarciem na przygotowaną obronę, "
        "z jeziorem i pasami lasu ograniczającymi widoczność.",
    )
    # punkt referencyjny 52.253497, 20.897119 jest środkiem mapy 30x20
    scenario.map.lat0 = 52.23553121
    scenario.map.lon0 = 20.85309630
    set_ellipse(scenario, 5, 15, 3, 2, "water")
    set_rect(scenario, 8, 12, 9, 10, "forest")
    set_rect(scenario, 15, 18, 5, 6, "forest")
    set_rect(scenario, 21, 25, 2, 3, "forest")
    set_rect(scenario, 24, 27, 12, 13, "forest")
    set_rect(scenario, 12, 14, 15, 16, "forest")
    add_unit(
        scenario,
        "w1",
        "1. kompania zmechanizowana",
        "own",
        "zmechanizowane",
        "kompania",
        3,
        6,
        "attack",
        22,
        12,
        0,
    )
    add_unit(
        scenario,
        "w2",
        "2. kompania zmechanizowana",
        "own",
        "zmechanizowane",
        "kompania",
        4,
        3,
        "march",
        16,
        9,
        120,
    )
    add_unit(scenario, "w3", "1. pluton czołgów", "own", "czolgi", "pluton", 2, 8, "attack", 21, 10, 60)
    add_unit(scenario, "w4", "bateria artylerii", "own", "artyleria", "kompania", 2, 2, "assembly", 7, 2, 0)
    add_unit(
        scenario, "p1", "obrona 1. kompanii", "enemy", "piechota", "kompania", 23, 14, "defense", 21, 11, 0
    )
    add_unit(
        scenario,
        "p2",
        "odwód zmechanizowany",
        "enemy",
        "zmechanizowane",
        "pluton",
        26,
        9,
        "defense",
        24,
        10,
        300,
    )
    add_unit(scenario, "p3", "czołgi wsparcia", "enemy", "czolgi", "pluton", 22, 16, "attack", 13, 12, 600)
    add_unit(
        scenario,
        "p4",
        "artyleria przeciwnika",
        "enemy",
        "artyleria",
        "kompania",
        28,
        17,
        "assembly",
        27,
        15,
        0,
    )
    return scenario


def build_przyklad_2() -> Scenario:
    scenario = blank(
        16,
        12,
        "Bliskie starcie",
        "Zwarty scenariusz do szybkiego sprawdzenia wykrywania i wymiany ognia; jednostki "
        "rozmieszczone w odległości 600 m na terenie otwartym.",
    )
    # punkt referencyjny 52.253497, 20.897119 jest środkiem mapy 16x12
    scenario.map.lat0 = 52.24271770
    scenario.map.lon0 = 20.87364023
    set_rect(scenario, 1, 3, 8, 10, "forest")
    set_rect(scenario, 12, 14, 1, 3, "forest")
    add_unit(
        scenario,
        "w1",
        "1. kompania zmechanizowana",
        "own",
        "zmechanizowane",
        "kompania",
        6,
        6,
        "attack",
        10,
        6,
        0,
    )
    add_unit(scenario, "w2", "1. pluton czołgów", "own", "czolgi", "pluton", 6, 4, "defense", 6, 5, 0)
    add_unit(scenario, "p1", "czołgi przeciwnika", "enemy", "czolgi", "pluton", 9, 6, "defense", 8, 6, 0)
    add_unit(scenario, "p2", "piechota zmotoryzowana", "enemy", "piechota", "pluton", 9, 4, "attack", 7, 4, 0)
    return scenario


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for index, builder in enumerate((build_przyklad_1, build_przyklad_2), start=1):
        scenario = builder()
        save_scenario_file(scenario, OUT / f"przyklad-{index}.json")
        save_scenario_file(scenario, OUT / f"przyklad-{index}.xml")
        print(
            f"zapisano przyklad-{index}: {len(scenario.units)} jednostek, "
            f"{scenario.map.cols}x{scenario.map.rows}"
        )


if __name__ == "__main__":
    main()
