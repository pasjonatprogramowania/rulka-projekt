"""Dyskretno-zdarzeniowy silnik walki zgodny z model_walki-projekt_2026.pdf."""

from __future__ import annotations

import heapq
import math
import random
from dataclasses import dataclass, field
from typing import Any

from tactical_sim.combat import (
    detection_rate,
    hit_probability,
    kill_probability,
    sigma_at_range,
    split_rate,
)
from tactical_sim.models import Scenario, TaskType, Unit
from tactical_sim.movement import step_speed_kmh
from tactical_sim.terrain import Coord, Grid

TASK_LABELS: dict[TaskType, str] = {
    "attack": "Natarcie",
    "defense": "Obrona",
    "march": "Marsz",
    "assembly": "Rozmieszczenie",
}


@dataclass
class Event:
    seq: int
    time_s: float
    kind: str
    message: str
    unit_id: str | None = None
    target_id: str | None = None
    x: int | None = None
    y: int | None = None
    weapon: str | None = None
    hit: bool | None = None
    kill: bool | None = None
    dt: float = 0.0

    def as_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "time_s": round(self.time_s, 2),
            "kind": self.kind,
            "message": self.message,
            "unit_id": self.unit_id,
            "target_id": self.target_id,
            "x": self.x,
            "y": self.y,
            "weapon": self.weapon,
            "hit": self.hit,
            "kill": self.kill,
            "dt": round(self.dt, 3),
        }


@dataclass
class UnitState:
    spec: Unit
    x: int
    y: int
    counts: dict[str, int]
    ammo: dict[str, int]
    mps: float
    alive: bool = True
    speed_kmh: float = 0.0
    status: str = "Oczekuje"
    route: list[Coord] | None = None
    route_length_m: float = 0.0
    progress_m: float = 0.0
    step_index: int = 0
    task_started: bool = False
    task_done: bool = False
    detected: set[str] = field(default_factory=set)
    fire_tokens: dict[str, int] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return self.spec.id

    @property
    def name(self) -> str:
        return self.spec.name

    def total_weapons(self) -> int:
        return sum(self.counts.values())


def _unit_state(unit: Unit) -> UnitState:
    return UnitState(
        spec=unit,
        x=unit.x,
        y=unit.y,
        counts={wid: slot.count for wid, slot in unit.weapons.items()},
        ammo={wid: slot.ammo for wid, slot in unit.weapons.items()},
        mps=float(unit.mps.current),
    )


class Simulation:
    """Kolejka zdarzeń z jednym ziarnem losowości i jawnym resetem procesu niszczenia."""

    def __init__(self, scenario: Scenario, seed: int | None = None) -> None:
        self.scenario = scenario
        self.grid: Grid = Grid.from_scenario(scenario)
        self.seed = scenario.model.seed if seed is None else seed
        self.rng = random.Random(self.seed)
        self.units: dict[str, UnitState] = {u.id: _unit_state(u) for u in scenario.units}
        self._order = {u.id: index for index, u in enumerate(scenario.units)}
        self.now = 0.0
        self.seq = 0
        self.finished = False
        self.winner: str | None = None
        self.epoch = 0
        self.log: list[Event] = []
        self._queue: list[tuple[float, int, str, dict[str, Any]]] = []
        self._queue_seq = 0
        self._last_time = 0.0
        self._last_event: Event | None = None
        self.had_both_sides = bool(self._side("own")) and bool(self._side("enemy"))
        if self.had_both_sides:
            self._reset_engagements()
        for unit in self.units.values():
            if unit.alive and unit.spec.task is not None:
                self._push(max(0.0, unit.spec.task.start_s), "task_start", unit_id=unit.id)
        self._check_finish()

    # --- kolejka ---------------------------------------------------------

    def _push(self, delay_s: float, kind: str, **payload: Any) -> None:
        when = max(self.now, self.now + max(0.0, delay_s))
        self._queue_seq += 1
        heapq.heappush(self._queue, (when, self._queue_seq, kind, payload))

    def _make_event(self, kind: str, message: str, **kwargs: Any) -> Event:
        self.seq += 1
        event = Event(seq=self.seq, time_s=self.now, kind=kind, message=message, **kwargs)
        event.dt = self.now - self._last_time
        self._last_time = self.now
        self.log.append(event)
        self._last_event = event
        return event

    # --- zapytania -------------------------------------------------------

    def _side(self, side: str) -> list[UnitState]:
        return [u for u in self.units.values() if u.alive and u.spec.side == side]

    def _enemies(self, unit: UnitState) -> list[UnitState]:
        other = "enemy" if unit.spec.side == "own" else "own"
        return [u for u in self._side(other) if u.alive]

    def max_range_m(self, unit: UnitState) -> float:
        ranges = [
            self.scenario.weapons[wid].max_range_m
            for wid, count in unit.counts.items()
            if count > 0 and wid in self.scenario.weapons
        ]
        return max(ranges, default=0.0)

    def _visible_distance(self, unit: UnitState, target: UnitState) -> tuple[bool, float]:
        if unit.x == target.x and unit.y == target.y:
            return False, 0.0
        distance = self.grid.centre_distance_m((unit.x, unit.y), (target.x, target.y))
        return self.grid.has_los((unit.x, unit.y), (target.x, target.y)), distance

    def _can_engage(self, unit: UnitState, target: UnitState) -> tuple[bool, float]:
        visible, distance = self._visible_distance(unit, target)
        if not visible:
            return False, distance
        return distance <= self.max_range_m(unit), distance

    def _targets_in_weapon_range(self, unit: UnitState, wid: str) -> list[UnitState]:
        weapon = self.scenario.weapons[wid]
        targets: list[UnitState] = []
        for target_id in sorted(unit.detected):
            target = self.units.get(target_id)
            if target is None or not target.alive:
                continue
            visible, distance = self._visible_distance(unit, target)
            if visible and distance <= weapon.max_range_m:
                targets.append(target)
        return targets

    def detected_targets(self, unit_id: str) -> set[str]:
        unit = self.units[unit_id]
        return set(unit.detected)

    # --- proces niszczenia ----------------------------------------------

    def _reset_engagements(self) -> None:
        """Reset po zmianie położenia dowolnej jednostki (wymóg modelu)."""

        self.epoch += 1
        for unit in self.units.values():
            unit.detected.clear()
            for wid in unit.fire_tokens:
                unit.fire_tokens[wid] += 1
        for shooter in self.units.values():
            if not shooter.alive:
                continue
            targets: list[tuple[UnitState, float]] = []
            for target in self._enemies(shooter):
                visible, distance = self._can_engage(shooter, target)
                if visible:
                    targets.append((target, distance))
            if not targets:
                continue
            total = len(targets)
            for target, distance in targets:
                rate = detection_rate(target.spec, distance, self.scenario.model) / total
                if rate <= 0:
                    continue
                self._push(
                    self.rng.expovariate(rate),
                    "detect",
                    unit_id=shooter.id,
                    target_id=target.id,
                    epoch=self.epoch,
                )

    def _schedule_fire(self, unit: UnitState) -> None:
        if not unit.detected:
            return
        for wid, weapon in self.scenario.weapons.items():
            count = unit.counts.get(wid, 0)
            ammo = unit.ammo.get(wid, 0)
            if count <= 0 or ammo <= 0:
                continue
            targets = self._targets_in_weapon_range(unit, wid)
            if not targets:
                continue
            token = unit.fire_tokens.get(wid, 0) + 1
            unit.fire_tokens[wid] = token
            rate = split_rate(weapon.lambda_s * count, len(targets))
            if rate <= 0:
                continue
            self._push(
                self.rng.expovariate(rate), "fire", unit_id=unit.id, weapon=wid, token=token, epoch=self.epoch
            )

    def _schedule_next_fire(self, unit: UnitState, wid: str) -> None:
        targets = self._targets_in_weapon_range(unit, wid)
        weapon = self.scenario.weapons[wid]
        count = unit.counts.get(wid, 0)
        ammo = unit.ammo.get(wid, 0)
        if not targets or count <= 0 or ammo <= 0 or not unit.alive:
            return
        token = unit.fire_tokens.get(wid, 0) + 1
        unit.fire_tokens[wid] = token
        rate = split_rate(weapon.lambda_s * count, len(targets))
        self._push(
            self.rng.expovariate(rate), "fire", unit_id=unit.id, weapon=wid, token=token, epoch=self.epoch
        )

    def _damage_target(self, target: UnitState) -> str | None:
        available = [(wid, count) for wid, count in target.counts.items() if count > 0]
        if not available:
            return None
        total = sum(count for _, count in available)
        roll = self.rng.uniform(0, total)
        running = 0
        chosen = available[0][0]
        for wid, count in available:
            running += count
            if roll <= running:
                chosen = wid
                break
        target.counts[chosen] -= 1
        return chosen

    # --- przemieszczanie -------------------------------------------------

    def _task_label(self, unit: UnitState) -> str:
        task = unit.spec.task
        return TASK_LABELS[task.type] if task else "Bez zadania"

    def _schedule_next_move(self, unit: UnitState) -> None:
        if unit.route is None or unit.step_index >= len(unit.route) - 1:
            self._push(0.0, "arrived", unit_id=unit.id)
            return
        a = unit.route[unit.step_index]
        b = unit.route[unit.step_index + 1]
        diagonal = a[0] != b[0] and a[1] != b[1]
        step_m = self.grid.cell_size_m * (math.sqrt(2) if diagonal else 1.0)
        speed = step_speed_kmh(
            self.grid.cell(*a),
            self.grid.cell(*b),
            unit.progress_m,
            step_m,
            unit.route_length_m,
            self.scenario.model,
        )
        if speed <= 0:
            unit.status = "Zablokowany"
            unit.speed_kmh = 0.0
            self._push(0.0, "blocked", unit_id=unit.id)
            return
        self._push(step_m / (speed / 3.6), "move", unit_id=unit.id, speed=speed, step_index=unit.step_index)

    # --- zdarzenia -------------------------------------------------------

    def _on_task_start(self, unit: UnitState) -> Event:
        unit.task_started = True
        task = unit.spec.task
        if task is None:
            return self._make_event("task", f"{unit.name}: brak zadania", unit_id=unit.id)
        unit.status = TASK_LABELS[task.type]
        route = self.grid.a_star((unit.x, unit.y), (task.target_x, task.target_y))
        if route is None:
            unit.status = "Brak trasy A*"
            unit.task_done = True
            return self._make_event(
                "no_route",
                f"Brak trasy A* dla {unit.name} — cel ({task.target_x}, {task.target_y}) nieosiągalny",
                unit_id=unit.id,
                x=task.target_x,
                y=task.target_y,
            )
        unit.route = route
        unit.route_length_m = self.grid.route_length_m(route)
        unit.step_index = 0
        unit.progress_m = 0.0
        if len(route) <= 1 or unit.route_length_m <= 0:
            unit.task_done = True
            unit.status = TASK_LABELS[task.type]
            return self._make_event(
                "arrived",
                f"{unit.name} osiągnął rejon zadania",
                unit_id=unit.id,
                x=unit.x,
                y=unit.y,
            )
        self._schedule_next_move(unit)
        return self._make_event(
            "task_start",
            f"Start zadania: {TASK_LABELS[task.type]} — {unit.name}",
            unit_id=unit.id,
            x=unit.x,
            y=unit.y,
        )

    def _on_move(self, unit: UnitState, payload: dict[str, Any]) -> Event | None:
        if unit.route is None or not unit.alive:
            return None
        if int(payload.get("step_index", -1)) != unit.step_index:
            return None
        if unit.mps <= 0:
            unit.status = "Brak MPS"
            unit.speed_kmh = 0.0
            unit.task_done = True
            return self._make_event("blocked_mps", f"Brak MPS — {unit.name} zatrzymany", unit_id=unit.id)
        a = unit.route[unit.step_index]
        b = unit.route[unit.step_index + 1]
        diagonal = a[0] != b[0] and a[1] != b[1]
        step_m = self.grid.cell_size_m * (math.sqrt(2) if diagonal else 1.0)
        unit.x, unit.y = b
        unit.progress_m = min(unit.route_length_m, unit.progress_m + step_m)
        unit.speed_kmh = float(payload.get("speed", 0.0))
        consumed = self.scenario.model.mps_per_km * (step_m / 1000.0)
        unit.mps = max(0.0, unit.mps - consumed)
        unit.step_index += 1
        unit.status = "W ruchu"
        dx = b[0] - a[0]
        dy = b[1] - a[1]
        unit.spec.heading_deg = math.degrees(math.atan2(dx, dy)) % 360
        self._reset_engagements()
        event = self._make_event(
            "move",
            f"{unit.name} → ({unit.x}, {unit.y}), {unit.speed_kmh:.1f} km/h",
            unit_id=unit.id,
            x=unit.x,
            y=unit.y,
        )
        if unit.step_index >= len(unit.route) - 1:
            unit.task_done = True
            unit.status = self._task_label(unit)
            unit.speed_kmh = 0.0
            self._push(0.0, "arrived", unit_id=unit.id)
        else:
            self._schedule_next_move(unit)
        return event

    def _on_detect(self, payload: dict[str, Any]) -> Event | None:
        if int(payload.get("epoch", -1)) != self.epoch:
            return None
        unit = self.units.get(str(payload.get("unit_id")))
        target = self.units.get(str(payload.get("target_id")))
        if unit is None or target is None or not unit.alive or not target.alive:
            return None
        visible, distance = self._can_engage(unit, target)
        if not visible:
            return None
        already = target.id in unit.detected
        unit.detected.add(target.id)
        if not already:
            self._schedule_fire(unit)
        return self._make_event(
            "detect",
            f"{unit.name} wykrył {target.name} ({distance:.0f} m)",
            unit_id=unit.id,
            target_id=target.id,
            x=target.x,
            y=target.y,
        )

    def _on_fire(self, payload: dict[str, Any]) -> Event | None:
        if int(payload.get("epoch", -1)) != self.epoch:
            return None
        unit = self.units.get(str(payload.get("unit_id")))
        wid = str(payload.get("weapon", ""))
        if unit is None or not unit.alive or wid not in self.scenario.weapons:
            return None
        if int(payload.get("token", -1)) != unit.fire_tokens.get(wid, 0):
            return None
        if unit.ammo.get(wid, 0) <= 0 or unit.counts.get(wid, 0) <= 0:
            return None
        targets = self._targets_in_weapon_range(unit, wid)
        if not targets:
            return None
        target = self.rng.choice(targets)
        weapon = self.scenario.weapons[wid]
        unit.ammo[wid] -= 1
        distance = self.grid.centre_distance_m((unit.x, unit.y), (target.x, target.y))
        sigma_s = sigma_at_range(weapon.sigma_s_m, distance, self.scenario.model.r_ref_m)
        sigma_w = sigma_at_range(weapon.sigma_w_m, distance, self.scenario.model.r_ref_m)
        pt = hit_probability(target.spec.width_m, target.spec.height_m, sigma_s, sigma_w)
        hit = self.rng.random() < pt
        kill = False
        destroyed_weapon: str | None = None
        if hit:
            pz = kill_probability(weapon, target.spec.target_class)
            kill = self.rng.random() < pz
            if kill and target.counts:
                destroyed_weapon = self._damage_target(target)
                if target.total_weapons() <= 0:
                    target.alive = False
                    target.status = "Zniszczona"
                    target.speed_kmh = 0.0
                    for other in self.units.values():
                        other.detected.discard(target.id)
        result = "trafienie" if hit else "chybienie"
        if kill:
            result = "zniszczenie"
        event = self._make_event(
            "shot",
            f"{unit.name} strzela do {target.name} ({weapon.name}) — {result}",
            unit_id=unit.id,
            target_id=target.id,
            x=target.x,
            y=target.y,
            weapon=wid,
            hit=hit,
            kill=kill,
        )
        if kill and not target.alive:
            self._make_event(
                "destroyed",
                f"{target.name} zniszczony",
                unit_id=target.id,
                target_id=target.id,
                x=target.x,
                y=target.y,
                weapon=destroyed_weapon,
                kill=True,
            )
        self._schedule_next_fire(unit, wid)
        return event

    # --- pętla -----------------------------------------------------------

    def _check_finish(self) -> None:
        if self.finished:
            return
        if self.had_both_sides and (not self._side("own") or not self._side("enemy")):
            side = "own" if self._side("own") else "enemy"
            self._finalize(f"Zwycięstwo: {'Własne' if side == 'own' else 'Przeciwnik'}", side)
            return
        if self.now >= self.scenario.model.max_time_s:
            self._finalize("Koniec symulacji — przekroczono czas", None)

    def _finalize(self, message: str, winner: str | None) -> None:
        self.finished = True
        self.winner = winner
        self._make_event("end", message, kill=None)
        self._queue.clear()

    def step(self) -> Event:
        if self.finished:
            if self._last_event is not None:
                return self._last_event
            return self._make_event("end", "Symulacja zakończona")
        while self._queue:
            when, _, kind, payload = heapq.heappop(self._queue)
            if when > self.scenario.model.max_time_s:
                self.now = self.scenario.model.max_time_s
                self._finalize("Koniec symulacji — przekroczono czas", None)
                return self._last_event or self._make_event("end", "Koniec symulacji")
            self.now = max(self.now, when)
            event: Event | None = None
            if kind == "task_start":
                unit = self.units.get(str(payload.get("unit_id")))
                if unit is not None and unit.alive:
                    event = self._on_task_start(unit)
            elif kind == "move":
                unit = self.units.get(str(payload.get("unit_id")))
                if unit is not None:
                    event = self._on_move(unit, payload)
            elif kind == "arrived":
                unit = self.units.get(str(payload.get("unit_id")))
                if unit is not None and unit.alive:
                    unit.speed_kmh = 0.0
                    unit.status = self._task_label(unit)
                    event = self._make_event(
                        "arrived",
                        f"{unit.name} osiągnął rejon zadania",
                        unit_id=unit.id,
                        x=unit.x,
                        y=unit.y,
                    )
            elif kind == "blocked":
                unit = self.units.get(str(payload.get("unit_id")))
                if unit is not None:
                    event = self._make_event(
                        "blocked",
                        f"{unit.name}: prędkość w tym terenie wynosi 0",
                        unit_id=unit.id,
                    )
            elif kind == "detect":
                event = self._on_detect(payload)
            elif kind == "fire":
                event = self._on_fire(payload)
            if event is None:
                continue
            self._check_finish()
            return event
        self._finalize("Brak dalszych zdarzeń — symulacja zakończona", None)
        return self._last_event or self._make_event("end", "Koniec symulacji")

    def run_to_end(self, max_events: int = 50_000) -> dict[str, Any]:
        for _ in range(max_events):
            if self.finished:
                break
            self.step()
        if not self.finished:
            self._finalize("Przerwano po limicie zdarzeń", None)
        return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        units = []
        for unit in self.units.values():
            units.append(
                {
                    "id": unit.id,
                    "name": unit.name,
                    "side": unit.spec.side,
                    "affiliation": unit.spec.affiliation,
                    "echelon": unit.spec.echelon,
                    "x": unit.x,
                    "y": unit.y,
                    "alive": unit.alive,
                    "speed_kmh": round(unit.speed_kmh, 2),
                    "status": unit.status,
                    "weapons": {
                        wid: {"count": unit.counts.get(wid, 0), "ammo": unit.ammo.get(wid, 0)}
                        for wid in self.scenario.weapons
                    },
                    "mps": round(unit.mps, 2),
                    "task": unit.spec.task.model_dump() if unit.spec.task else None,
                    "detected": sorted(unit.detected),
                }
            )
        return {
            "time_s": round(self.now, 2),
            "finished": self.finished,
            "winner": self.winner,
            "seed": self.seed,
            "epoch": self.epoch,
            "units": units,
            "log": [event.as_dict() for event in self.log],
        }


__all__ = ["Event", "Simulation", "UnitState"]
