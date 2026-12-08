#!/usr/bin/env python
"""Deterministyczna bramka jakości: fast (unit) i full (unit + E2E)."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(name: str, args: list[str]) -> bool:
    print(f"\n== {name} ==", flush=True)
    started = time.perf_counter()
    result = subprocess.run([sys.executable, "-m", *args], cwd=ROOT, check=False)
    elapsed = time.perf_counter() - started
    status = "PASS" if result.returncode == 0 else "FAIL"
    print(f"== {name}: {status} ({elapsed:.1f}s) ==", flush=True)
    return result.returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Bramka jakości projektu")
    level = parser.add_mutually_exclusive_group()
    level.add_argument("--fast", action="store_true", help="lint, typy, testy jednostkowe")
    level.add_argument("--full", action="store_true", help="fast + pełne E2E w przeglądarce")
    args = parser.parse_args()
    full = args.full
    checks: list[tuple[str, list[str]]] = [
        ("ruff check", ["ruff", "check", "."]),
        ("ruff format --check", ["ruff", "format", "--check", "."]),
        ("mypy", ["mypy", "tactical_sim"]),
        ("pytest unit", ["pytest", "-q", "-m", "not e2e"]),
    ]
    if full:
        checks.append(("pytest e2e", ["pytest", "-q", "-m", "e2e"]))
    results = [run(name, command) for name, command in checks]
    passed = sum(results)
    print(f"\nWYNIK: {passed}/{len(results)} kontroli przeszło ({'full' if full else 'fast'})")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
