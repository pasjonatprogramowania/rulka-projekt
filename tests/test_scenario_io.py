from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from tactical_sim.models import Scenario, empty_scenario
from tactical_sim.scenario_io import (
    ScenarioFormatError,
    example_pairs,
    load_example,
    load_scenario_file,
    save_scenario_file,
    scenario_from_json,
    scenario_from_xml,
    scenario_to_json,
    scenario_to_xml,
)
from tests.helpers import grid_scenario


def test_json_roundtrip_is_lossless() -> None:
    scenario = load_example("przyklad-1", "json")
    assert scenario_from_json(scenario_to_json(scenario)).model_dump() == scenario.model_dump()


def test_xml_roundtrip_is_lossless() -> None:
    scenario = load_example("przyklad-1", "json")
    assert scenario_from_xml(scenario_to_xml(scenario)).model_dump() == scenario.model_dump()


def test_examples_exist_in_both_formats_and_are_equal() -> None:
    pairs = example_pairs()
    assert len(pairs) >= 2
    for pair in pairs:
        assert "json" in pair["formats"] and "xml" in pair["formats"]
        json_scenario = load_example(pair["id"], "json")
        xml_scenario = load_example(pair["id"], "xml")
        assert json_scenario.model_dump() == xml_scenario.model_dump()


def test_bad_json_syntax_is_readable() -> None:
    with pytest.raises(ScenarioFormatError, match="Niepoprawny JSON"):
        scenario_from_json("{nie json")


def test_bad_xml_syntax_is_readable() -> None:
    with pytest.raises(ScenarioFormatError, match="Niepoprawny XML"):
        scenario_from_xml("<scenario>")


def test_missing_field_is_readable() -> None:
    scenario = empty_scenario()
    data = scenario.model_dump()
    data.pop("name")
    with pytest.raises(ScenarioFormatError, match="name"):
        scenario_from_json(__import__("json").dumps(data))


def test_wrong_type_is_readable() -> None:
    scenario = empty_scenario()
    data = scenario.model_dump()
    data["map"]["cols"] = "dużo"
    with pytest.raises(ScenarioFormatError, match="cols"):
        scenario_from_json(__import__("json").dumps(data))


def test_xml_unknown_element_is_rejected() -> None:
    scenario = empty_scenario()
    xml = scenario_to_xml(scenario).replace("</scenario>", "<extra/></scenario>")
    with pytest.raises(ScenarioFormatError, match="nieznany element"):
        scenario_from_xml(xml)


def test_xml_missing_required_element() -> None:
    scenario = empty_scenario()
    xml = scenario_to_xml(scenario)
    broken = xml.replace("<name>Nowy scenariusz</name>", "")
    with pytest.raises(ScenarioFormatError, match="name"):
        scenario_from_xml(broken)


def test_xml_escapes_names_and_description() -> None:
    scenario = empty_scenario()
    scenario.name = "A & B <test>"
    scenario.description = "Opis & <ważny>"
    restored = scenario_from_xml(scenario_to_xml(scenario))
    assert restored.name == scenario.name
    assert restored.description == scenario.description


def test_save_and_load_file(tmp_path: Path) -> None:
    scenario = grid_scenario(6, 5)
    for suffix in ("json", "xml"):
        path = tmp_path / f"scenariusz.{suffix}"
        save_scenario_file(scenario, path)
        loaded = load_scenario_file(path)
        assert loaded.model_dump() == scenario.model_dump()


def test_unknown_weapon_in_unit_is_rejected() -> None:
    scenario = empty_scenario()
    data = scenario.model_dump()
    unit = {
        "id": "u1",
        "name": "A",
        "side": "own",
        "echelon": "pluton",
        "affiliation": "piechota",
        "target_class": "soft",
        "x": 0,
        "y": 0,
        "heading_deg": 0,
        "width_m": 6,
        "height_m": 3,
        "weapons": {
            "km": {"count": 1, "count_norm": 1, "ammo": 1, "ammo_norm": 1},
            "ag": {"count": 0, "count_norm": 0, "ammo": 0, "ammo_norm": 0},
            "ppk": {"count": 0, "count_norm": 0, "ammo": 0, "ammo_norm": 0},
            "armata": {"count": 0, "count_norm": 0, "ammo": 0, "ammo_norm": 0},
            "mozdzierz": {"count": 0, "count_norm": 0, "ammo": 0, "ammo_norm": 0},
            "laser": {"count": 1, "count_norm": 1, "ammo": 1, "ammo_norm": 1},
        },
        "mps": {"current": 0, "norm": 10},
        "task": None,
    }
    data["units"] = [unit]
    with pytest.raises(ValidationError):
        Scenario.model_validate(data)
