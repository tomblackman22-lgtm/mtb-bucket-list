"""Local ride routes: statistics, privacy-zone trimming and re-anchoring.

A route is a list of points ``[lat, lon, ele_m]`` plus a parallel ``nw`` list that flags
each point as ridden (0, drawn solid) or newly planned (1, drawn dashed).

The original routes were spliced from real rides that started at a private address.
For the public version every route is re-anchored to a public car park:

    car park ──(join)──▶ original track ──▶ … ──▶ leave track outside the privacy zone
                                                      └──(routed link)──▶ car park

``trim_to_public_anchor`` does the cutting; the routed link comes from BRouter
(see tools/reanchor_routes.py). The privacy-zone centre is never stored in the repo.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .geo import M_PER_MILE, haversine_m, track_length_m

Point = list  # [lat, lon, ele]

CLIMB_HYSTERESIS_M = 5.0  # ignore elevation wiggles smaller than this (GPS/DEM noise)
RIDING_SPEED_MPH = 11.0   # planning speed for mixed off-road riding


@dataclass(frozen=True)
class RouteStats:
    miles: float
    ascent_m: int
    high_m: int
    low_m: int
    new_pct: int
    hours: float


def ascent_with_hysteresis(elevations: Sequence[float], threshold: float = CLIMB_HYSTERESIS_M) -> float:
    """Total climbing, counting a rise only once it exceeds ``threshold`` above the last low.

    Raw GPS altitude jitters by a few metres; summing every positive step would roughly
    double the real climbing on a flat route.
    """
    total = 0.0
    if not elevations:
        return total
    ref = elevations[0]
    for e in elevations[1:]:
        if e - ref >= threshold:
            total += e - ref
            ref = e
        elif e < ref:
            ref = e
    return total


def route_stats(pts: Sequence[Point], nw: Sequence[int]) -> RouteStats:
    length = track_length_m(pts)
    new_len = sum(
        haversine_m(a[0], a[1], b[0], b[1]) for a, b, flag in zip(pts, pts[1:], nw[1:]) if flag
    )
    eles = [p[2] for p in pts]
    miles = length / M_PER_MILE
    return RouteStats(
        miles=round(miles, 1),
        ascent_m=round(ascent_with_hysteresis(eles)),
        high_m=round(max(eles)),
        low_m=round(min(eles)),
        new_pct=round(100 * new_len / length) if length else 0,
        hours=round(miles / RIDING_SPEED_MPH, 1),
    )


def nearest_index(pts: Sequence[Point], lat: float, lon: float, lo: int = 0, hi: int | None = None) -> int:
    hi = len(pts) if hi is None else hi
    return min(range(lo, hi), key=lambda i: haversine_m(lat, lon, pts[i][0], pts[i][1]))


def trim_to_public_anchor(
    pts: Sequence[Point],
    anchor: tuple[float, float],
    zone_centre: tuple[float, float],
    zone_radius_m: float,
) -> tuple[int, int]:
    """Return ``(start, end)`` indices of the part of a loop to keep.

    * ``start`` = the point on the outbound half closest to the public anchor
      (the route will join the original track there).
    * ``end`` = the last point on the return before the track first enters the
      privacy zone on its way home.

    Everything outside ``pts[start:end + 1]`` is dropped. Raises if the kept part
    still enters the privacy zone, so a bad cut can never be exported silently.
    """
    n = len(pts)
    start = nearest_index(pts, *anchor, 0, n // 2)
    end = n - 1
    while end > start and haversine_m(*zone_centre, pts[end][0], pts[end][1]) < zone_radius_m:
        end -= 1
    closest = min(haversine_m(*zone_centre, p[0], p[1]) for p in pts[start : end + 1])
    if closest < zone_radius_m:
        raise ValueError(f"kept section still enters the privacy zone ({closest:.0f} m)")
    return start, end
