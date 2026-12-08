"""Warstwa aplikacyjna: REST, WebSocket symulacji, kafle OSM i pliki statyczne."""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError

from tactical_sim import __version__
from tactical_sim.engine import Simulation
from tactical_sim.models import (
    AFFILIATION_LABELS,
    ECHELON_LABELS,
    SIDE_LABELS,
    TASK_LABELS,
    Resource,
    Scenario,
    Task,
    Unit,
    WeaponSlot,
    default_unit,
    default_weapon_catalog,
    empty_scenario,
)
from tactical_sim.scenario_io import (
    ScenarioFormatError,
    example_pairs,
    load_example,
    scenario_from_json,
    scenario_from_xml,
    scenario_to_json,
    scenario_to_xml,
)
from tactical_sim.terrain import Grid

STATIC_DIR = Path(__file__).parent / "static"
TILE_CACHE = Path.home() / ".cache" / "tactical-sim" / "tiles"
OFFLINE = os.environ.get("TACTICAL_TILES", "").lower() == "offline"
OSM_AVAILABLE: bool | None = None
SAFE_NAME = re.compile(r"[^a-zA-Z0-9_-]+")


class ScenarioMeta(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)


class TerrainChange(BaseModel):
    x: int
    y: int
    cell: Literal["open", "forest", "water"]


class TerrainPatch(BaseModel):
    changes: list[TerrainChange] = Field(min_length=1, max_length=500)


class UnitCreate(BaseModel):
    side: Literal["own", "enemy"]
    affiliation: Literal["piechota", "zmechanizowane", "czolgi", "artyleria", "rozpoznanie"] = "piechota"
    echelon: Literal["druzyna", "pluton", "kompania", "batalion", "brygada"] = "pluton"
    name: str | None = Field(default=None, max_length=80)
    x: int | None = None
    y: int | None = None


class UnitPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    side: Literal["own", "enemy"] | None = None
    affiliation: Literal["piechota", "zmechanizowane", "czolgi", "artyleria", "rozpoznanie"] | None = None
    echelon: Literal["druzyna", "pluton", "kompania", "batalion", "brygada"] | None = None
    x: int | None = None
    y: int | None = None
    heading_deg: float | None = None
    weapons: dict[str, WeaponSlot] | None = None
    mps: Resource | None = None
    task: Task | None = None


class ImportPayload(BaseModel):
    format: Literal["json", "xml"]
    content: str = Field(min_length=1)


def validation_detail(exc: ValidationError) -> str:
    parts = []
    for error in exc.errors()[:8]:
        location = ".".join(str(item) for item in error["loc"])
        parts.append(f"{location}: {error['msg']}")
    return "Niepoprawny scenariusz — " + "; ".join(parts)


class AppContext:
    def __init__(self, scenario: Scenario | None = None) -> None:
        self.scenario = scenario or empty_scenario()
        self.hub = Hub(self)


class Hub:
    """Jedna symulacja, wielu klientów WebSocket, sterowanie w czasie rzeczywistym."""

    def __init__(self, ctx: AppContext) -> None:
        self.ctx = ctx
        self.sim = Simulation(ctx.scenario)
        self.clients: set[WebSocket] = set()
        self.task: asyncio.Task[None] | None = None
        self.speed = 1.0

    async def broadcast(self, payload: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for client in list(self.clients):
            try:
                await client.send_json(payload)
            except Exception:
                dead.append(client)
        for client in dead:
            self.clients.discard(client)

    async def send_state(self) -> None:
        await self.broadcast({"type": "state", "state": self.sim.snapshot(), "speed": self.speed})

    async def stop(self) -> None:
        if self.task is not None and not self.task.done():
            self.task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self.task
        self.task = None

    async def reset(self) -> None:
        await self.stop()
        self.sim = Simulation(self.ctx.scenario)
        await self.send_state()

    async def start(self) -> None:
        if self.sim.finished:
            self.sim = Simulation(self.ctx.scenario)
        if self.task is not None and not self.task.done():
            return
        self.task = asyncio.create_task(self._loop())

    async def step(self) -> None:
        await self.stop()
        if self.sim.finished:
            await self.send_state()
            return
        event = self.sim.step()
        await self.broadcast(
            {
                "type": "tick",
                "state": self.sim.snapshot(),
                "event": event.as_dict(),
                "playing": False,
            }
        )

    async def _loop(self) -> None:
        try:
            while not self.sim.finished:
                before = self.sim.now
                event = self.sim.step()
                elapsed = max(0.0, self.sim.now - before)
                await self.broadcast(
                    {
                        "type": "tick",
                        "state": self.sim.snapshot(),
                        "event": event.as_dict(),
                        "playing": not self.sim.finished,
                    }
                )
                if self.sim.finished:
                    break
                delay = min(0.6, max(0.008, elapsed / (10.0 * self.speed)))
                await asyncio.sleep(delay)
        except asyncio.CancelledError:
            raise
        finally:
            self.task = None
            await self.broadcast({"type": "state", "state": self.sim.snapshot(), "speed": self.speed})

    async def handle(self, message: dict[str, Any]) -> None:
        action = message.get("action")
        if action == "start":
            await self.start()
        elif action == "pause":
            await self.stop()
            await self.send_state()
        elif action == "step":
            await self.step()
        elif action == "reset":
            await self.reset()
        elif action == "speed":
            value = float(message.get("value", 1))
            self.speed = min(50.0, max(0.25, value))
            await self.broadcast({"type": "speed", "speed": self.speed})
        else:
            await self.broadcast({"type": "error", "message": f"Nieznana akcja: {action}"})


def _fetch_tile(z: int, x: int, y: int) -> bytes | None:
    global OSM_AVAILABLE
    if OFFLINE or OSM_AVAILABLE is False:
        return None
    TILE_CACHE.mkdir(parents=True, exist_ok=True)
    cache_file = TILE_CACHE / f"{z}_{x}_{y}.png"
    if cache_file.exists():
        return cache_file.read_bytes()
    url = f"https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    request = urllib.request.Request(url, headers={"User-Agent": "tactical-sim/0.1 (educational project)"})
    try:
        with urllib.request.urlopen(request, timeout=2) as response:
            data = response.read()
        cache_file.write_bytes(data)
        OSM_AVAILABLE = True
        return data
    except (urllib.error.URLError, TimeoutError, OSError):
        OSM_AVAILABLE = False
        return None


def _offline_tile(z: int, x: int, y: int) -> bytes:
    digest = hashlib.sha256(f"{z}/{x}/{y}".encode()).hexdigest()
    shift = int(digest[:2], 16)
    curve = 20 + shift % 24
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<rect width="256" height="256" fill="#E8E3D8"/>
<g fill="none" stroke="#D3CCBD" stroke-width="1">
<path d="M-10 {curve} C 50 {curve - 14}, 110 {curve + 26}, 266 {curve - 8}"/>
<path d="M-10 {curve + 34} C 60 {curve + 16}, 120 {curve + 54}, 266 {curve + 22}"/>
<path d="M-10 {curve + 70} C 70 {curve + 48}, 150 {curve + 92}, 266 {curve + 58}"/>
<path d="M-10 {curve + 108} C 60 {curve + 86}, 130 {curve + 128}, 266 {curve + 96}"/>
<path d="M-10 {curve + 150} C 80 {curve + 124}, 150 {curve + 170}, 266 {curve + 136}"/>
</g>
<g stroke="#DCD6C9" stroke-width="1" opacity="0.65">
<path d="M0 64H256M0 128H256M0 192H256M64 0V256M128 0V256M192 0V256"/>
</g>
<g fill="#D9D2C3">
<circle cx="{32 + shift % 192}" cy="{32 + (shift * 3) % 192}" r="1.4"/>
<circle cx="{96 + shift % 128}" cy="{80 + (shift * 5) % 128}" r="1.1"/>
<circle cx="{24 + (shift * 7) % 208}" cy="{176 + (shift * 2) % 64}" r="1.2"/>
</g>
</svg>"""
    return svg.encode("utf-8")


def _scenario_filename(scenario: Scenario, fmt: str) -> str:
    stem = SAFE_NAME.sub("-", scenario.name).strip("-") or "scenariusz"
    return f"{stem}.{fmt}"


def create_app(scenario: Scenario | None = None) -> FastAPI:
    app = FastAPI(title="Symulacja taktyczna", version=__version__)
    ctx = AppContext(scenario)
    app.state.ctx = ctx

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/api/config")
    async def runtime_config() -> dict[str, bool]:
        return {"offline": OFFLINE}

    @app.get("/api/scenario")
    async def get_scenario() -> dict[str, Any]:
        return ctx.scenario.model_dump(mode="json")

    @app.get("/api/catalog")
    async def catalog() -> dict[str, Any]:
        return {
            "weapons": {wid: weapon.model_dump() for wid, weapon in default_weapon_catalog().items()},
            "terrain": ["open", "forest", "water"],
            "tasks": TASK_LABELS,
            "sides": SIDE_LABELS,
            "affiliations": AFFILIATION_LABELS,
            "echelons": ECHELON_LABELS,
        }

    @app.patch("/api/scenario")
    async def patch_scenario(meta: ScenarioMeta) -> dict[str, Any]:
        data = ctx.scenario.model_dump()
        for key, value in meta.model_dump(exclude_unset=True).items():
            data[key] = value
        try:
            candidate = Scenario.model_validate(data)
        except ValidationError as exc:
            raise HTTPException(status_code=400, detail=validation_detail(exc)) from exc
        ctx.scenario = candidate
        await ctx.hub.reset()
        return ctx.scenario.model_dump(mode="json")

    @app.put("/api/scenario")
    async def put_scenario(candidate: Scenario) -> dict[str, Any]:
        ctx.scenario = candidate
        await ctx.hub.reset()
        return ctx.scenario.model_dump(mode="json")

    @app.post("/api/scenario/new")
    async def new_scenario() -> dict[str, Any]:
        ctx.scenario = empty_scenario()
        await ctx.hub.reset()
        return ctx.scenario.model_dump(mode="json")

    @app.patch("/api/terrain")
    async def patch_terrain(patch: TerrainPatch) -> dict[str, Any]:
        scenario = ctx.scenario
        terrain = list(scenario.terrain)
        for change in patch.changes:
            if not (0 <= change.x < scenario.map.cols and 0 <= change.y < scenario.map.rows):
                raise HTTPException(status_code=400, detail=f"Kwadrat ({change.x}, {change.y}) poza siatką")
            terrain[change.y * scenario.map.cols + change.x] = change.cell
        data = scenario.model_dump()
        data["terrain"] = terrain
        try:
            candidate = Scenario.model_validate(data)
        except ValidationError as exc:
            raise HTTPException(status_code=400, detail=validation_detail(exc)) from exc
        ctx.scenario = candidate
        await ctx.hub.reset()
        return ctx.scenario.model_dump(mode="json")

    @app.post("/api/units")
    async def add_unit(payload: UnitCreate) -> dict[str, Any]:
        scenario = ctx.scenario
        x, y = payload.x, payload.y
        if x is None or y is None:
            occupied = {(unit.x, unit.y) for unit in scenario.units}
            free = [
                (cx, cy)
                for cy in range(scenario.map.rows)
                for cx in range(scenario.map.cols)
                if scenario.cell(cx, cy) != "water" and (cx, cy) not in occupied
            ]
            if not free:
                raise HTTPException(
                    status_code=400, detail="Brak wolnych kwadratów do rozmieszczenia jednostki"
                )
            x, y = free[0]
        if not (0 <= x < scenario.map.cols and 0 <= y < scenario.map.rows):
            raise HTTPException(status_code=400, detail="Położenie jednostki poza siatką")
        if scenario.cell(x, y) == "water":
            raise HTTPException(status_code=400, detail="Nie można rozmieścić jednostki w wodzie")
        if any(item.x == x and item.y == y for item in scenario.units):
            raise HTTPException(status_code=400, detail="Ten kwadrat jest już zajęty przez inną jednostkę")
        index = len(scenario.units) + 1
        existing_ids = {item.id for item in scenario.units}
        while f"u{index + 1000}" in existing_ids:
            index += 1
        name = payload.name or f"Jednostka {index}"
        unit = default_unit(f"u{index + 1000}", name, payload.side, payload.affiliation, x, y)
        unit.echelon = payload.echelon
        data = scenario.model_dump()
        data["units"] = [*scenario.units, unit]
        candidate = _validated(data)
        ctx.scenario = candidate
        await ctx.hub.reset()
        return {"scenario": ctx.scenario.model_dump(mode="json"), "unit": unit.model_dump(mode="json")}

    @app.patch("/api/units/{unit_id}")
    async def patch_unit(unit_id: str, patch: UnitPatch) -> dict[str, Any]:
        scenario = ctx.scenario
        unit = next((item for item in scenario.units if item.id == unit_id), None)
        if unit is None:
            raise HTTPException(status_code=404, detail=f"Nie znaleziono jednostki {unit_id}")
        data = unit.model_dump()
        for key in ("name", "side", "affiliation", "echelon", "x", "y", "heading_deg", "weapons", "mps"):
            if key in patch.model_fields_set:
                value = getattr(patch, key)
                data[key] = value.model_dump() if hasattr(value, "model_dump") else value
        if "weapons" in patch.model_fields_set and patch.weapons is not None:
            data["weapons"] = {wid: slot.model_dump() for wid, slot in patch.weapons.items()}
        if "mps" in patch.model_fields_set and patch.mps is not None:
            data["mps"] = patch.mps.model_dump()
        if "task" in patch.model_fields_set:
            data["task"] = patch.task.model_dump() if patch.task is not None else None
        try:
            updated = Unit.model_validate(data)
        except ValidationError as exc:
            raise HTTPException(status_code=400, detail=validation_detail(exc)) from exc
        units = [updated if item.id == unit_id else item for item in scenario.units]
        candidate = _validated({**scenario.model_dump(), "units": units})
        ctx.scenario = candidate
        await ctx.hub.reset()
        return {"scenario": ctx.scenario.model_dump(mode="json"), "unit": updated.model_dump(mode="json")}

    @app.delete("/api/units/{unit_id}")
    async def delete_unit(unit_id: str) -> dict[str, Any]:
        scenario = ctx.scenario
        units = [unit for unit in scenario.units if unit.id != unit_id]
        if len(units) == len(scenario.units):
            raise HTTPException(status_code=404, detail=f"Nie znaleziono jednostki {unit_id}")
        ctx.scenario = _validated({**scenario.model_dump(), "units": units})
        await ctx.hub.reset()
        return ctx.scenario.model_dump(mode="json")

    @app.get("/api/routes")
    async def routes() -> dict[str, list[list[int]] | None]:
        grid = Grid.from_scenario(ctx.scenario)
        result: dict[str, list[list[int]] | None] = {}
        for unit in ctx.scenario.units:
            if unit.task is None:
                continue
            route = grid.a_star((unit.x, unit.y), (unit.task.target_x, unit.task.target_y))
            result[unit.id] = [list(cell) for cell in route] if route else None
        return result

    @app.get("/api/scenario/export")
    async def export_scenario(format: Literal["json", "xml"] = "json") -> Response:
        if format == "json":
            content = scenario_to_json(ctx.scenario)
            media = "application/json; charset=utf-8"
        else:
            content = scenario_to_xml(ctx.scenario)
            media = "application/xml; charset=utf-8"
        filename = _scenario_filename(ctx.scenario, format)
        return Response(
            content=content.encode("utf-8"),
            media_type=media,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.post("/api/scenario/import")
    async def import_scenario(payload: ImportPayload) -> dict[str, Any]:
        try:
            candidate = (
                scenario_from_json(payload.content)
                if payload.format == "json"
                else scenario_from_xml(payload.content)
            )
        except ScenarioFormatError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        ctx.scenario = candidate
        await ctx.hub.reset()
        return ctx.scenario.model_dump(mode="json")

    @app.get("/api/examples")
    async def examples() -> list[dict[str, Any]]:
        return example_pairs()

    @app.post("/api/examples/{example_id}")
    async def use_example(example_id: str, format: Literal["json", "xml"] = "json") -> dict[str, Any]:
        try:
            candidate = load_example(example_id, format)
        except ScenarioFormatError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        ctx.scenario = candidate
        await ctx.hub.reset()
        return ctx.scenario.model_dump(mode="json")

    @app.get("/api/tiles/{z}/{x}/{y}")
    async def tile(z: int, x: int, y: int) -> Response:
        if z < 0 or z > 19 or x < 0 or y < 0 or x >= 2**z or y >= 2**z:
            raise HTTPException(status_code=404, detail="Kafel poza zakresem")
        data = await asyncio.to_thread(_fetch_tile, z, x, y) if not OFFLINE else None
        if data is not None:
            return Response(content=data, media_type="image/png", headers={"X-Tile-Source": "osm"})
        svg = _offline_tile(z, x, y)
        return Response(
            content=svg,
            media_type="image/svg+xml",
            headers={"X-Tile-Source": "offline", "Cache-Control": "public, max-age=86400"},
        )

    @app.websocket("/ws/sim")
    async def simulation_socket(websocket: WebSocket) -> None:
        await websocket.accept()
        ctx.hub.clients.add(websocket)
        try:
            await websocket.send_json(
                {"type": "init", "state": ctx.hub.sim.snapshot(), "speed": ctx.hub.speed}
            )
            while True:
                message = await websocket.receive_json()
                if isinstance(message, dict):
                    await ctx.hub.handle(message)
        except WebSocketDisconnect:
            pass
        except Exception:
            pass
        finally:
            ctx.hub.clients.discard(websocket)

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/favicon.svg")
    async def favicon() -> FileResponse:
        return FileResponse(STATIC_DIR / "favicon.svg")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app


def _validated(data: dict[str, Any]) -> Scenario:
    try:
        return Scenario.model_validate(data)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=validation_detail(exc)) from exc


app = create_app()


__all__ = ["AppContext", "Hub", "create_app", "app", "validation_detail"]
