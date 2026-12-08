"""Audyt techniczny UI: viewporty, etykiety, cele dotykowe, konsola i sieć."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "audits"
ARTIFACTS = OUT / "artifacts"
VIEWPORTS: tuple[tuple[int, int], ...] = (
    (1280, 800),
    (1440, 900),
    (1920, 1080),
    (1024, 768),
    (390, 844),
)

PAGE_METRICS = """
() => {
    const visible = (el) => {
        const rect = el.getBoundingClientRect();
        const style = getComputedStyle(el);
        return rect.width > 0 && rect.height > 0 && style.visibility !== "hidden" && style.display !== "none";
    };
    const labelled = (el) => {
        if (el.getAttribute("aria-label") || el.getAttribute("aria-labelledby")) return true;
        if (el.id && document.querySelector('label[for="' + CSS.escape(el.id) + '"]')) return true;
        return !!el.closest("label");
    };
    const controls = Array.from(document.querySelectorAll("input, select, textarea")).filter((el) => {
        const type = (el.getAttribute("type") || "").toLowerCase();
        return type !== "hidden" && visible(el);
    });
    const targets = Array.from(document.querySelectorAll("button, a[href], input, select, [role=button]"))
        .filter((el) => visible(el) && !el.closest(".leaflet-control-attribution") && !el.classList.contains("task-arrow") && !el.classList.contains("event-x"))
        .map((el) => {
            const rect = el.getBoundingClientRect();
            return {
                tag: el.tagName.toLowerCase(),
                id: el.id || "",
                label: (el.getAttribute("aria-label") || el.innerText || el.value || "").trim().slice(0, 80),
                width: Math.round(rect.width),
                height: Math.round(rect.height),
                left: Math.round(rect.left),
                top: Math.round(rect.top),
                right: Math.round(rect.right),
                bottom: Math.round(rect.bottom),
            };
        });
    return {
        viewport: { width: window.innerWidth, height: window.innerHeight },
        h1Count: document.querySelectorAll("h1").length,
        landmarks: {
            header: document.querySelectorAll("header").length,
            nav: document.querySelectorAll("nav").length,
            main: document.querySelectorAll("main, [role=main]").length,
            footer: document.querySelectorAll("footer").length,
        },
        unlabeledControls: controls.filter((el) => !labelled(el)).map((el) => el.id || el.tagName),
        undersizedTargets: targets.filter((t) => t.width < 24 || t.height < 24),
        clippedTargets: targets.filter(
            (t) => t.right > window.innerWidth + 1 || t.left < -1 || t.bottom > window.innerHeight + 1 || t.top < -1
        ),
        horizontalOverflow: document.documentElement.scrollWidth > window.innerWidth + 1,
        scrollWidth: document.documentElement.scrollWidth,
        clientWidth: document.documentElement.clientWidth,
    };
}
"""


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_health(base_url: str) -> None:
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(base_url + "/api/health", timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.15)
    raise RuntimeError("Aplikacja nie wystartowała")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["TACTICAL_TILES"] = "offline"
    env["PYTHONUNBUFFERED"] = "1"
    log_path = OUT / "server.log"
    log_file = log_path.open("w", encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, "-m", "tactical_sim", "--no-browser", "--port", str(port)],
        cwd=ROOT,
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )
    report: dict[str, Any] = {
        "generatedAt": datetime.now(UTC).isoformat(),
        "target": "desktop UI, TACTICAL_TILES=offline",
        "viewports": [],
        "consoleErrors": [],
        "pageErrors": [],
        "networkErrors": [],
    }
    try:
        wait_health(base_url)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="pl-PL")
            page.on(
                "console",
                lambda message: (
                    report["consoleErrors"].append(message.text) if message.type == "error" else None
                ),
            )
            page.on("pageerror", lambda error: report["pageErrors"].append(str(error)))
            page.on(
                "response",
                lambda response: (
                    report["networkErrors"].append(f"{response.status} {response.url}")
                    if response.status >= 400
                    else None
                ),
            )
            page.request.post(base_url + "/api/examples/przyklad-2")
            page.goto(base_url)
            page.wait_for_function("window.__tactical && window.__tactical.state.scenario")
            page.wait_for_selector("[data-testid=unit-marker]")
            for width, height in VIEWPORTS:
                page.set_viewport_size({"width": width, "height": height})
                page.wait_for_timeout(350)
                metrics = page.evaluate(PAGE_METRICS)
                metrics["name"] = f"{width}x{height}"
                report["viewports"].append(metrics)
                page.screenshot(path=str(ARTIFACTS / f"ui-{width}x{height}.png"))
            browser.close()
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
        log_file.close()

    (OUT / "runtime-audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = {
        "viewports": len(report["viewports"]),
        "consoleErrors": len(report["consoleErrors"]),
        "networkErrors": len(report["networkErrors"]),
        "overflow": [v["name"] for v in report["viewports"] if v["horizontalOverflow"]],
        "unlabeled": sum(len(v["unlabeledControls"]) for v in report["viewports"]),
        "undersized": sum(len(v["undersizedTargets"]) for v in report["viewports"]),
        "clipped": {v["name"]: len(v["clippedTargets"]) for v in report["viewports"]},
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
