"""Travel model: how long does it take to get from the origin to a venue?

No routing API is called at build time. Each mode is a small, explainable formula:

* UK drive      straight-line km -> road miles -> minutes (fitted regression),
                plus a per-venue calibration (``drive_adj``) for ferries and road quirks.
* Europe drive  origin -> Folkestone -> tunnel -> Calais, then road km at motorway speed,
                plus a buffer.
* Fly and hire  door to door: to the airport, airport time, flight (distance-based),
                arrival, then the transfer quoted for the venue's airport.

Flying is chosen only when the drive is over ``min_drive_h`` AND flying is quicker.
That rule fixed a real bug: Belgium and western Germany were once routed via airports
with no London flights, because flying looked marginally quicker on paper.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .geo import haversine_km

KM_PER_MILE = 1.609344


@dataclass(frozen=True)
class Travel:
    road_miles: int | None
    drive_min: int | None  # None = not sensibly drivable (islands, Scandinavia, Iberia's far west...)
    fly_min: int | None
    mode: str  # "Drive" | "Fly & hire"

    @property
    def minutes(self) -> int:
        if self.mode == "Fly & hire" and self.fly_min is not None:
            return self.fly_min
        if self.drive_min is None:
            raise ValueError("venue is neither drivable nor reachable by a known airport")
        return self.drive_min


def transfer_minutes(airport_note: str) -> int | None:
    """Parse the transfer time from notes like 'GVA (Geneva) – ~1h15 transfer' or '~45m'."""
    if not airport_note:
        return None
    if m := re.search(r"~\s*(\d+)\s*h\s*(\d*)", airport_note):
        return int(m.group(1)) * 60 + int(m.group(2) or 0)
    if m := re.search(r"~\s*(\d+)\s*m(in)?\b", airport_note):
        return int(m.group(1))
    return None


def uk_drive(cfg: dict[str, Any], lat: float, lon: float) -> tuple[float, float]:
    """Return (road miles, minutes) for a UK venue."""
    o, m = cfg["origin"], cfg["uk_drive"]
    km = haversine_km(o["lat"], o["lon"], lat, lon)
    miles = m["road_miles_intercept"] + m["road_miles_per_km"] * km
    return miles, m["minutes_intercept"] + m["minutes_per_road_mile"] * miles


def europe_drive(cfg: dict[str, Any], lat: float, lon: float) -> tuple[float, float]:
    """Return (road miles from Calais, minutes door to door) for a continental venue."""
    e = cfg["europe_drive"]
    road_km = e["road_factor"] * haversine_km(*e["calais"], lat, lon)
    hours = e["to_folkestone_h"] + e["tunnel_h"] + road_km / e["speed_kmh"]
    return road_km / KM_PER_MILE, hours * 60 * (1 + e["buffer"])


def fly_and_hire(cfg: dict[str, Any], lat: float, lon: float, airport_note: str) -> float | None:
    f = cfg["fly"]
    transfer = transfer_minutes(airport_note)
    if not f["enabled"] or transfer is None:
        return None
    flight_h = haversine_km(*f["home_airport"], lat, lon) / f["cruise_kmh"] + f["taxi_climb_h"]
    return (f["to_airport_h"] + f["airport_h"] + flight_h + f["arrival_h"]) * 60 + transfer


def travel_for(cfg: dict[str, Any], venue: dict[str, Any]) -> Travel:
    if venue["reg"] == "UK":
        miles, drive = uk_drive(cfg, venue["lat"], venue["lon"])
    else:
        miles, drive = europe_drive(cfg, venue["lat"], venue["lon"])
    # Per-venue calibration: the gap between the formula and the originally routed time
    # (ferries, estuaries, Welsh valleys...). Straight-line models can't see roads.
    drive += venue.get("drive_adj", 0)
    fly = fly_and_hire(cfg, venue["lat"], venue["lon"], venue.get("ap", ""))
    if fly is not None:
        fly += venue.get("fly_adj", 0)
    if venue.get("no_drive"):
        return Travel(None, None, round(fly) if fly is not None else None, "Fly & hire")
    use_fly = fly is not None and drive > cfg["fly"]["min_drive_h"] * 60 and fly < drive
    return Travel(
        road_miles=round(miles),
        drive_min=round(drive),
        fly_min=round(fly) if fly is not None else None,
        mode="Fly & hire" if use_fly else "Drive",
    )
