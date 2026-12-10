"""Scoring: turn a venue's quality score and travel time into a visit priority.

    priority = score + e-bike fit adjustment - travel penalty

The score (out of 10) is the researched quality of the riding. The penalty makes a
9/10 venue eight hours away compete fairly with a 7/10 venue an hour away. Trip
length comes from the same travel bands, so the map card, the ranking and the
workbook all use one definition.
"""
from __future__ import annotations

from typing import Any


def trip_band(cfg: dict[str, Any], minutes: int, ferry: bool = False) -> dict[str, Any]:
    bands = cfg["scoring"]["trip_bands"]
    band = next(b for b in bands if b["max_min"] is None or minutes < b["max_min"])
    if ferry:  # a ferry crossing never fits a day trip or a short weekend
        floor = next(i for i, b in enumerate(bands) if b["trip"] == cfg["scoring"]["ferry_min_trip"])
        band = bands[max(bands.index(band), floor)]
    return band


def priority(cfg: dict[str, Any], score: float, ebike_fit: str, minutes: int, ferry: bool = False) -> float:
    adj = cfg["scoring"]["ebike_fit"].get(ebike_fit or "", 0.0)
    return round(score + adj - trip_band(cfg, minutes, ferry)["penalty"], 2)


def tier_for(cfg: dict[str, Any], score: float) -> str:
    return next(t["tier"] for t in cfg["scoring"]["tiers"] if score >= t["min_score"])
