/* Symulacja taktyczna — warstwa mapowa i sterowanie. */
(function () {
	"use strict";

	var COLORS = {
		own: "#4C8FD6",
		enemy: "#C25B5B",
		accent: "#FFB86B",
		danger: "#FF6B6B",
		muted: "#9A9AA6",
	};
	var TERRAIN = {
		open: { fill: "#F3F0E7", fillOpacity: 0.06, color: "rgba(30,32,38,.30)" },
		forest: { fill: "#3E6B4A", fillOpacity: 0.52, color: "rgba(24,44,30,.55)" },
		water: { fill: "#2F6F8F", fillOpacity: 0.55, color: "rgba(20,48,64,.55)" },
	};
	var TASK_NAMES = {
		attack: "Natarcie",
		defense: "Obrona",
		march: "Marsz",
		assembly: "Rozmieszczenie",
	};
	var SIDE_NAMES = { own: "Własne", enemy: "Przeciwnik" };
	var MODE_HINTS = {
		select:
			"Tryb: Wybór — kliknij jednostkę, przeciągnij ją lub wybierz kwadrat",
		forest: "Tryb: Malowanie lasu — kliknij lub przeciągnij po siatce",
		water: "Tryb: Malowanie wody — kliknij lub przeciągnij po siatce",
		open: "Tryb: Teren otwarty — kliknij lub przeciągnij po siatce",
		"add-own": "Tryb: Wstawianie jednostki własnej — kliknij kwadrat",
		"add-enemy": "Tryb: Wstawianie jednostki przeciwnika — kliknij kwadrat",
		"task-attack": "Tryb: Natarcie — kliknij kwadrat celu",
		"task-defense": "Tryb: Obrona — kliknij kwadrat rejonu obrony",
		"task-march": "Tryb: Marsz — kliknij kwadrat celu",
		"task-assembly": "Tryb: Rozmieszczenie — kliknij kwadrat rejonu",
	};
	var PAINT_MODES = ["forest", "water", "open"];
	var ALL_MODES = [
		"select",
		"forest",
		"water",
		"open",
		"add-own",
		"add-enemy",
		"task-attack",
		"task-defense",
		"task-march",
		"task-assembly",
	];

	var state = {
		scenario: null,
		catalog: null,
		selectedUnitId: null,
		mode: "select",
		sim: null,
		playing: false,
		lastSeq: 0,
		speed: 20,
		ws: null,
		wsReady: false,
		offline: true,
		tileFallback: false,
		painting: false,
		paintChanges: null,
		renderToken: 0,
		layers: {
			osm: { visible: true, opacity: 1 },
			grid: { visible: true, opacity: 0.85 },
			units: { visible: true, opacity: 1 },
			tasks: { visible: true, opacity: 1 },
			events: { visible: true, opacity: 1 },
		},
	};

	var map;
	var tileLayer;
	var layerGroups = {};
	var markers = {};
	var cellRects = {};
	var unitInputs = {};
	var toastTimer = null;
	var newArmed = false;
	var deleteArmed = false;

	function $(selector) {
		return document.querySelector(selector);
	}
	function $$(selector) {
		return Array.prototype.slice.call(document.querySelectorAll(selector));
	}
	function escapeHtml(value) {
		return String(value).replace(/[&<>"']/g, function (ch) {
			return {
				"&": "&amp;",
				"<": "&lt;",
				">": "&gt;",
				'"': "&quot;",
				"'": "&#39;",
			}[ch];
		});
	}
	function clamp(value, min, max) {
		return Math.max(min, Math.min(max, value));
	}
	function formatTime(seconds) {
		var total = Math.max(0, Math.floor(Number(seconds) || 0));
		var h = Math.floor(total / 3600);
		var m = Math.floor((total % 3600) / 60);
		var s = total % 60;
		return (
			String(h).padStart(2, "0") +
			":" +
			String(m).padStart(2, "0") +
			":" +
			String(s).padStart(2, "0")
		);
	}
	function simUnitById(id) {
		if (!state.sim || !state.sim.units) return null;
		for (var i = 0; i < state.sim.units.length; i++) {
			if (state.sim.units[i].id === id) return state.sim.units[i];
		}
		return null;
	}
	function selectedUnit() {
		if (!state.scenario || !state.selectedUnitId) return null;
		for (var i = 0; i < state.scenario.units.length; i++) {
			if (state.scenario.units[i].id === state.selectedUnitId)
				return state.scenario.units[i];
		}
		return null;
	}
	function sideColor(unit) {
		return unit.side === "own" ? COLORS.own : COLORS.enemy;
	}

	function toast(message, kind) {
		var node = $("#toast");
		$("#toastText").textContent = message;
		node.hidden = false;
		node.className = "toast" + (kind === "success" ? " success" : "");
		if (toastTimer) window.clearTimeout(toastTimer);
		toastTimer = window.setTimeout(function () {
			node.hidden = true;
		}, 6000);
	}

	function api(path, options) {
		var opts = options || {};
		opts.headers = Object.assign(
			{ "Content-Type": "application/json" },
			opts.headers || {},
		);
		return fetch(path, opts).then(function (response) {
			if (!response.ok) {
				return response
					.json()
					.catch(function () {
						return {};
					})
					.then(function (body) {
						var detail =
							body && body.detail ? body.detail : "HTTP " + response.status;
						throw new Error(
							typeof detail === "string" ? detail : JSON.stringify(detail),
						);
					});
			}
			if (response.status === 204) return null;
			return response.json();
		});
	}

	/* ---------- mapa ---------- */
	function initMap() {
		map = L.map("map", {
			zoomControl: false,
			attributionControl: true,
			minZoom: 3,
			maxZoom: 19,
			zoomSnap: 0.25,
			wheelPxPerZoomLevel: 90,
		}).setView([52.253497, 20.897119], 13);
		map.attributionControl.setPrefix(false);
		L.control.zoom({ position: "bottomright" }).addTo(map);
		L.control
			.scale({ position: "bottomright", imperial: false, maxWidth: 130 })
			.addTo(map);

		map.createPane("gridPane");
		map.getPane("gridPane").style.zIndex = 350;
		map.createPane("tasksPane");
		map.getPane("tasksPane").style.zIndex = 420;
		map.getPane("tasksPane").style.pointerEvents = "none";
		map.createPane("unitsPane");
		map.getPane("unitsPane").style.zIndex = 620;
		map.createPane("eventsPane");
		map.getPane("eventsPane").style.zIndex = 640;
		map.getPane("eventsPane").style.pointerEvents = "none";

		var tileUrl = state.offline
			? "/api/tiles/{z}/{x}/{y}"
			: "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
		tileLayer = L.tileLayer(tileUrl, {
			minZoom: 3,
			maxZoom: 19,
			attribution:
				'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
		});
		if (!state.offline) tileLayer.on("tileerror", switchToFallbackTiles);
		tileLayer.addTo(map);

		layerGroups.grid = L.layerGroup().addTo(map);
		layerGroups.tasks = L.layerGroup().addTo(map);
		layerGroups.units = L.layerGroup().addTo(map);
		layerGroups.events = L.layerGroup().addTo(map);

		map.on("click", function () {
			if (state.mode === "select") selectUnit(null);
		});
		map.on("mousemove", function (event) {
			updateMapCoords(event.latlng);
		});
		document.addEventListener("mouseup", function () {
			endPaint();
		});
		window.addEventListener("blur", function () {
			endPaint();
		});

		window.__tactical = {
			map: map,
			state: state,
			cellCenter: cellCenter,
			cellScreenPoint: cellScreenPoint,
			latLngToCell: latLngToCell,
			api: api,
		};
	}

	function switchToFallbackTiles() {
		if (state.tileFallback || state.offline) return;
		state.tileFallback = true;
		var visible = state.layers.osm.visible;
		if (visible) map.removeLayer(tileLayer);
		tileLayer = L.tileLayer("/api/tiles/{z}/{x}/{y}", {
			minZoom: 3,
			maxZoom: 19,
			attribution:
				'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
		});
		if (visible) tileLayer.addTo(map);
		tileLayer.setOpacity(state.layers.osm.opacity);
	}

	function mapDx() {
		var lat0 = state.scenario.map.lat0;
		return (
			state.scenario.map.cell_size_m /
			(111320 * Math.cos((lat0 * Math.PI) / 180))
		);
	}
	function mapDy() {
		return state.scenario.map.cell_size_m / 111320;
	}
	function cellCenter(x, y) {
		var lat0 = state.scenario.map.lat0;
		var lon0 = state.scenario.map.lon0;
		return [lat0 + (y + 0.5) * mapDy(), lon0 + (x + 0.5) * mapDx()];
	}
	function cellBounds(x, y) {
		var lat0 = state.scenario.map.lat0;
		var lon0 = state.scenario.map.lon0;
		return L.latLngBounds(
			[lat0 + y * mapDy(), lon0 + x * mapDx()],
			[lat0 + (y + 1) * mapDy(), lon0 + (x + 1) * mapDx()],
		);
	}
	function latLngToCell(latlng) {
		var lat0 = state.scenario.map.lat0;
		var lon0 = state.scenario.map.lon0;
		var x = Math.floor((latlng.lng - lon0) / mapDx());
		var y = Math.floor((latlng.lat - lat0) / mapDy());
		return {
			x: clamp(x, 0, state.scenario.map.cols - 1),
			y: clamp(y, 0, state.scenario.map.rows - 1),
		};
	}
	function updateMapCoords(latlng) {
		if (!state.scenario || !latlng) return;
		var cell = latLngToCell(latlng);
		$("#mapCoords").textContent =
			latlng.lat.toFixed(4) +
			", " +
			latlng.lng.toFixed(4) +
			" · " +
			cell.x +
			", " +
			cell.y;
	}
	function cellScreenPoint(x, y) {
		var point = map.latLngToContainerPoint(cellCenter(x, y));
		var rect = map.getContainer().getBoundingClientRect();
		return { x: rect.left + point.x, y: rect.top + point.y };
	}
	function metersToLatLng(mx, my) {
		var lat0 = state.scenario.map.lat0;
		var lon0 = state.scenario.map.lon0;
		return [
			lat0 + my / 111320,
			lon0 + mx / (111320 * Math.cos((lat0 * Math.PI) / 180)),
		];
	}
	function fitScenario() {
		if (!state.scenario) return;
		var lat0 = state.scenario.map.lat0;
		var lon0 = state.scenario.map.lon0;
		var north = lat0 + state.scenario.map.rows * mapDy();
		var east = lon0 + state.scenario.map.cols * mapDx();
		var right = $("#inspector").hidden ? 90 : 350;
		map.fitBounds(L.latLngBounds([lat0, lon0], [north, east]), {
			paddingTopLeft: [86, 70],
			paddingBottomRight: [right, 88],
			animate: false,
		});
	}

	/* ---------- scenariusz i warstwy ---------- */
	function applyScenario(data, options) {
		var opts = options || {};
		state.scenario = data;
		if (
			state.selectedUnitId &&
			!data.units.some(function (u) {
				return u.id === state.selectedUnitId;
			})
		) {
			state.selectedUnitId = null;
		}
		$("#scenarioName").value = data.name || "";
		resetLocalSim();
		if (opts.grid !== false) renderGrid();
		renderUnits();
		renderTasks();
		updateEmptyState();
		if (state.selectedUnitId) fillInspector(true);
		else closeInspector();
		if (opts.fit) fitScenario();
		updateMapCoords(map.getCenter());
	}

	function resetLocalSim() {
		state.sim = null;
		state.lastSeq = 0;
		renderLog([]);
		setClock(0);
		setPlaying(false);
		updateSimStatus();
	}

	function renderGrid() {
		layerGroups.grid.clearLayers();
		cellRects = {};
		var cols = state.scenario.map.cols;
		var rows = state.scenario.map.rows;
		for (var y = 0; y < rows; y++) {
			for (var x = 0; x < cols; x++) {
				(function (cx, cy) {
					var terrain = state.scenario.terrain[cy * cols + cx];
					var rect = L.rectangle(cellBounds(cx, cy), {
						pane: "gridPane",
						interactive: true,
						bubblingMouseEvents: false,
						weight: 0.55,
						color: TERRAIN[terrain].color,
						fillColor: TERRAIN[terrain].fill,
						fillOpacity: TERRAIN[terrain].fillOpacity,
					});
					rect.on("add", function () {
						var el = rect.getElement();
						if (el) {
							el.dataset.cell = cx + "," + cy;
							el.dataset.terrain = terrain;
							el.classList.add("terrain-cell");
						}
					});
					rect.on("mousedown", function (event) {
						if (PAINT_MODES.indexOf(state.mode) === -1) return;
						L.DomEvent.stop(event.originalEvent);
						beginPaint(cx, cy);
					});
					rect.on("mouseover", function () {
						if (state.painting) paintTo(cx, cy);
					});
					rect.on("click", function (event) {
						if (PAINT_MODES.indexOf(state.mode) !== -1) return;
						L.DomEvent.stop(event.originalEvent);
						onCellClick(cx, cy);
					});
					rect.addTo(layerGroups.grid);
					cellRects[cx + "," + cy] = rect;
				})(x, y);
			}
		}
		applyOpacity("grid", state.layers.grid.opacity);
	}

	function setTerrainCell(x, y, terrain) {
		state.scenario.terrain[y * state.scenario.map.cols + x] = terrain;
		var rect = cellRects[x + "," + y];
		if (rect) {
			rect.setStyle({
				color: TERRAIN[terrain].color,
				fillColor: TERRAIN[terrain].fill,
				fillOpacity: TERRAIN[terrain].fillOpacity,
			});
			var el = rect.getElement();
			if (el) el.dataset.terrain = terrain;
		}
	}

	function beginPaint(x, y) {
		if (!state.layers.grid.visible) {
			toast("Włącz warstwę siatki, aby malować teren.", "error");
			return;
		}
		state.painting = true;
		state.paintChanges = {};
		if (map.dragging) map.dragging.disable();
		paintTo(x, y);
	}
	function paintTo(x, y) {
		if (!state.painting) return;
		var key = x + "," + y;
		if (state.paintChanges[key]) return;
		var terrain = state.mode;
		state.paintChanges[key] = { x: x, y: y, cell: terrain };
		setTerrainCell(x, y, terrain);
	}
	function endPaint() {
		if (!state.painting) return;
		state.painting = false;
		if (map.dragging) map.dragging.enable();
		var changes = state.paintChanges
			? Object.keys(state.paintChanges).map(function (key) {
					return state.paintChanges[key];
				})
			: [];
		state.paintChanges = null;
		if (!changes.length) return;
		api("/api/terrain", {
			method: "PATCH",
			body: JSON.stringify({ changes: changes }),
		})
			.then(function (scenario) {
				state.scenario = scenario;
				state.sim = null;
				resetLocalSim();
			})
			.catch(function (error) {
				toast(error.message, "error");
				refreshScenario();
			});
	}

	function renderUnits() {
		layerGroups.units.clearLayers();
		markers = {};
		if (!state.scenario) return;
		state.scenario.units.forEach(function (unit) {
			var simUnit = simUnitById(unit.id);
			var position = simUnit ? [simUnit.x, simUnit.y] : [unit.x, unit.y];
			var selected = state.selectedUnitId === unit.id;
			var destroyed = !!(simUnit && !simUnit.alive);
			var icon = L.divIcon({
				className:
					"unit-marker" +
					(selected ? " is-selected" : "") +
					(destroyed ? " is-destroyed" : ""),
				html:
					'<div class="sym-wrap">' +
					symbolSvg(unit, selected) +
					'<div class="sym-label">' +
					escapeHtml(unit.name) +
					"</div></div>",
				iconSize: [76, 56],
				iconAnchor: [38, 34],
			});
			var marker = L.marker(cellCenter(position[0], position[1]), {
				icon: icon,
				draggable: true,
				pane: "unitsPane",
				title: unit.name,
				riseOnHover: true,
			});
			marker.on("add", function () {
				var el = marker.getElement();
				if (el) {
					el.dataset.testid = "unit-marker";
					el.dataset.unitId = unit.id;
				}
			});
			marker.on("click", function (event) {
				L.DomEvent.stop(event.originalEvent);
				selectUnit(unit.id);
			});
			marker.on("dragstart", function () {
				if (state.mode !== "select") setMode("select");
			});
			marker.on("dragend", function () {
				var cell = latLngToCell(marker.getLatLng());
				var current = simUnitById(unit.id) || unit;
				if (cell.x === current.x && cell.y === current.y) {
					marker.setLatLng(cellCenter(unit.x, unit.y));
					return;
				}
				if (
					state.scenario.terrain[cell.y * state.scenario.map.cols + cell.x] ===
					"water"
				) {
					marker.setLatLng(cellCenter(current.x, current.y));
					toast("Nie można rozmieścić jednostki w wodzie.", "error");
					return;
				}
				patchUnit(unit.id, { x: cell.x, y: cell.y }, { keepSelection: true });
			});
			marker.addTo(layerGroups.units);
			markers[unit.id] = marker;
		});
		applyOpacity("units", state.layers.units.opacity);
	}

	function symbolSvg(unit, selected) {
		var color = sideColor(unit);
		var affiliation = unit.affiliation;
		var icon = "";
		if (affiliation === "piechota") {
			icon =
				'<path d="M19 20L37 31M37 20L19 31" stroke="' +
				color +
				'" stroke-width="2.2" fill="none"/>';
		} else if (affiliation === "czolgi") {
			icon =
				'<ellipse cx="28" cy="25.5" rx="13" ry="5.6" stroke="' +
				color +
				'" stroke-width="2" fill="none"/>';
		} else if (affiliation === "zmechanizowane") {
			icon =
				'<ellipse cx="28" cy="25.5" rx="13" ry="5.6" stroke="' +
				color +
				'" stroke-width="2" fill="none"/>' +
				'<path d="M21 22h14M21 29h14" stroke="' +
				color +
				'" stroke-width="1.1"/>';
		} else if (affiliation === "artyleria") {
			icon = '<circle cx="28" cy="25.5" r="4.2" fill="' + color + '"/>';
		} else {
			icon =
				'<path d="M17 30L39 20" stroke="' + color + '" stroke-width="2.2"/>';
		}
		var echelon = "";
		if (unit.echelon === "druzyna") {
			echelon = '<circle cx="28" cy="13" r="1.7" fill="' + color + '"/>';
		} else {
			var marks = {
				pluton: "I",
				kompania: "II",
				batalion: "III",
				brygada: "X",
			};
			echelon =
				'<text x="28" y="16" text-anchor="middle" fill="' +
				color +
				'" font-family="Segoe UI, sans-serif" font-size="8" font-weight="700">' +
				(marks[unit.echelon] || "") +
				"</text>";
		}
		var selectedFrame = selected
			? '<rect x="1" y="3" width="54" height="34" fill="none" stroke="' +
				COLORS.accent +
				'" stroke-width="1" stroke-dasharray="3 2"/>'
			: "";
		return (
			'<svg class="app6a" width="56" height="38" viewBox="0 0 56 38" aria-hidden="true">' +
			selectedFrame +
			'<rect x="4" y="5" width="48" height="30" fill="#F7F7F2" stroke="' +
			color +
			'" stroke-width="2"/>' +
			echelon +
			icon +
			"</svg>"
		);
	}

	function syncSimUnits() {
		if (!state.scenario || !state.sim) return;
		state.sim.units.forEach(function (simUnit) {
			var marker = markers[simUnit.id];
			if (!marker) return;
			marker.setLatLng(cellCenter(simUnit.x, simUnit.y));
			var el = marker.getElement();
			if (el) {
				el.classList.toggle("is-destroyed", !simUnit.alive);
				el.classList.toggle("is-selected", state.selectedUnitId === simUnit.id);
			}
		});
		if (state.selectedUnitId) fillInspector(false);
	}

	/* ---------- zadania i trasy ---------- */
	function renderTasks() {
		var token = ++state.renderToken;
		layerGroups.tasks.clearLayers();
		if (!state.scenario) return;
		api("/api/routes")
			.then(function (routes) {
				if (token !== state.renderToken) return;
				var cols = state.scenario.map.cols;
				state.scenario.units.forEach(function (unit) {
					if (!unit.task) return;
					var task = unit.task;
					var color = sideColor(unit);
					var start = cellCenter(unit.x, unit.y);
					var target = cellCenter(task.target_x, task.target_y);
					var route = routes[unit.id];
					if (route) {
						var points = route.map(function (cell) {
							return cellCenter(cell[0], cell[1]);
						});
						L.polyline(points, {
							pane: "tasksPane",
							color: color,
							weight: task.type === "attack" ? 3.4 : 2.4,
							opacity: 0.92,
							interactive: false,
							className: "task-graphic task-" + task.type,
							dashArray:
								task.type === "march"
									? "8 6"
									: task.type === "attack"
										? null
										: "4 5",
						}).addTo(layerGroups.tasks);
						if (task.type === "attack" && points.length > 1) {
							var a = points[points.length - 2];
							var b = points[points.length - 1];
							var angle =
								(Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI + 90;
							var arrow = L.divIcon({
								className: "task-arrow task-graphic task-attack",
								html:
									'<svg viewBox="0 0 22 22" style="transform:rotate(' +
									angle +
									'deg)"><path d="M4 19L11 3L18 19L11 15Z" fill="' +
									color +
									'" stroke="#121216" stroke-width="1"/></svg>',
								iconSize: [22, 22],
								iconAnchor: [11, 11],
							});
							L.marker(target, {
								icon: arrow,
								pane: "tasksPane",
								interactive: false,
							}).addTo(layerGroups.tasks);
						}
					} else {
						L.polyline([start, target], {
							pane: "tasksPane",
							color: COLORS.accent,
							weight: 2,
							opacity: 0.9,
							interactive: false,
							className: "task-graphic task-missing-route",
							dashArray: "3 7",
						}).addTo(layerGroups.tasks);
						L.marker(target, {
							icon: L.divIcon({
								className: "task-label",
								html:
									'<div style="color:' +
									COLORS.accent +
									'">BRAK TRASY A*</div>',
								iconSize: [110, 16],
								iconAnchor: [55, 8],
							}),
							pane: "tasksPane",
							interactive: false,
						}).addTo(layerGroups.tasks);
					}
					if (task.type === "defense") {
						var unitCell = { x: unit.x, y: unit.y };
						var heading =
							(Math.atan2(
								task.target_x - unitCell.x,
								task.target_y - unitCell.y,
							) *
								180) /
							Math.PI;
						var arc = [];
						for (var offset = -85; offset <= 85; offset += 10) {
							var angleRad = ((heading + offset) * Math.PI) / 180;
							var mx =
								(task.target_x + 0.5) * state.scenario.map.cell_size_m +
								230 * Math.sin(angleRad);
							var my =
								(task.target_y + 0.5) * state.scenario.map.cell_size_m +
								230 * Math.cos(angleRad);
							arc.push(metersToLatLng(mx, my));
						}
						L.polyline(arc, {
							pane: "tasksPane",
							color: color,
							weight: 2,
							opacity: 0.9,
							interactive: false,
							className: "task-graphic task-defense-arc",
							dashArray: "5 4",
						}).addTo(layerGroups.tasks);
					} else if (task.type === "assembly") {
						L.circle(target, {
							pane: "tasksPane",
							radius: 280,
							color: color,
							weight: 1.6,
							opacity: 0.85,
							fillColor: color,
							fillOpacity: 0.08,
							interactive: false,
							className: "task-graphic task-assembly-area",
							dashArray: "2 6",
						}).addTo(layerGroups.tasks);
					} else if (task.type === "march") {
						L.circleMarker(target, {
							pane: "tasksPane",
							radius: 4,
							color: color,
							weight: 1.5,
							fillColor: color,
							fillOpacity: 0.9,
							interactive: false,
							className: "task-graphic task-march-point",
						}).addTo(layerGroups.tasks);
					}
					/* Etykiety działań są w legendzie i inspektorze; na mapie zostają znaki taktyczne, żeby nie zasłaniać jednostek. */
				});
				applyOpacity("tasks", state.layers.tasks.opacity);
			})
			.catch(function (error) {
				if (token === state.renderToken) toast(error.message, "error");
			});
	}

	function onCellClick(x, y) {
		if (state.mode === "add-own") {
			addUnitAt("own", x, y);
			return;
		}
		if (state.mode === "add-enemy") {
			addUnitAt("enemy", x, y);
			return;
		}
		if (state.mode.indexOf("task-") === 0) {
			setTaskAt(x, y);
			return;
		}
		if (state.mode === "select") selectUnit(null);
	}

	function addUnitAt(side, x, y) {
		if (state.scenario.terrain[y * state.scenario.map.cols + x] === "water") {
			toast("Nie można rozmieścić jednostki w wodzie.", "error");
			return;
		}
		api("/api/units", {
			method: "POST",
			body: JSON.stringify({ side: side, x: x, y: y }),
		})
			.then(function (result) {
				state.selectedUnitId = result.unit.id;
				applyScenario(result.scenario);
				setMode("select");
				selectUnit(result.unit.id);
				toast("Dodano " + result.unit.name + ".", "success");
			})
			.catch(function (error) {
				toast(error.message, "error");
			});
	}

	function setTaskAt(x, y) {
		var unit = selectedUnit();
		if (!unit) {
			toast("Najpierw wybierz jednostkę, potem wskaż cel zadania.", "error");
			setMode("select");
			return;
		}
		var type = state.mode.slice(5);
		var start = Number($("#taskStart").value) || 0;
		patchUnit(
			unit.id,
			{
				task: { type: type, target_x: x, target_y: y, start_s: start },
			},
			{ keepSelection: true },
		).then(function (result) {
			if (result) {
				setMode("select");
				toast("Zadanie ustawione: " + TASK_NAMES[type] + ".", "success");
			}
		});
	}

	/* ---------- inspektor ---------- */
	function buildStaticControls() {
		var affiliation = $("#unitAffiliation");
		var echelon = $("#unitEchelon");
		var taskType = $("#taskType");
		affiliation.innerHTML = "";
		echelon.innerHTML = "";
		taskType.innerHTML = "";
		Object.keys(state.catalog.affiliations).forEach(function (key) {
			affiliation.appendChild(new Option(state.catalog.affiliations[key], key));
		});
		Object.keys(state.catalog.echelons).forEach(function (key) {
			echelon.appendChild(new Option(state.catalog.echelons[key], key));
		});
		Object.keys(state.catalog.tasks).forEach(function (key) {
			taskType.appendChild(new Option(state.catalog.tasks[key], key));
		});
		var rows = $("#weaponRows");
		rows.innerHTML = "";
		unitInputs = {};
		Object.keys(state.catalog.weapons).forEach(function (wid) {
			var weapon = state.catalog.weapons[wid];
			var row = document.createElement("div");
			row.className = "weapon-row";
			row.innerHTML =
				'<div class="weapon-name">' +
				escapeHtml(weapon.name) +
				'<small data-norm="' +
				wid +
				'"></small></div>';
			var count = document.createElement("input");
			count.type = "number";
			count.min = "0";
			count.step = "1";
			count.dataset.testid = "weapon-count-" + wid;
			count.setAttribute("aria-label", "Liczba: " + weapon.name);
			var ammo = document.createElement("input");
			ammo.type = "number";
			ammo.min = "0";
			ammo.step = "1";
			ammo.dataset.testid = "weapon-ammo-" + wid;
			ammo.setAttribute("aria-label", "Amunicja: " + weapon.name);
			row.appendChild(count);
			row.appendChild(ammo);
			rows.appendChild(row);
			unitInputs[wid] = {
				count: count,
				ammo: ammo,
				norm: row.querySelector("[data-norm]"),
			};
			function commitWeapons() {
				var unit = selectedUnit();
				if (!unit) return;
				var weapons = {};
				Object.keys(state.catalog.weapons).forEach(function (key) {
					var input = unitInputs[key];
					var slot = unit.weapons[key];
					weapons[key] = {
						count: clamp(
							parseInt(input.count.value, 10) || 0,
							0,
							slot.count_norm,
						),
						count_norm: slot.count_norm,
						ammo: clamp(parseInt(input.ammo.value, 10) || 0, 0, slot.ammo_norm),
						ammo_norm: slot.ammo_norm,
					};
				});
				patchUnit(unit.id, { weapons: weapons }, { keepSelection: true });
			}
			count.addEventListener("change", commitWeapons);
			ammo.addEventListener("change", commitWeapons);
		});
	}

	function fillInspector(refreshTask) {
		var unit = selectedUnit();
		if (!unit) {
			closeInspector();
			return;
		}
		var simUnit = simUnitById(unit.id);
		$("#inspector").hidden = false;
		$("#inspectorSide").textContent = SIDE_NAMES[unit.side];
		$("#inspectorSide").className = "inspector-side " + unit.side;
		$("#inspectorName").textContent = unit.name;
		if (document.activeElement !== $("#unitName"))
			$("#unitName").value = unit.name;
		$("#unitSide").value = unit.side;
		$("#unitAffiliation").value = unit.affiliation;
		$("#unitEchelon").value = unit.echelon;
		$("#unitPosition").textContent =
			(simUnit ? simUnit.x : unit.x) + ", " + (simUnit ? simUnit.y : unit.y);
		$("#unitSpeed").textContent =
			(simUnit ? Number(simUnit.speed_kmh).toFixed(1) : "0.0") + " km/h";
		$("#unitStatus").textContent = simUnit
			? simUnit.status
			: unit.task
				? "Oczekuje"
				: "Bez zadania";
		var mps = simUnit ? simUnit.mps : unit.mps.current;
		$("#unitMpsReadout").textContent =
			Number(mps).toFixed(0) + " / " + Number(unit.mps.norm).toFixed(0) + " l";
		$("#mpsNorm").textContent = "/ " + Number(unit.mps.norm).toFixed(0);
		if (document.activeElement !== $("#mpsCurrent"))
			$("#mpsCurrent").value = String(Math.round(mps));
		$("#mpsCurrent").max = String(unit.mps.norm);
		Object.keys(unitInputs).forEach(function (wid) {
			var slot = unit.weapons[wid];
			var live = simUnit && simUnit.weapons ? simUnit.weapons[wid] : null;
			var input = unitInputs[wid];
			var countValue = live ? live.count : slot.count;
			var ammoValue = live ? live.ammo : slot.ammo;
			input.count.max = String(slot.count_norm);
			input.ammo.max = String(slot.ammo_norm);
			input.norm.textContent =
				"norma " + slot.count_norm + " / " + slot.ammo_norm + " szt.";
			if (document.activeElement !== input.count)
				input.count.value = String(countValue);
			if (document.activeElement !== input.ammo)
				input.ammo.value = String(ammoValue);
		});
		if (refreshTask) {
			if (unit.task) {
				$("#taskType").value = unit.task.type;
				$("#taskTargetX").value = String(unit.task.target_x);
				$("#taskTargetY").value = String(unit.task.target_y);
				$("#taskStart").value = String(unit.task.start_s);
			} else {
				$("#taskType").value = "attack";
				$("#taskTargetX").value = String(unit.x);
				$("#taskTargetY").value = String(unit.y);
				$("#taskStart").value = "0";
			}
		}
		updateEmptyState();
		updateModeHint();
	}

	function closeInspector() {
		$("#inspector").hidden = true;
		updateEmptyState();
	}

	function selectUnit(id) {
		state.selectedUnitId = id;
		deleteArmed = false;
		$("#deleteUnit").textContent = "Usuń jednostkę";
		renderUnits();
		if (id) {
			fillInspector(true);
			$("#inspector").hidden = false;
		} else {
			closeInspector();
		}
		updateModeHint();
	}

	function patchUnit(id, patch, options) {
		var opts = options || {};
		return api("/api/units/" + encodeURIComponent(id), {
			method: "PATCH",
			body: JSON.stringify(patch),
		})
			.then(function (result) {
				if (opts.keepSelection !== false) state.selectedUnitId = id;
				applyScenario(result.scenario, { grid: false });
				if (state.selectedUnitId) fillInspector(!!opts.task);
				return result;
			})
			.catch(function (error) {
				toast(error.message, "error");
				refreshScenario();
				return null;
			});
	}

	function refreshScenario() {
		return api("/api/scenario")
			.then(function (scenario) {
				applyScenario(scenario, { grid: true });
			})
			.catch(function (error) {
				toast(error.message, "error");
			});
	}

	function updateEmptyState() {
		var empty = !state.scenario || state.scenario.units.length === 0;
		$("#emptyState").hidden = !empty;
	}

	function deleteSelectedUnit() {
		var unit = selectedUnit();
		if (!unit) return;
		var button = $("#deleteUnit");
		if (!deleteArmed) {
			deleteArmed = true;
			button.textContent = "Potwierdź usunięcie";
			window.setTimeout(function () {
				deleteArmed = false;
				button.textContent = "Usuń jednostkę";
			}, 4000);
			return;
		}
		api("/api/units/" + encodeURIComponent(unit.id), { method: "DELETE" })
			.then(function (scenario) {
				deleteArmed = false;
				$("#deleteUnit").textContent = "Usuń jednostkę";
				state.selectedUnitId = null;
				applyScenario(scenario);
				toast("Usunięto jednostkę.", "success");
			})
			.catch(function (error) {
				toast(error.message, "error");
			});
	}

	/* ---------- warstwy ---------- */
	function setLayerVisible(name, visible) {
		state.layers[name].visible = visible;
		if (name === "osm") {
			if (visible) tileLayer.addTo(map);
			else map.removeLayer(tileLayer);
			return;
		}
		var group = layerGroups[name];
		if (visible) group.addTo(map);
		else map.removeLayer(group);
	}
	function applyOpacity(name, value) {
		if (name === "osm") {
			tileLayer.setOpacity(value);
			return;
		}
		var pane = map.getPane(name + "Pane");
		if (pane) pane.style.opacity = String(value);
	}
	function bindLayers() {
		$$("[data-layer]").forEach(function (checkbox) {
			checkbox.addEventListener("change", function () {
				setLayerVisible(checkbox.dataset.layer, checkbox.checked);
			});
		});
		$$("[data-opacity]").forEach(function (slider) {
			slider.addEventListener("input", function () {
				var name = slider.dataset.opacity;
				var value = Number(slider.value) / 100;
				state.layers[name].opacity = value;
				applyOpacity(name, value);
			});
		});
		$("#toggleLayers").addEventListener("click", function () {
			$("#layersPanel").hidden = !$("#layersPanel").hidden;
		});
		$("#closeLayers").addEventListener("click", function () {
			$("#layersPanel").hidden = true;
		});
		$("#fitMap").addEventListener("click", fitScenario);
	}

	/* ---------- tryb ---------- */
	function setMode(mode) {
		state.mode = mode;
		$$(".tool[data-mode]").forEach(function (button) {
			button.classList.toggle("active", button.dataset.mode === mode);
		});
		var container = map.getContainer();
		ALL_MODES.forEach(function (item) {
			container.classList.remove("mode-" + item);
		});
		container.classList.add("mode-" + mode);
		updateModeHint();
	}
	function updateModeHint() {
		var hint = MODE_HINTS[state.mode] || MODE_HINTS.select;
		if (state.mode.indexOf("task-") === 0) {
			var unit = selectedUnit();
			hint += unit ? " dla: " + unit.name : " — najpierw wybierz jednostkę";
		}
		$("#modeHint").textContent = hint;
	}

	/* ---------- symulacja ---------- */
	function connectWs() {
		var protocol = location.protocol === "https:" ? "wss" : "ws";
		var socket = new WebSocket(protocol + "://" + location.host + "/ws/sim");
		state.ws = socket;
		socket.onopen = function () {
			state.wsReady = true;
			sendWs({ action: "speed", value: state.speed });
		};
		socket.onmessage = function (event) {
			var message;
			try {
				message = JSON.parse(event.data);
			} catch (error) {
				return;
			}
			handleWs(message);
		};
		socket.onclose = function () {
			state.wsReady = false;
			setPlaying(false);
			window.setTimeout(connectWs, 1500);
		};
		socket.onerror = function () {
			/* close obsługuje ponowienie */
		};
	}
	function sendWs(payload) {
		if (state.ws && state.ws.readyState === WebSocket.OPEN) {
			state.ws.send(JSON.stringify(payload));
			return true;
		}
		toast("Brak połączenia z symulacją — odczekaj chwilę.", "error");
		return false;
	}
	function handleWs(message) {
		if (message.type === "init" || message.type === "state") {
			state.sim = message.state;
			if (typeof message.speed === "number") state.speed = message.speed;
			renderLog(state.sim.log || []);
			updateFromSim();
			setPlaying(false);
			setClock(state.sim.time_s);
			updateSimStatus();
		} else if (message.type === "tick") {
			state.sim = message.state;
			setClock(state.sim.time_s);
			appendEvent(message.event);
			updateFromSim();
			setPlaying(
				typeof message.playing === "boolean"
					? message.playing
					: !state.sim.finished,
			);
			updateSimStatus();
		} else if (message.type === "speed") {
			state.speed = message.speed;
			$("#simSpeed").value = String(message.speed);
		} else if (message.type === "error") {
			toast(message.message, "error");
		}
	}
	function updateFromSim() {
		syncSimUnits();
		if (state.selectedUnitId) fillInspector(false);
	}
	function setClock(seconds) {
		$("#simClock").textContent = formatTime(seconds);
	}
	function setPlaying(value) {
		state.playing = !!value;
		$("#btnStart").disabled = state.playing;
		$("#btnPause").disabled = !state.playing;
		$("#btnStep").disabled = state.playing;
	}
	function updateSimStatus() {
		var label = "Gotowa";
		if (state.sim) {
			if (
				!state.sim.finished &&
				state.sim.time_s === 0 &&
				(!state.sim.log || !state.sim.log.length)
			) {
				label = "Gotowa";
			} else if (state.sim.finished) {
				label = state.sim.winner
					? "Zakończona — " +
						(state.sim.winner === "own" ? "Własne" : "Przeciwnik")
					: "Zakończona";
			} else {
				label = state.playing ? "Symulacja" : "Pauza";
			}
		}
		$("#simState").textContent = label;
	}
	function renderLog(events) {
		var log = $("#eventLog");
		log.innerHTML = "";
		state.lastSeq = 0;
		(events || []).slice(-300).forEach(function (event) {
			appendEvent(event, true);
		});
		if (!events || !events.length) $("#eventCount").textContent = "0";
	}
	function appendEvent(event, silent) {
		if (!event || event.seq <= state.lastSeq) return;
		state.lastSeq = event.seq;
		var item = document.createElement("li");
		item.className = "ev-" + event.kind;
		if (event.hit === false) item.dataset.hit = "false";
		var time = document.createElement("span");
		time.className = "t";
		var stamp = formatTime(event.time_s);
		time.textContent = event.time_s >= 3600 ? stamp : stamp.slice(3);
		var text = document.createElement("span");
		text.className = "m";
		text.textContent = event.message;
		item.appendChild(time);
		item.appendChild(text);
		var log = $("#eventLog");
		log.appendChild(item);
		while (log.children.length > 300) log.removeChild(log.firstChild);
		$("#eventCount").textContent = String(log.children.length);
		if (!silent) {
			log.scrollTop = log.scrollHeight;
			showEventEffect(event);
		}
	}
	function showEventEffect(event) {
		if (!state.sim || !state.layers.events.visible) return;
		var action = event.kind === "detect" || event.kind === "shot";
		if (action) {
			var from = simUnitById(event.unit_id);
			var to = simUnitById(event.target_id);
			if (from && to) {
				var color =
					event.kind === "detect"
						? "#FFC46B"
						: event.hit
							? "#FF7B7B"
							: "#9A9AA6";
				var line = L.polyline(
					[cellCenter(from.x, from.y), cellCenter(to.x, to.y)],
					{
						pane: "eventsPane",
						color: color,
						weight: event.kind === "detect" ? 1.3 : 1.6,
						opacity: 0.9,
						dashArray: event.kind === "detect" ? "4 4" : null,
						interactive: false,
					},
				).addTo(layerGroups.events);
				window.setTimeout(
					function () {
						layerGroups.events.removeLayer(line);
					},
					event.kind === "detect" ? 1900 : 950,
				);
				if (event.kind === "shot") {
					var dot = L.circleMarker(cellCenter(to.x, to.y), {
						pane: "eventsPane",
						radius: 3.2,
						color: color,
						fillColor: color,
						fillOpacity: 1,
						weight: 1,
					}).addTo(layerGroups.events);
					window.setTimeout(function () {
						layerGroups.events.removeLayer(dot);
					}, 950);
				}
			}
		}
		if (event.kind === "destroyed") {
			var target = simUnitById(event.target_id);
			if (target) {
				var cross = L.marker(cellCenter(target.x, target.y), {
					icon: L.divIcon({
						className: "event-x",
						html: '<svg width="20" height="20" viewBox="0 0 20 20"><path d="M4 4L16 16M16 4L4 16" stroke="#FF6B6B" stroke-width="2.6"/></svg>',
						iconSize: [20, 20],
						iconAnchor: [10, 10],
					}),
					pane: "eventsPane",
					interactive: false,
				}).addTo(layerGroups.events);
				window.setTimeout(function () {
					layerGroups.events.removeLayer(cross);
				}, 5000);
			}
		}
	}

	/* ---------- import/eksport i akcje ---------- */
	function loadExample() {
		var select = $("#exampleSelect");
		var id = select.value;
		if (!id) {
			toast("Brak dostępnych scenariuszy przykładowych.", "error");
			return;
		}
		api("/api/examples/" + encodeURIComponent(id), { method: "POST" })
			.then(function (scenario) {
				state.selectedUnitId = null;
				applyScenario(scenario, { fit: true });
				toast("Wczytano scenariusz: " + scenario.name + ".", "success");
			})
			.catch(function (error) {
				toast(error.message, "error");
			});
	}
	function populateExamples() {
		return api("/api/examples")
			.then(function (examples) {
				var select = $("#exampleSelect");
				select.innerHTML = "";
				examples.forEach(function (example) {
					select.appendChild(new Option(example.name, example.id));
				});
			})
			.catch(function (error) {
				toast(error.message, "error");
			});
	}
	function downloadScenario(format) {
		var link = document.createElement("a");
		link.href = "/api/scenario/export?format=" + format;
		document.body.appendChild(link);
		link.click();
		link.remove();
	}
	function importFile(file) {
		if (!file) return;
		var format = file.name.toLowerCase().endsWith(".xml") ? "xml" : "json";
		file
			.text()
			.then(function (content) {
				return api("/api/scenario/import", {
					method: "POST",
					body: JSON.stringify({ format: format, content: content }),
				});
			})
			.then(function (scenario) {
				state.selectedUnitId = null;
				applyScenario(scenario, { fit: true });
				toast("Wczytano plik " + file.name + ".", "success");
			})
			.catch(function (error) {
				toast(error.message, "error");
			});
	}
	function newScenario() {
		var button = $("#btnNew");
		if (!newArmed) {
			newArmed = true;
			button.textContent = "Potwierdź nowy";
			window.setTimeout(function () {
				newArmed = false;
				button.textContent = "Nowy";
			}, 4000);
			return;
		}
		newArmed = false;
		button.textContent = "Nowy";
		api("/api/scenario/new", { method: "POST" })
			.then(function (scenario) {
				state.selectedUnitId = null;
				applyScenario(scenario, { fit: true });
				toast("Utworzono nowy scenariusz.", "success");
			})
			.catch(function (error) {
				toast(error.message, "error");
			});
	}
	function saveMeta() {
		var name = $("#scenarioName").value.trim();
		if (!name || !state.scenario || name === state.scenario.name) return;
		api("/api/scenario", {
			method: "PATCH",
			body: JSON.stringify({ name: name }),
		})
			.then(function (scenario) {
				state.scenario.name = scenario.name;
			})
			.catch(function (error) {
				toast(error.message, "error");
			});
	}

	function bindUi() {
		$$(".tool[data-mode]").forEach(function (button) {
			button.addEventListener("click", function () {
				setMode(button.dataset.mode);
			});
		});
		$("#closeInspector").addEventListener("click", function () {
			selectUnit(null);
		});
		$("#deleteUnit").addEventListener("click", deleteSelectedUnit);
		$("#emptyAdd").addEventListener("click", function () {
			setMode("add-own");
		});
		$("#emptyExample").addEventListener("click", loadExample);
		$("#loadExample").addEventListener("click", loadExample);
		$("#btnNew").addEventListener("click", newScenario);
		$("#btnExportJson").addEventListener("click", function () {
			downloadScenario("json");
		});
		$("#btnExportXml").addEventListener("click", function () {
			downloadScenario("xml");
		});
		$("#fileImport").addEventListener("change", function (event) {
			importFile(event.target.files && event.target.files[0]);
			event.target.value = "";
		});
		$("#scenarioName").addEventListener("change", saveMeta);
		$("#scenarioName").addEventListener("blur", saveMeta);
		$("#toastClose").addEventListener("click", function () {
			$("#toast").hidden = true;
		});
		$("#toggleEvents").addEventListener("click", function () {
			$("#eventPanel").classList.toggle("collapsed");
		});

		$("#unitName").addEventListener("change", function () {
			var unit = selectedUnit();
			if (!unit) return;
			var name = $("#unitName").value.trim();
			if (!name) {
				$("#unitName").value = unit.name;
				toast("Nazwa jednostki nie może być pusta.", "error");
				return;
			}
			patchUnit(unit.id, { name: name }, { keepSelection: true });
		});
		$("#unitSide").addEventListener("change", function () {
			var unit = selectedUnit();
			if (unit)
				patchUnit(
					unit.id,
					{ side: $("#unitSide").value },
					{ keepSelection: true },
				);
		});
		$("#unitAffiliation").addEventListener("change", function () {
			var unit = selectedUnit();
			if (unit)
				patchUnit(
					unit.id,
					{ affiliation: $("#unitAffiliation").value },
					{ keepSelection: true },
				);
		});
		$("#unitEchelon").addEventListener("change", function () {
			var unit = selectedUnit();
			if (unit)
				patchUnit(
					unit.id,
					{ echelon: $("#unitEchelon").value },
					{ keepSelection: true },
				);
		});
		$("#mpsCurrent").addEventListener("change", function () {
			var unit = selectedUnit();
			if (!unit) return;
			var current = clamp(
				Number($("#mpsCurrent").value) || 0,
				0,
				unit.mps.norm,
			);
			$("#mpsCurrent").value = String(current);
			patchUnit(
				unit.id,
				{ mps: { current: current, norm: unit.mps.norm } },
				{ keepSelection: true },
			);
		});
		$("#applyTask").addEventListener("click", function () {
			var unit = selectedUnit();
			if (!unit) return;
			patchUnit(
				unit.id,
				{
					task: {
						type: $("#taskType").value,
						target_x: parseInt($("#taskTargetX").value, 10) || 0,
						target_y: parseInt($("#taskTargetY").value, 10) || 0,
						start_s: Number($("#taskStart").value) || 0,
					},
				},
				{ keepSelection: true, task: true },
			).then(function (result) {
				if (result) toast("Zadanie zapisane.", "success");
			});
		});
		$("#drawTask").addEventListener("click", function () {
			if (!selectedUnit()) {
				toast("Najpierw wybierz jednostkę.", "error");
				return;
			}
			setMode("task-" + $("#taskType").value);
			toast("Kliknij kwadrat docelowy na mapie.", "success");
		});
		$("#clearTask").addEventListener("click", function () {
			var unit = selectedUnit();
			if (unit)
				patchUnit(unit.id, { task: null }, { keepSelection: true, task: true });
		});

		$("#btnStart").addEventListener("click", function () {
			if (sendWs({ action: "start" })) {
				setPlaying(true);
				updateSimStatus();
			}
		});
		$("#btnPause").addEventListener("click", function () {
			sendWs({ action: "pause" });
			setPlaying(false);
			updateSimStatus();
		});
		$("#btnStep").addEventListener("click", function () {
			if (sendWs({ action: "step" })) {
				setPlaying(false);
				updateSimStatus();
			}
		});
		$("#btnReset").addEventListener("click", function () {
			sendWs({ action: "reset" });
			state.sim = null;
			state.lastSeq = 0;
			renderLog([]);
			layerGroups.events.clearLayers();
			setClock(0);
			setPlaying(false);
			renderUnits();
			updateSimStatus();
		});
		$("#simSpeed").addEventListener("change", function () {
			var value = Number($("#simSpeed").value) || 1;
			sendWs({ action: "speed", value: value });
		});

		document.addEventListener("keydown", function (event) {
			if (event.key === "Escape") {
				setMode("select");
				$("#layersPanel").hidden = true;
				$("#toast").hidden = true;
			}
		});
	}

	function loadConfig() {
		return api("/api/config")
			.then(function (config) {
				state.offline = !!config.offline;
			})
			.catch(function () {
				state.offline = true;
			});
	}

	function loadCatalog() {
		return api("/api/catalog").then(function (catalog) {
			state.catalog = catalog;
			buildStaticControls();
		});
	}
	function loadScenario() {
		return api("/api/scenario")
			.then(function (scenario) {
				applyScenario(scenario, { fit: true });
			})
			.catch(function (error) {
				toast(error.message, "error");
				throw error;
			});
	}

	function init() {
		bindUi();
		loadConfig()
			.then(function () {
				initMap();
				bindLayers();
				return loadCatalog();
			})
			.then(function () {
				return loadScenario();
			})
			.then(function () {
				return populateExamples();
			})
			.then(function () {
				setMode("select");
				connectWs();
			})
			.catch(function () {
				connectWs();
			});
	}

	init();
})();
