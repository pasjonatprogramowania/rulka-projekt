"""E2E pełnych przepływów użytkownika w prawdziwej przeglądarce."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.conftest import (
    click_cell,
    load_empty,
    load_example,
    scenario,
    screenshot,
)

pytestmark = pytest.mark.e2e


def test_map_layers_and_terrain_painting(page: Page, live_server: str, runtime_errors: list[str]) -> None:
    load_empty(page, live_server)
    expect(page.locator("#map")).to_be_visible()
    for layer in ("osm", "grid", "units", "tasks", "events"):
        expect(page.locator(f"[data-testid=layer-{layer}]")).to_be_checked()

    page.click("[data-testid=toggle-layers]")
    expect(page.locator("[data-testid=layers-panel]")).to_be_visible()
    page.uncheck("[data-testid=layer-grid]")
    expect(page.locator("path[data-cell]")).to_have_count(0)
    page.check("[data-testid=layer-grid]")
    expect(page.locator("path[data-cell]").first).to_be_visible()

    page.click("[data-testid=mode-forest]")
    click_cell(page, 10, 8)
    expect(page.locator('path[data-cell="10,8"]')).to_have_attribute("data-terrain", "forest")

    page.wait_for_function(
        "() => window.__tactical.state.scenario.terrain[8 * window.__tactical.state.scenario.map.cols + 10] === 'forest'"
    )

    page.click("[data-testid=mode-water]")
    click_cell(page, 11, 8)
    expect(page.locator('path[data-cell="11,8"]')).to_have_attribute("data-terrain", "water")
    page.wait_for_function(
        "() => window.__tactical.state.scenario.terrain[8 * window.__tactical.state.scenario.map.cols + 11] === 'water'"
    )

    data = scenario(page, live_server)
    assert data["terrain"][8 * data["map"]["cols"] + 10] == "forest"
    assert data["terrain"][8 * data["map"]["cols"] + 11] == "water"
    expect(page.locator("[data-testid=mode-hint]")).to_contain_text("Malowanie wody")
    screenshot(page, "01-warstwy-teren.png")


def test_add_units_edit_equipment_and_draw_task(
    page: Page, live_server: str, runtime_errors: list[str]
) -> None:
    load_empty(page, live_server)
    page.click("[data-testid=mode-add-own]")
    click_cell(page, 9, 8)
    expect(page.locator("[data-testid=unit-marker]")).to_have_count(1)
    expect(page.locator("[data-testid=inspector]")).to_be_visible()

    page.click("[data-testid=mode-add-enemy]")
    click_cell(page, 14, 8)
    expect(page.locator("[data-testid=unit-marker]")).to_have_count(2)

    own_marker = page.locator("[data-testid=unit-marker]").filter(has_text="Jednostka 1")
    own_marker.click()
    expect(page.locator("[data-testid=unit-name]")).to_have_value("Jednostka 1")
    page.fill("[data-testid=unit-name]", "1. kompania")
    page.locator("[data-testid=unit-name]").press("Tab")
    page.wait_for_function("() => window.__tactical.state.scenario.units.some(u => u.name === '1. kompania')")

    page.fill("[data-testid=weapon-count-km]", "4")
    page.locator("[data-testid=weapon-count-km]").press("Tab")
    page.wait_for_function(
        "() => window.__tactical.state.scenario.units.some(u => u.name === '1. kompania' && u.weapons.km.count === 4)"
    )
    page.fill("[data-testid=mps-current]", "60")
    page.locator("[data-testid=mps-current]").press("Tab")
    page.wait_for_function(
        "() => window.__tactical.state.scenario.units.some(u => u.name === '1. kompania' && u.mps.current === 60)"
    )

    page.click("[data-testid=mode-attack]")
    click_cell(page, 17, 8)
    page.wait_for_function(
        "() => window.__tactical.state.scenario.units.some(u => u.name === '1. kompania' && u.task && u.task.type === 'attack')"
    )
    expect(page.locator(".task-arrow.task-attack").first).to_be_visible()
    own_marker = page.locator("[data-testid=unit-marker]").filter(has_text="1. kompania")
    expect(own_marker.locator("svg.app6a")).to_have_count(1)
    screenshot(page, "02-jednostki-zadanie.png")


def test_json_xml_roundtrip_through_gui(
    page: Page, live_server: str, runtime_errors: list[str], tmp_path: Path
) -> None:
    load_example(page, live_server)
    expect(page.locator("[data-testid=unit-marker]")).to_have_count(4)
    original = scenario(page, live_server)

    with page.expect_download() as json_download:
        page.click("[data-testid=export-json]")
    json_path = tmp_path / "scenariusz.json"
    json_download.value.save_as(json_path)

    with page.expect_download() as xml_download:
        page.click("[data-testid=export-xml]")
    xml_path = tmp_path / "scenariusz.xml"
    xml_download.value.save_as(xml_path)

    exported = json.loads(json_path.read_text(encoding="utf-8"))
    assert exported["name"] == original["name"]
    assert len(exported["units"]) == len(original["units"])
    assert "<scenario" in xml_path.read_text(encoding="utf-8")

    page.click("[data-testid=btn-new]")
    expect(page.locator("[data-testid=btn-new]")).to_have_text("Potwierdź nowy")
    page.click("[data-testid=btn-new]")
    expect(page.locator("#emptyState")).to_be_visible()

    page.set_input_files("[data-testid=file-import]", json_path)
    expect(page.locator("[data-testid=unit-marker]")).to_have_count(4)
    page.wait_for_function(
        "name => document.querySelector('#scenarioName').value === name",
        arg=original["name"],
    )
    page.wait_for_function(
        "() => window.__tactical.state.scenario && window.__tactical.state.scenario.units.length === 4"
    )

    page.set_input_files("[data-testid=file-import]", xml_path)
    expect(page.locator("[data-testid=unit-marker]")).to_have_count(4)
    restored = scenario(page, live_server)
    assert restored["name"] == original["name"]
    assert len(restored["units"]) == len(original["units"])
    assert restored["terrain"] == original["terrain"]
    screenshot(page, "03-import-eksport.png")


def test_layout_at_1280_and_1920(page: Page, live_server: str, runtime_errors: list[str]) -> None:
    load_example(page, live_server)
    page.set_viewport_size({"width": 1280, "height": 800})
    expect(page.locator("#map")).to_be_visible()
    expect(page.locator("[data-testid=sim-clock]")).to_be_visible()
    expect(page.locator("[data-testid=mode-hint]")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    screenshot(page, "06-layout-1280.png")
    page.set_viewport_size({"width": 1920, "height": 1080})
    expect(page.locator("#map")).to_be_visible()
    expect(page.locator("[data-testid=inspector]")).to_be_hidden()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    screenshot(page, "07-layout-1920.png")


def test_simulation_play_pause_step_reset(page: Page, live_server: str, runtime_errors: list[str]) -> None:
    load_example(page, live_server)
    expect(page.locator("[data-testid=unit-marker]")).to_have_count(4)
    page.click("[data-testid=btn-start]")
    expect(page.locator("[data-testid=event-log] li").first).to_be_visible(timeout=20000)
    page.wait_for_function(
        "() => Array.from(document.querySelectorAll('#eventLog .m')).some(el => el.textContent.includes('strzela'))",
        timeout=20000,
    )
    expect(page.locator("[data-testid=sim-clock]")).not_to_have_text("00:00:00")
    page.click("[data-testid=btn-pause]")
    expect(page.locator("[data-testid=sim-state]")).to_have_text("Pauza")
    events_before = page.locator("[data-testid=event-log] li").count()
    page.click("[data-testid=btn-step]")
    page.wait_for_function(
        "before => document.querySelectorAll('[data-testid=event-log] li').length > before",
        arg=events_before,
    )
    expect(page.locator("[data-testid=sim-state]")).to_have_text("Pauza")
    screenshot(page, "04-symulacja.png")

    page.click("[data-testid=btn-reset]")
    expect(page.locator("[data-testid=sim-clock]")).to_have_text("00:00:00")
    expect(page.locator("[data-testid=event-log] li")).to_have_count(0)
    expect(page.locator("[data-testid=sim-state]")).to_have_text("Gotowa")
    screenshot(page, "05-reset.png")
