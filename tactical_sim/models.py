"""Modele domenowe scenariusza, środków walki i parametrów modelu."""

from __future__ import annotations

from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Terrain = Literal["open", "forest", "water"]
Side = Literal["own", "enemy"]
Echelon = Literal["druzyna", "pluton", "kompania", "batalion", "brygada"]
Affiliation = Literal["piechota", "zmechanizowane", "czolgi", "artyleria", "rozpoznanie"]
TargetClass = Literal["soft", "armor", "heavy"]
TaskType = Literal["attack", "defense", "march", "assembly"]

TERRAIN_TYPES: tuple[str, ...] = ("open", "forest", "water")
WEAPON_IDS: tuple[str, ...] = ("km", "ag", "ppk", "armata", "mozdzierz")
TASK_LABELS: dict[str, str] = {
    "attack": "Natarcie",
    "defense": "Obrona",
    "march": "Marsz",
    "assembly": "Rozmieszczenie",
}
SIDE_LABELS = {"own": "Własne", "enemy": "Przeciwnik"}
AFFILIATION_LABELS = {
    "piechota": "Piechota",
    "zmechanizowane": "Zmechanizowane",
    "czolgi": "Czołgi",
    "artyleria": "Artyleria",
    "rozpoznanie": "Rozpoznanie",
}
ECHELON_LABELS = {
    "druzyna": "Drużyna",
    "pluton": "Pluton",
    "kompania": "Kompania",
    "batalion": "Batalion",
    "brygada": "Brygada",
}


class WeaponType(BaseModel):
    """Typ środka walki i jego parametry ogniowe."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    kind: Literal["direct", "indirect"]
    max_range_m: float = Field(gt=0)
    lambda_s: float = Field(gt=0, description="Intensywność strzelania, strzały na sekundę")
    sigma_s_m: float = Field(gt=0, description="Odchylenie standardowe w szerokości na r_ref")
    sigma_w_m: float = Field(gt=0, description="Odchylenie standardowe w wysokości na r_ref")
    pz: dict[TargetClass, float]

    @field_validator("pz")
    @classmethod
    def _pz_complete(cls, value: dict[str, float]) -> dict[str, float]:
        if not {"soft", "armor", "heavy"} <= set(value):
            raise ValueError("pz musi zawierać klasy celu: soft, armor, heavy")
        for key, prob in value.items():
            if not 0.0 <= prob <= 1.0:
                raise ValueError(f"pz[{key}] musi należeć do [0, 1]")
        return value


def default_weapon_catalog() -> dict[str, WeaponType]:
    """Pięć niejednorodnych środków walki z realistycznymi parametrami domyślnymi."""

    return {
        "km": WeaponType(
            id="km",
            name="Karabin maszynowy 7,62 mm",
            kind="direct",
            max_range_m=900,
            lambda_s=1.2,
            sigma_s_m=0.55,
            sigma_w_m=0.45,
            pz={"soft": 0.18, "armor": 0.01, "heavy": 0.005},
        ),
        "ag": WeaponType(
            id="ag",
            name="Granatnik automatyczny 30 mm",
            kind="direct",
            max_range_m=1700,
            lambda_s=0.45,
            sigma_s_m=0.85,
            sigma_w_m=0.7,
            pz={"soft": 0.32, "armor": 0.05, "heavy": 0.02},
        ),
        "ppk": WeaponType(
            id="ppk",
            name="Przeciwpancerny pocisk kierowany",
            kind="direct",
            max_range_m=2600,
            lambda_s=0.06,
            sigma_s_m=0.25,
            sigma_w_m=0.25,
            pz={"soft": 0.08, "armor": 0.68, "heavy": 0.52},
        ),
        "armata": WeaponType(
            id="armata",
            name="Armata czołgowa 125 mm",
            kind="direct",
            max_range_m=2200,
            lambda_s=0.18,
            sigma_s_m=0.35,
            sigma_w_m=0.3,
            pz={"soft": 0.35, "armor": 0.72, "heavy": 0.6},
        ),
        "mozdzierz": WeaponType(
            id="mozdzierz",
            name="Moździerz 82 mm",
            kind="indirect",
            max_range_m=4000,
            lambda_s=0.25,
            sigma_s_m=1.6,
            sigma_w_m=1.4,
            pz={"soft": 0.4, "armor": 0.08, "heavy": 0.04},
        ),
    }


class Resource(BaseModel):
    """Zasób bieżący i normatywny (amunicja, MPS)."""

    model_config = ConfigDict(extra="forbid")

    current: float = Field(ge=0)
    norm: float = Field(ge=0)

    @model_validator(mode="after")
    def _norm_covers_current(self) -> Resource:
        if self.current > self.norm:
            raise ValueError("stan bieżący nie może przekraczać normatywnego")
        return self


class WeaponSlot(BaseModel):
    """Liczba środków walki danego typu i ich amunicja."""

    model_config = ConfigDict(extra="forbid")

    count: int = Field(ge=0)
    count_norm: int = Field(ge=0)
    ammo: int = Field(ge=0)
    ammo_norm: int = Field(ge=0)

    @model_validator(mode="after")
    def _counts_consistent(self) -> WeaponSlot:
        if self.count > self.count_norm:
            raise ValueError("liczba bieżąca środków walki przekracza normatywną")
        if self.ammo > self.ammo_norm:
            raise ValueError("amunicja bieżąca przekracza normatywną")
        return self


class MapConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Środek domyślnej mapy 24x16 to 52.253497, 20.897119 (Warszawa-Bemowo).
    lat0: float = Field(default=52.23912446, ge=-85, le=85)
    lon0: float = Field(default=20.86190084, ge=-180, le=180)
    cell_size_m: float = Field(default=200, ge=50, le=2000)
    cols: int = Field(default=30, ge=1, le=120)
    rows: int = Field(default=20, ge=1, le=120)
    osm_zoom: int = Field(default=13, ge=3, le=19)


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: TaskType
    target_x: int = Field(ge=0)
    target_y: int = Field(ge=0)
    start_s: float = Field(default=0, ge=0)


class Unit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=80)
    side: Side
    echelon: Echelon = "pluton"
    affiliation: Affiliation = "piechota"
    target_class: TargetClass = "soft"
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    heading_deg: float = Field(default=0, ge=-360, le=720)
    width_m: float = Field(default=6.0, gt=0, le=100)
    height_m: float = Field(default=3.0, gt=0, le=100)
    weapons: dict[str, WeaponSlot]
    mps: Resource
    task: Task | None = None

    @field_validator("weapons")
    @classmethod
    def _weapons_complete(cls, value: dict[str, WeaponSlot]) -> dict[str, WeaponSlot]:
        missing = set(WEAPON_IDS) - set(value)
        extra = set(value) - set(WEAPON_IDS)
        if missing or extra:
            raise ValueError(
                f"niepełny zestaw środków walki; brakuje: {sorted(missing)}, nadmiar: {sorted(extra)}"
            )
        return value


class ModelParams(BaseModel):
    """Parametry modelu walki; edytowalne w pliku scenariusza."""

    model_config = ConfigDict(extra="forbid")

    seed: int = 42
    v0_kmh: float = Field(default=10, gt=0, le=120)
    v_max_kmh: float = Field(default=50, gt=0, le=160)
    v_min_kmh: float = Field(default=10, gt=0, le=160)
    mu_ref: float = Field(default=0.02, gt=0, le=10)
    r_ref_m: float = Field(default=1000, gt=0)
    pow_ref_m2: float = Field(default=12, gt=0)
    mps_per_km: float = Field(default=10, gt=0, le=1000)
    max_time_s: float = Field(default=7200, gt=0, le=86400 * 7)

    @model_validator(mode="after")
    def _speed_order(self) -> ModelParams:
        if not (self.v0_kmh <= self.v_max_kmh and self.v_min_kmh <= self.v_max_kmh):
            raise ValueError("prędkości muszą spełniać v0, v_min <= v_max")
        return self


class Scenario(BaseModel):
    """Kompletny, walidowany scenariusz działań bojowych."""

    model_config = ConfigDict(extra="forbid")

    version: Literal["1.0"] = "1.0"
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    map: MapConfig = Field(default_factory=MapConfig)
    terrain: list[Terrain]
    units: list[Unit] = Field(default_factory=list)
    weapons: dict[str, WeaponType] = Field(default_factory=default_weapon_catalog)
    model: ModelParams = Field(default_factory=ModelParams)

    @model_validator(mode="after")
    def _validate_scenario(self) -> Scenario:
        expected = self.map.cols * self.map.rows
        if len(self.terrain) != expected:
            raise ValueError(f"terrain: oczekiwano {expected} kwadratów, otrzymano {len(self.terrain)}")
        if set(self.weapons) != set(WEAPON_IDS):
            raise ValueError(f"katalog broni musi zawierać dokładnie: {sorted(WEAPON_IDS)}")
        ids = [unit.id for unit in self.units]
        if len(ids) != len(set(ids)):
            raise ValueError("identyfikatory jednostek muszą być unikalne")
        occupied: dict[tuple[int, int], str] = {}
        for unit in self.units:
            position = (unit.x, unit.y)
            if position in occupied:
                raise ValueError(
                    f"jednostka {unit.id}: kwadrat ({unit.x}, {unit.y}) jest już zajęty przez {occupied[position]}"
                )
            occupied[position] = unit.id
            if not (0 <= unit.x < self.map.cols and 0 <= unit.y < self.map.rows):
                raise ValueError(f"jednostka {unit.id}: położenie poza siatką")
            if self.terrain[unit.y * self.map.cols + unit.x] == "water":
                raise ValueError(f"jednostka {unit.id}: nie można rozmieścić w wodzie")
            if unit.task is not None:
                tx, ty = unit.task.target_x, unit.task.target_y
                if not (0 <= tx < self.map.cols and 0 <= ty < self.map.rows):
                    raise ValueError(f"jednostka {unit.id}: cel zadania poza siatką")
                if self.terrain[ty * self.map.cols + tx] == "water":
                    raise ValueError(f"jednostka {unit.id}: cel zadania w wodzie")
            for weapon_id, slot in unit.weapons.items():
                if slot.count > 0 and slot.ammo > 0 and weapon_id not in self.weapons:
                    raise ValueError(f"jednostka {unit.id}: nieznany środek walki {weapon_id}")
        return self

    def cell(self, x: int, y: int) -> Terrain:
        return self.terrain[y * self.map.cols + x]


def weapon_slots(preset: dict[str, tuple[int, int, int, int]]) -> dict[str, WeaponSlot]:
    """Buduje sloty broni z krotek (count, count_norm, ammo, ammo_norm)."""

    return {
        weapon_id: WeaponSlot(count=c, count_norm=cn, ammo=a, ammo_norm=an)
        for weapon_id, (c, cn, a, an) in preset.items()
    }


UNIT_PRESETS: dict[str, dict[str, object]] = {
    "piechota": {
        "target_class": "soft",
        "width_m": 12.0,
        "height_m": 6.0,
        "weapons": weapon_slots(
            {
                "km": (9, 9, 900, 900),
                "ag": (2, 2, 200, 200),
                "ppk": (2, 2, 8, 8),
                "armata": (0, 0, 0, 0),
                "mozdzierz": (0, 0, 0, 0),
            }
        ),
        "mps": Resource(current=60, norm=80),
    },
    "zmechanizowane": {
        "target_class": "armor",
        "width_m": 7.0,
        "height_m": 3.2,
        "weapons": weapon_slots(
            {
                "km": (3, 3, 600, 600),
                "ag": (1, 1, 100, 100),
                "ppk": (2, 2, 8, 8),
                "armata": (1, 1, 30, 40),
                "mozdzierz": (0, 0, 0, 0),
            }
        ),
        "mps": Resource(current=280, norm=350),
    },
    "czolgi": {
        "target_class": "heavy",
        "width_m": 7.0,
        "height_m": 3.5,
        "weapons": weapon_slots(
            {
                "km": (2, 2, 400, 400),
                "ag": (0, 0, 0, 0),
                "ppk": (0, 0, 0, 0),
                "armata": (1, 1, 40, 40),
                "mozdzierz": (0, 0, 0, 0),
            }
        ),
        "mps": Resource(current=360, norm=450),
    },
    "artyleria": {
        "target_class": "soft",
        "width_m": 14.0,
        "height_m": 6.0,
        "weapons": weapon_slots(
            {
                "km": (1, 1, 200, 200),
                "ag": (0, 0, 0, 0),
                "ppk": (0, 0, 0, 0),
                "armata": (0, 0, 0, 0),
                "mozdzierz": (6, 6, 120, 120),
            }
        ),
        "mps": Resource(current=220, norm=300),
    },
    "rozpoznanie": {
        "target_class": "soft",
        "width_m": 5.5,
        "height_m": 2.6,
        "weapons": weapon_slots(
            {
                "km": (2, 2, 300, 300),
                "ag": (0, 0, 0, 0),
                "ppk": (1, 1, 4, 4),
                "armata": (0, 0, 0, 0),
                "mozdzierz": (0, 0, 0, 0),
            }
        ),
        "mps": Resource(current=120, norm=160),
    },
}


def default_unit(unit_id: str, name: str, side: Side, affiliation: str, x: int, y: int) -> Unit:
    preset = UNIT_PRESETS[affiliation]
    return Unit(
        id=unit_id,
        name=name,
        side=side,
        affiliation=affiliation,  # type: ignore[arg-type]
        target_class=cast(TargetClass, preset["target_class"]),
        width_m=cast(float, preset["width_m"]),
        height_m=cast(float, preset["height_m"]),
        x=x,
        y=y,
        weapons={
            wid: WeaponSlot(**slot.model_dump())
            for wid, slot in cast(dict[str, WeaponSlot], preset["weapons"]).items()
        },
        mps=Resource(**cast(Resource, preset["mps"]).model_dump()),
    )


def empty_scenario(cols: int = 24, rows: int = 16) -> Scenario:
    return Scenario(
        name="Nowy scenariusz",
        description="",
        map=MapConfig(cols=cols, rows=rows),
        terrain=["open"] * (cols * rows),
        units=[],
    )
