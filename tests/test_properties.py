from __future__ import annotations

import math

from hypothesis import given
from hypothesis import strategies as st

from tactical_sim.combat import hit_probability
from tactical_sim.scenario_io import scenario_from_json, scenario_from_xml, scenario_to_json, scenario_to_xml
from tactical_sim.terrain import Grid
from tests.helpers import grid_scenario


@given(
    width=st.floats(min_value=1, max_value=30),
    height=st.floats(min_value=1, max_value=20),
    sigma_s=st.floats(min_value=0.1, max_value=8),
    sigma_w=st.floats(min_value=0.1, max_value=8),
)
def test_hit_probability_is_bounded(width: float, height: float, sigma_s: float, sigma_w: float) -> None:
    value = hit_probability(width, height, sigma_s, sigma_w)
    assert 0.0 <= value <= 1.0
    assert math.isfinite(value)


@given(
    near=st.floats(min_value=100, max_value=900),
    far=st.floats(min_value=1000, max_value=4000),
    width=st.floats(min_value=2, max_value=10),
    height=st.floats(min_value=1, max_value=5),
)
def test_hit_probability_decreases_with_range(near: float, far: float, width: float, height: float) -> None:
    base = 1.0
    near_value = hit_probability(width, height, base * near / 1000, base * near / 1000)
    far_value = hit_probability(width, height, base * far / 1000, base * far / 1000)
    assert far_value <= near_value


@given(
    name=st.text(alphabet=st.characters(blacklist_categories=("Cs",)), min_size=1, max_size=40),
    description=st.text(alphabet=st.characters(blacklist_categories=("Cs",)), max_size=120),
)
def test_json_and_xml_roundtrip_for_arbitrary_text(name: str, description: str) -> None:
    scenario = grid_scenario(5, 5)
    scenario.name = name
    scenario.description = description
    assert scenario_from_json(scenario_to_json(scenario)).model_dump() == scenario.model_dump()
    # XML nie przenosi znaków sterujących; porównujemy po oczyszczeniu.
    clean = "".join(ch for ch in description if ch.isprintable() or ch in "\n\t")
    scenario.description = clean
    scenario.name = "".join(ch for ch in name if ch.isprintable()).strip() or "x"
    assert scenario_from_xml(scenario_to_xml(scenario)).model_dump() == scenario.model_dump()


@given(seed=st.integers(min_value=0, max_value=1000))
def test_a_star_path_is_always_valid(seed: int) -> None:
    scenario = grid_scenario(8, 8)
    import random

    rng = random.Random(seed)
    for _ in range(10):
        x, y = rng.randrange(8), rng.randrange(8)
        if (x, y) not in {(0, 0), (7, 7)}:
            scenario.terrain[y * 8 + x] = "water"
    grid = Grid.from_scenario(scenario)
    route = grid.a_star((0, 0), (7, 7))
    if route is None:
        return
    assert route[0] == (0, 0) and route[-1] == (7, 7)
    for x, y in route:
        assert grid.passable(x, y)
    for (x0, y0), (x1, y1) in zip(route, route[1:], strict=False):
        assert max(abs(x1 - x0), abs(y1 - y0)) == 1
