# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

delegated: Python 3.11+ (FastAPI + uvicorn) as the single source of domain logic, vanilla JS + Leaflet + SVG on the client. Python-first is a hard project requirement; Leaflet gives OSM, pan/zoom, layers and hit-testing without a frontend build step. Ruff, mypy, pytest, hypothesis and Playwright are the quality gates.

## Users

Primary: instructor/analyst running a tactical training scenario on a desktop workstation, alone or in a classroom, with a map projected or on a second screen. Secondary: student of military modeling who must inspect how terrain, movement and the detection-engagement cycle change outcomes. The user knows APP-6A and Polish tactical vocabulary; the tool must not teach them the basics.

Assumption (autonomous build, no interview): single-user, local, desktop browser at 1280 px or wider; no accounts, no server deployment, no classified data.

## Product Purpose

Edit a complete combat scenario on an OpenStreetMap base, run a reproducible discrete-event simulation of movement and destruction, and read the result on the map and in an event log. Success means a user can build, save, reload and simulate a scenario without leaving the GUI, and every number shown traces to a documented formula or parameter.

## Positioning

A source-faithful implementation of the Rulka combat model coupled to an editable square-grid terrain and APP-6A map: the same scenario file drives the picture, the route planning and the stochastic engagement process, with a seed that reproduces the run exactly.

## Operating Context

Desktop browser, Polish military terminology, 200 m grid cells over real terrain, map-first workflow, frequent save/load during scenario design. Network may be absent: the OSM layer must degrade to a stable local fallback without breaking the task.

## Capabilities and Constraints

- 10 requirements from `Zadanie projektowe-new.pdf`: scenario editing (structure, equipment, position, tasks), GUI editing, JSON/XML save/load, combat simulation, visualization, OSM layers, APP-6A units, tactical graphics, mouse-driven task definition, passability grid.
- Terrain: square grid, side `d` configurable (default 200 m), cells open/forest/water; forest blocks LOS and caps speed at `0.25 * v0`; water blocks movement.
- Units: side, echelon, affiliation, name, five heterogeneous weapon types with current/normative counts and ammunition, MPS current/normative, position, heading, speed, task.
- Movement: A* over passable cells with time cost; speed from the lecture formula, arithmetic mean across the two cells of a step; MPS consumed per kilometre; no MPS blocks movement.
- Destruction: detection time exponential with `mu(j,r)`, hit probability from a 2D independent normal over the target rectangle, kill probability `pz(i,j)`, firing intensity `lambda(i)` split evenly across detected targets, ammunition consumed; any movement resets every destruction process; a single seed reproduces the event sequence.
- Scenario files: JSON and XML, strict validation with readable Polish errors, lossless round-trip, at least two ready scenarios in both formats.
- GUI: map at least 75% of the viewport, five independently toggleable layers with opacity, pointer mode always visible, literal Polish labels, every empty/error/locked state has an exit.
- Out of scope: logistics replenishment, medical evacuation, multi-user sessions, real classified terrain data, Lanchester aggregate solvers.

## Brand Commitments

No logo, no marketing voice. The visible identity is a serious engineering instrument: restrained dark chrome around a bright map, amber reserved for the primary action and current mode, blue/red only for own/enemy. Absolute ban on AI slop: no gradients, no decorative KPI cards, no filler copy, no emoji icons, no section numbering.

## Evidence on Hand

Source material in the repository root: `Zadanie projektowe-new.pdf`, `model_walki-projekt_2026.pdf`, `Wykład 1. Procesy podstawowe V2.pptx`, `Wykład 2. Stochastyczne modele walki_v1.ppt`, `Wykład 3. Determinystyczne modele walki_v1.ppt`. Extracted facts and every default parameter are recorded in `docs/DOMAIN_SPEC.md`. No operational data, no real unit names, no claims of doctrinal validity.

## Product Principles

1. The map is the workspace; panels earn their pixels.
2. Every displayed value is inspectable and traceable to the domain spec.
3. The simulation is reproducible: seed in, identical event log out.
4. Failure is a state, not a dead end: no route, no ammo, no MPS, bad file each name a recovery.
5. Native APP-6A and Polish military terms over invented vocabulary.

## Accessibility & Inclusion

Keyboard focus visible on every control; contrast at least 4.5:1 for text; no colour-only status (side also carries a label and frame shape); motion limited to state change and suppressible via the simulation pause; controls reachable without a mouse where the task allows it (the map itself is pointer-first by requirement).
