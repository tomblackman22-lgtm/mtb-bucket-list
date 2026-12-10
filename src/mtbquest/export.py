"""Compute every derived field and write the static site (docs/) and GPX files.

The map is one self-contained HTML page: web/template.html + web/app.css + web/app.js,
with each dataset inlined where app.js has a ``/*DATA:NAME*/null`` placeholder.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from .config import ROOT
from .scoring import priority, trip_band
from .travel import travel_for

PROCESSED = ROOT / "data" / "processed"
TRIP_SHORT = {
    "Day trip (0 nights)": "Day trip",
    "Weekend (1–2 nights)": "Weekend",
    "Long weekend (3 nights)": "Long weekend",
    "Trip (4+ nights / ferry)": "4+ nights",
}


def load(name: str) -> Any:
    return json.loads((PROCESSED / f"{name}.json").read_text(encoding="utf-8"))


def competition_rank(values: list[float]) -> list[int]:
    """Excel RANK(): ties share a rank and the next rank is skipped (1, 2, 2, 4)."""
    return [1 + sum(other > v for other in values) for v in values]


def compute_venues(cfg: dict[str, Any], venues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for v in venues:
        v = dict(v)
        t = travel_for(cfg, v)
        v.update(mi=t.road_miles, dmin=t.drive_min, fmin=t.fly_min, mode=t.mode, mins=t.minutes)
        if v["act"] and v["sc"] is not None:
            ferry = bool(v.get("ferry"))
            v["trip"] = trip_band(cfg, t.minutes, ferry)["trip"]
            v["pri"] = priority(cfg, v["sc"], v["fit"], t.minutes, ferry)
        else:
            v["trip"], v["pri"] = "—", None
        out.append(v)
    active = [v for v in out if v["pri"] is not None]
    for v, rk in zip(active, competition_rank([v["pri"] for v in active])):
        v["rk"] = rk
    for v in out:
        v.setdefault("rk", None)
    return out


def origin_payload(cfg: dict[str, Any], local: dict[str, Any]) -> dict[str, Any]:
    o = cfg["origin"]
    return {"name": o["name"], "start": local["anchor"]["name"], "lat": o["lat"], "lon": o["lon"]}


def gpx(route: dict[str, Any]) -> str:
    pts = "\n".join(
        f'<trkpt lat="{p[0]}" lon="{p[1]}"><ele>{p[2]}</ele></trkpt>' for p in route["pts"]
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<gpx version="1.1" creator="MTB Quest Map" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>{escape(route['n'])}</name><desc>{escape(route['why'])}</desc><trkseg>\n{pts}\n"
        "</trkseg></trk></gpx>\n"
    )


def build_site(cfg: dict[str, Any], out_dir: Path) -> dict[str, int]:
    venues = compute_venues(cfg, load("venues"))
    local = load("local")
    data = {
        "LAND": load("land"),
        "V": sorted(venues, key=lambda v: (v["rk"] is None, v["rk"] or 0, -(v["sc"] or 0))),
        "PI": load("premier"),
        "HUBS": load("hubs"),
        "LOCAL": local["routes"],
        "TRIPS": list(TRIP_SHORT),
        "TRIPSHORT": TRIP_SHORT,
        "PLACES": load("places"),
        "POIS": load("pois"),
        "ORIGIN": origin_payload(cfg, local),
    }
    js = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    for name, value in data.items():
        token = f"/*DATA:{name}*/null"
        if js.count(token) != 1:
            raise ValueError(f"placeholder {token} missing or repeated in app.js")
        js = js.replace(token, json.dumps(value, ensure_ascii=False, separators=(",", ":")))
    html = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    html = (
        html.replace("/*APP_CSS*/", (ROOT / "web" / "app.css").read_text(encoding="utf-8"))
        .replace("/*ORIGIN_NAME*/", escape(cfg["origin"]["name"]))
        .replace("/*APP_JS*/", js)
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(html, encoding="utf-8", newline="\n")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    gpx_dir = out_dir / "gpx"
    gpx_dir.mkdir(exist_ok=True)
    for r in local["routes"]:
        (gpx_dir / f"{r['id']}.gpx").write_text(gpx(r), encoding="utf-8", newline="\n")
    return {"venues": len(venues), "routes": len(local["routes"]), "bytes": len(html.encode())}
