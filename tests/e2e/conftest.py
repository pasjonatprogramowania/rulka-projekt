"""Uruchomienie prawdziwego procesu aplikacji i bramka czystości runtime."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Page

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = Path(__file__).resolve().parent / "artifacts"
ARTIFACTS.mkdir(parents=True, exist_ok=True)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture(scope="session")
def live_server() -> Iterator[str]:
    port = _free_port()
    env = os.environ.copy()
    env["TACTICAL_TILES"] = "offline"
    env["PYTHONUNBUFFERED"] = "1"
    log_path = ARTIFACTS / "server.log"
    log_file = log_path.open("w", encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, "-m", "tactical_sim", "--no-browser", "--port", str(port)],
        cwd=ROOT,
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )
    base_url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(base_url + "/api/health", timeout=1) as response:
                if response.status == 200:
                    break
        except OSError:
            time.sleep(0.15)
    else:
        process.terminate()
        log_file.close()
        raise RuntimeError("Aplikacja nie wystartowała; zobacz tests/e2e/artifacts/server.log")
    yield base_url
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
    log_file.close()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, object]) -> dict[str, object]:
    return {**browser_context_args, "viewport": {"width": 1440, "height": 900}, "locale": "pl-PL"}


@pytest.fixture
def runtime_errors(page: Page) -> Iterator[list[str]]:
    errors: list[str] = []
    failed: list[str] = []

    def on_console(message: object) -> None:
        if getattr(message, "type", "") == "error":
            errors.append(str(getattr(message, "text", message)))

    def on_page_error(error: object) -> None:
        errors.append(str(error))

    def on_response(response: object) -> None:
        status = int(getattr(response, "status", 0))
        if status >= 400:
            failed.append(f"{status} {getattr(response, 'url', '')}")

    page.on("console", on_console)
    page.on("pageerror", on_page_error)
    page.on("response", on_response)
    yield errors
    assert errors == [], "Błędy konsoli: " + str(errors)
    assert failed == [], "Nieudane odpowiedzi HTTP: " + str(failed)


def load_example(page: Page, base_url: str, example: str = "przyklad-2") -> None:
    response = page.request.post(f"{base_url}/api/examples/{example}")
    assert response.ok, response.text()
    page.goto(base_url)
    page.wait_for_selector("#map")
    page.wait_for_function("window.__tactical && window.__tactical.state.scenario")
    page.wait_for_selector("[data-testid=unit-marker]")


def load_empty(page: Page, base_url: str) -> None:
    response = page.request.post(f"{base_url}/api/scenario/new")
    assert response.ok, response.text()
    page.goto(base_url)
    page.wait_for_selector("#map")
    page.wait_for_function("window.__tactical && window.__tactical.state.scenario")
    page.wait_for_selector("path[data-cell]")


def click_cell(page: Page, x: int, y: int) -> None:
    point = page.evaluate(
        "([x, y]) => window.__tactical.cellScreenPoint(x, y)",
        [x, y],
    )
    page.mouse.click(point["x"], point["y"])


def scenario(page: Page, base_url: str) -> dict[str, object]:
    response = page.request.get(base_url + "/api/scenario")
    assert response.ok
    return response.json()


def screenshot(page: Page, name: str) -> None:
    page.wait_for_function("() => document.querySelectorAll('.leaflet-tile-loaded').length > 0")
    page.wait_for_timeout(250)
    page.screenshot(path=str(ARTIFACTS / name), full_page=False)
