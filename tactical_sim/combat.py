"""Probabilistyczny model wykrywania i rażenia."""

from __future__ import annotations

import math

from tactical_sim.models import ModelParams, TargetClass, Unit, WeaponType


def norm_cdf(value: float) -> float:
    return 0.5 * (1.0 + math.erf(value / math.sqrt(2.0)))


def sigma_at_range(sigma_ref_m: float, range_m: float, r_ref_m: float) -> float:
    return max(0.05, sigma_ref_m * max(range_m, 1.0) / r_ref_m)


def hit_probability(width_m: float, height_m: float, sigma_s_m: float, sigma_w_m: float) -> float:
    """P_hit dla celu prostokątnego i niezależnego rozkładu normalnego (U_s, U_w)."""

    sigma_s = max(0.05, sigma_s_m)
    sigma_w = max(0.05, sigma_w_m)
    horizontal = 2.0 * norm_cdf(width_m / (2.0 * sigma_s)) - 1.0
    vertical = 2.0 * norm_cdf(height_m / (2.0 * sigma_w)) - 1.0
    return min(1.0, max(0.0, horizontal * vertical))


def target_area_m2(unit: Unit) -> float:
    return unit.width_m * unit.height_m


def detection_rate(target: Unit, range_m: float, model: ModelParams) -> float:
    """mu(j, r) = mu_ref * (Pow(j)/Pow_ref)^2 * (r_ref/r)^2."""

    if range_m <= 0:
        return 0.0
    area_ratio = target_area_m2(target) / model.pow_ref_m2
    range_ratio = model.r_ref_m / range_m
    return model.mu_ref * (area_ratio**2) * (range_ratio**2)


def kill_probability(weapon: WeaponType, target_class: TargetClass) -> float:
    return float(weapon.pz.get(target_class, 0.0))


def split_rate(rate: float, targets: int) -> float:
    if targets <= 0:
        return 0.0
    return rate / targets


__all__ = [
    "detection_rate",
    "hit_probability",
    "kill_probability",
    "norm_cdf",
    "sigma_at_range",
    "split_rate",
    "target_area_m2",
]
