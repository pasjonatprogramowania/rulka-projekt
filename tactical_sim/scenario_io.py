"""Serializacja scenariusza do JSON i XML z walidacją i bezstratnym round-tripem."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, TypeVar

from pydantic import ValidationError

from tactical_sim.models import (
    MapConfig,
    ModelParams,
    Resource,
    Scenario,
    Task,
    Unit,
    WeaponSlot,
    WeaponType,
)

DATA_DIR = Path(__file__).parent / "data"
TERRAIN_CODE = {"open": "o", "forest": "f", "water": "w"}
CODE_TERRAIN = {code: name for name, code in TERRAIN_CODE.items()}
T = TypeVar("T")


class ScenarioFormatError(ValueError):
    """Czytelny błąd pliku scenariusza."""


def _validation_message(exc: ValidationError) -> str:
    parts = []
    for error in exc.errors()[:8]:
        location = ".".join(str(item) for item in error["loc"])
        parts.append(f"{location}: {error['msg']}")
    return "Niepoprawny scenariusz — " + "; ".join(parts)


def scenario_from_json(text: str) -> Scenario:
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ScenarioFormatError(
            f"Niepoprawny JSON: {exc.msg} (linia {exc.lineno}, kolumna {exc.colno})"
        ) from exc
    if not isinstance(raw, dict):
        raise ScenarioFormatError("Niepoprawny scenariusz — główny element JSON musi być obiektem")
    try:
        return Scenario.model_validate(raw)
    except ValidationError as exc:
        raise ScenarioFormatError(_validation_message(exc)) from exc


def scenario_to_json(scenario: Scenario) -> str:
    return json.dumps(scenario.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n"


def _text(parent: ET.Element, tag: str) -> str:
    element = parent.find(tag)
    if element is None:
        raise ScenarioFormatError(f"Niepoprawny XML — brak elementu <{tag}>")
    return element.text or ""


def _number(parent: ET.Element, tag: str, cast: type[T]) -> T:
    raw = _text(parent, tag)
    try:
        return cast(raw)  # type: ignore[call-arg]
    except (TypeError, ValueError) as exc:
        raise ScenarioFormatError(f"Niepoprawny XML — <{tag}> ma wartość {raw!r}") from exc


def _check_children(element: ET.Element, allowed: set[str], context: str) -> None:
    for child in element:
        if child.tag not in allowed:
            raise ScenarioFormatError(f"Niepoprawny XML — {context}: nieznany element <{child.tag}>")


def _attr(element: ET.Element, name: str, context: str) -> str:
    value = element.get(name)
    if value is None:
        raise ScenarioFormatError(f"Niepoprawny XML — {context}: brak atrybutu {name}")
    return value


def _attr_number(element: ET.Element, name: str, context: str, cast: type[T]) -> T:
    raw = _attr(element, name, context)
    try:
        return cast(raw)  # type: ignore[call-arg]
    except (TypeError, ValueError) as exc:
        raise ScenarioFormatError(f"Niepoprawny XML — {context}: {name}={raw!r}") from exc


def scenario_from_xml(text: str) -> Scenario:
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ScenarioFormatError(f"Niepoprawny XML: {exc}") from exc
    if root.tag != "scenario":
        raise ScenarioFormatError("Niepoprawny XML — element główny musi mieć nazwę <scenario>")
    _check_children(root, {"name", "description", "map", "terrain", "weapons", "units", "model"}, "scenario")
    try:
        map_element = root.find("map")
        if map_element is None:
            raise ScenarioFormatError("Niepoprawny XML — brak elementu <map>")
        _check_children(map_element, set(), "map")
        map_config = MapConfig(
            lat0=_attr_number(map_element, "lat0", "map", float),
            lon0=_attr_number(map_element, "lon0", "map", float),
            cell_size_m=_attr_number(map_element, "cell_size_m", "map", float),
            cols=_attr_number(map_element, "cols", "map", int),
            rows=_attr_number(map_element, "rows", "map", int),
            osm_zoom=_attr_number(map_element, "osm_zoom", "map", int),
        )
        terrain_element = root.find("terrain")
        if terrain_element is None:
            raise ScenarioFormatError("Niepoprawny XML — brak elementu <terrain>")
        _check_children(terrain_element, {"row"}, "terrain")
        terrain: list[str] = []
        rows = terrain_element.findall("row")
        if len(rows) != map_config.rows:
            raise ScenarioFormatError(
                f"Niepoprawny XML — terrain: oczekiwano {map_config.rows} wierszy, jest {len(rows)}"
            )
        for row in rows:
            raw = (row.text or "").strip()
            if len(raw) != map_config.cols:
                raise ScenarioFormatError(
                    f"Niepoprawny XML — wiersz terenu ma {len(raw)} znaków, oczekiwano {map_config.cols}"
                )
            for code in raw:
                if code not in CODE_TERRAIN:
                    raise ScenarioFormatError(f"Niepoprawny XML — nieznany kod terenu {code!r}")
                terrain.append(CODE_TERRAIN[code])

        weapons: dict[str, WeaponType] = {}
        weapons_element = root.find("weapons")
        if weapons_element is None:
            raise ScenarioFormatError("Niepoprawny XML — brak elementu <weapons>")
        _check_children(weapons_element, {"weapon"}, "weapons")
        for weapon_element in weapons_element.findall("weapon"):
            _check_children(weapon_element, {"pz"}, "weapon")
            context = "weapon"
            wid = _attr(weapon_element, "id", context)
            pz: dict[str, float] = {}
            for pz_element in weapon_element.findall("pz"):
                key = _attr(pz_element, "class", "pz")
                pz[key] = _attr_number(pz_element, "value", "pz", float)
            weapons[wid] = WeaponType(
                id=wid,
                name=_attr(weapon_element, "name", context),
                kind=_attr(weapon_element, "kind", context),  # type: ignore[arg-type]
                max_range_m=_attr_number(weapon_element, "max_range_m", context, float),
                lambda_s=_attr_number(weapon_element, "lambda_s", context, float),
                sigma_s_m=_attr_number(weapon_element, "sigma_s_m", context, float),
                sigma_w_m=_attr_number(weapon_element, "sigma_w_m", context, float),
                pz=pz,  # type: ignore[arg-type]
            )
        if not weapons:
            raise ScenarioFormatError("Niepoprawny XML — <weapons> nie zawiera żadnego typu środka walki")

        units: list[Unit] = []
        units_element = root.find("units")
        if units_element is None:
            raise ScenarioFormatError("Niepoprawny XML — brak elementu <units>")
        _check_children(units_element, {"unit"}, "units")
        for unit_element in units_element.findall("unit"):
            _check_children(unit_element, {"mps", "weapons", "task"}, "unit")
            context = f"unit {unit_element.get('id', '?')}"
            slots: dict[str, WeaponSlot] = {}
            slots_element = unit_element.find("weapons")
            if slots_element is None:
                raise ScenarioFormatError(f"Niepoprawny XML — {context}: brak <weapons>")
            _check_children(slots_element, {"slot"}, "weapons")
            for slot_element in slots_element.findall("slot"):
                _check_children(slot_element, set(), "slot")
                wid = _attr(slot_element, "id", context)
                slots[wid] = WeaponSlot(
                    count=_attr_number(slot_element, "count", context, int),
                    count_norm=_attr_number(slot_element, "count_norm", context, int),
                    ammo=_attr_number(slot_element, "ammo", context, int),
                    ammo_norm=_attr_number(slot_element, "ammo_norm", context, int),
                )
            mps_element = unit_element.find("mps")
            if mps_element is None:
                raise ScenarioFormatError(f"Niepoprawny XML — {context}: brak <mps>")
            _check_children(mps_element, set(), "mps")
            mps = Resource(
                current=_attr_number(mps_element, "current", context, float),
                norm=_attr_number(mps_element, "norm", context, float),
            )
            task_element = unit_element.find("task")
            task = None
            if task_element is not None:
                task = Task(
                    type=_attr(task_element, "type", "task"),  # type: ignore[arg-type]
                    target_x=_attr_number(task_element, "target_x", "task", int),
                    target_y=_attr_number(task_element, "target_y", "task", int),
                    start_s=_attr_number(task_element, "start_s", "task", float),
                )
            units.append(
                Unit(
                    id=_attr(unit_element, "id", context),
                    name=_attr(unit_element, "name", context),
                    side=_attr(unit_element, "side", context),  # type: ignore[arg-type]
                    echelon=_attr(unit_element, "echelon", context),  # type: ignore[arg-type]
                    affiliation=_attr(unit_element, "affiliation", context),  # type: ignore[arg-type]
                    target_class=_attr(unit_element, "target_class", context),  # type: ignore[arg-type]
                    x=_attr_number(unit_element, "x", context, int),
                    y=_attr_number(unit_element, "y", context, int),
                    heading_deg=_attr_number(unit_element, "heading_deg", context, float),
                    width_m=_attr_number(unit_element, "width_m", context, float),
                    height_m=_attr_number(unit_element, "height_m", context, float),
                    weapons=slots,
                    mps=mps,
                    task=task,
                )
            )

        model_element = root.find("model")
        if model_element is None:
            raise ScenarioFormatError("Niepoprawny XML — brak elementu <model>")
        _check_children(model_element, set(), "model")
        model = ModelParams(
            seed=_attr_number(model_element, "seed", "model", int),
            v0_kmh=_attr_number(model_element, "v0_kmh", "model", float),
            v_max_kmh=_attr_number(model_element, "v_max_kmh", "model", float),
            v_min_kmh=_attr_number(model_element, "v_min_kmh", "model", float),
            mu_ref=_attr_number(model_element, "mu_ref", "model", float),
            r_ref_m=_attr_number(model_element, "r_ref_m", "model", float),
            pow_ref_m2=_attr_number(model_element, "pow_ref_m2", "model", float),
            mps_per_km=_attr_number(model_element, "mps_per_km", "model", float),
            max_time_s=_attr_number(model_element, "max_time_s", "model", float),
        )
        return Scenario(
            version=_attr(root, "version", "scenario"),  # type: ignore[arg-type]
            name=_text(root, "name"),
            description=_text(root, "description"),
            map=map_config,
            terrain=terrain,  # type: ignore[arg-type]
            units=units,
            weapons=weapons,
            model=model,
        )
    except ValidationError as exc:
        raise ScenarioFormatError(_validation_message(exc)) from exc


def scenario_to_xml(scenario: Scenario) -> str:
    root = ET.Element("scenario", {"version": scenario.version})
    ET.SubElement(root, "name").text = scenario.name
    ET.SubElement(root, "description").text = scenario.description
    map_element = ET.SubElement(
        root,
        "map",
        {
            "lat0": repr(scenario.map.lat0),
            "lon0": repr(scenario.map.lon0),
            "cell_size_m": repr(scenario.map.cell_size_m),
            "cols": str(scenario.map.cols),
            "rows": str(scenario.map.rows),
            "osm_zoom": str(scenario.map.osm_zoom),
        },
    )
    map_element.tail = "\n"
    terrain_element = ET.SubElement(root, "terrain")
    for y in range(scenario.map.rows):
        row = ET.SubElement(terrain_element, "row")
        row.text = "".join(
            TERRAIN_CODE[scenario.terrain[y * scenario.map.cols + x]] for x in range(scenario.map.cols)
        )
    weapons_element = ET.SubElement(root, "weapons")
    for weapon in scenario.weapons.values():
        weapon_element = ET.SubElement(
            weapons_element,
            "weapon",
            {
                "id": weapon.id,
                "name": weapon.name,
                "kind": weapon.kind,
                "max_range_m": repr(weapon.max_range_m),
                "lambda_s": repr(weapon.lambda_s),
                "sigma_s_m": repr(weapon.sigma_s_m),
                "sigma_w_m": repr(weapon.sigma_w_m),
            },
        )
        for target_class, probability in weapon.pz.items():
            ET.SubElement(weapon_element, "pz", {"class": target_class, "value": repr(probability)})
    units_element = ET.SubElement(root, "units")
    for unit in scenario.units:
        unit_element = ET.SubElement(
            units_element,
            "unit",
            {
                "id": unit.id,
                "name": unit.name,
                "side": unit.side,
                "echelon": unit.echelon,
                "affiliation": unit.affiliation,
                "target_class": unit.target_class,
                "x": str(unit.x),
                "y": str(unit.y),
                "heading_deg": repr(unit.heading_deg),
                "width_m": repr(unit.width_m),
                "height_m": repr(unit.height_m),
            },
        )
        ET.SubElement(unit_element, "mps", {"current": repr(unit.mps.current), "norm": repr(unit.mps.norm)})
        slots_element = ET.SubElement(unit_element, "weapons")
        for wid, slot in unit.weapons.items():
            ET.SubElement(
                slots_element,
                "slot",
                {
                    "id": wid,
                    "count": str(slot.count),
                    "count_norm": str(slot.count_norm),
                    "ammo": str(slot.ammo),
                    "ammo_norm": str(slot.ammo_norm),
                },
            )
        if unit.task is not None:
            ET.SubElement(
                unit_element,
                "task",
                {
                    "type": unit.task.type,
                    "target_x": str(unit.task.target_x),
                    "target_y": str(unit.task.target_y),
                    "start_s": repr(unit.task.start_s),
                },
            )
    ET.SubElement(
        root,
        "model",
        {
            "seed": str(scenario.model.seed),
            "v0_kmh": repr(scenario.model.v0_kmh),
            "v_max_kmh": repr(scenario.model.v_max_kmh),
            "v_min_kmh": repr(scenario.model.v_min_kmh),
            "mu_ref": repr(scenario.model.mu_ref),
            "r_ref_m": repr(scenario.model.r_ref_m),
            "pow_ref_m2": repr(scenario.model.pow_ref_m2),
            "mps_per_km": repr(scenario.model.mps_per_km),
            "max_time_s": repr(scenario.model.max_time_s),
        },
    )
    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def load_scenario_file(path: Path) -> Scenario:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return scenario_from_json(text)
    if path.suffix.lower() == ".xml":
        return scenario_from_xml(text)
    raise ScenarioFormatError(f"Nieobsługiwany format pliku: {path.suffix}; użyj .json lub .xml")


def save_scenario_file(scenario: Scenario, path: Path) -> None:
    if path.suffix.lower() == ".json":
        path.write_text(scenario_to_json(scenario), encoding="utf-8")
    elif path.suffix.lower() == ".xml":
        path.write_text(scenario_to_xml(scenario), encoding="utf-8")
    else:
        raise ScenarioFormatError(f"Nieobsługiwany format pliku: {path.suffix}; użyj .json lub .xml")


def example_pairs() -> list[dict[str, Any]]:
    scenarios: dict[str, dict[str, Any]] = {}
    for path in sorted(DATA_DIR.glob("przyklad-*.json")):
        scenario = load_scenario_file(path)
        scenarios[path.stem] = {
            "id": path.stem,
            "name": scenario.name,
            "description": scenario.description,
            "formats": [],
        }
    for path in sorted(DATA_DIR.glob("przyklad-*.xml")):
        if path.stem in scenarios:
            scenarios[path.stem]["formats"].append("xml")
    for path in sorted(DATA_DIR.glob("przyklad-*.json")):
        if path.stem in scenarios:
            scenarios[path.stem]["formats"].insert(0, "json")
    return list(scenarios.values())


def load_example(example_id: str, fmt: str) -> Scenario:
    if fmt not in {"json", "xml"}:
        raise ScenarioFormatError(f"Nieobsługiwany format: {fmt}")
    if "/" in example_id or "\\" in example_id or ".." in example_id:
        raise ScenarioFormatError("Niepoprawny identyfikator scenariusza")
    path = DATA_DIR / f"{example_id}.{fmt}"
    if not path.exists():
        raise ScenarioFormatError(f"Nie znaleziono scenariusza przykładowego: {path.name}")
    return load_scenario_file(path)


__all__ = [
    "DATA_DIR",
    "ScenarioFormatError",
    "example_pairs",
    "load_example",
    "load_scenario_file",
    "save_scenario_file",
    "scenario_from_json",
    "scenario_from_xml",
    "scenario_to_json",
    "scenario_to_xml",
]
