"""Build the Excel workbook with LIVE formulas.

Every travel time, trip length and priority in "Ranked Glossary" is an Excel formula
that reads the "Settings" sheet. Change the origin, the 7 h fly threshold or a weight
and the whole sheet recalculates in Excel or Google Sheets - no Python needed.

Python computes the same numbers (src/mtbquest/travel.py, scoring.py) to sort the rows
and to export the map; CI recalculates the workbook in LibreOffice and checks the two
agree (tools/verify_workbook.py).

Gotchas handled here:
* openpyxl writes formulas as text; MAXIFS/MINIFS would need the ``_xlfn.`` prefix
  (avoided - only functions from Excel 2007 are used).
* Conditional formats use literal strings, not cross-sheet references, so they survive
  a Google Sheets import.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName

from .export import compute_venues, load
from .travel import transfer_minutes

HEAD = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1B2620")
INPUT_FILL = PatternFill("solid", fgColor="FFF4D6")


def _name(wb: Workbook, name: str, ref: str) -> None:
    wb.defined_names[name] = DefinedName(name, attr_text=ref)


def _header(ws, cols: list[str], widths: list[int]) -> None:
    ws.append(cols)
    for i, w in enumerate(widths, 1):
        c = ws.cell(row=1, column=i)
        c.font, c.fill = HEAD, HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "C2"


def _settings(wb: Workbook, cfg: dict[str, Any]) -> None:
    ws = wb.create_sheet("Settings")
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 60
    ws.append(["Setting", "Value", "Notes (yellow cells are inputs: change them and everything recalculates)"])
    for c in ws[1]:
        c.font, c.fill = HEAD, HEAD_FILL
    o, uk, eu, fl = cfg["origin"], cfg["uk_drive"], cfg["europe_drive"], cfg["fly"]
    rows = [
        ("Origin", o["name"], "Where all travel is measured from", None),
        ("Origin latitude", o["lat"], "", "OriginLat"),
        ("Origin longitude", o["lon"], "", "OriginLon"),
        ("UK: road miles intercept", uk["road_miles_intercept"], "road miles = a + b × straight-line km", "UkMiA"),
        ("UK: road miles per km", uk["road_miles_per_km"], "fitted to 185 routed UK venues", "UkMiB"),
        ("UK: minutes intercept", uk["minutes_intercept"], "minutes = c + d × road miles", "UkMinC"),
        ("UK: minutes per road mile", uk["minutes_per_road_mile"], "", "UkMinD"),
        ("EU: hours to Folkestone", eu["to_folkestone_h"], "", "EuFolk"),
        ("EU: tunnel hours", eu["tunnel_h"], "Eurotunnel incl. check-in", "EuTunnel"),
        ("EU: Calais latitude", eu["calais"][0], "", "CalaisLat"),
        ("EU: Calais longitude", eu["calais"][1], "", "CalaisLon"),
        ("EU: road factor", eu["road_factor"], "road km per straight-line km", "EuRoad"),
        ("EU: motorway speed km/h", eu["speed_kmh"], "", "EuSpeed"),
        ("EU: buffer", eu["buffer"], "added to the whole journey", "EuBuffer"),
        ("Fly: enabled (1/0)", 1 if fl["enabled"] else 0, "0 = never fly", "FlyOn"),
        ("Fly: only if drive over (h)", fl["min_drive_h"], "AND flying must be quicker", "FlyMinDrive"),
        ("Fly: home airport latitude", fl["home_airport"][0], "London Gatwick", "AirLat"),
        ("Fly: home airport longitude", fl["home_airport"][1], "", "AirLon"),
        ("Fly: hours to airport", fl["to_airport_h"], "", "FlyTo"),
        ("Fly: hours at airport", fl["airport_h"], "", "FlyAirport"),
        ("Fly: cruise km/h", fl["cruise_kmh"], "", "FlyCruise"),
        ("Fly: taxi and climb hours", fl["taxi_climb_h"], "", "FlyTaxi"),
        ("Fly: arrival hours", fl["arrival_h"], "bags + hire pickup", "FlyArrive"),
    ]
    for label, value, note, name in rows:
        ws.append([label, value, note])
        if name:
            ws.cell(row=ws.max_row, column=2).fill = INPUT_FILL
            _name(wb, name, f"Settings!$B${ws.max_row}")

    ws.append([])
    ws.append(["E-bike fit", "Adjustment"])
    first = ws.max_row + 1
    for fit, adj in cfg["scoring"]["ebike_fit"].items():
        if fit:
            ws.append([fit, adj])
            ws.cell(row=ws.max_row, column=2).fill = INPUT_FILL
    _name(wb, "FitTable", f"Settings!$A${first}:$B${ws.max_row}")

    ws.append([])
    ws.append(["Trip band from (minutes)", "Penalty", "Trip length"])
    first = ws.max_row + 1
    lo = 0
    for band in cfg["scoring"]["trip_bands"]:
        ws.append([lo, band["penalty"], band["trip"]])
        ws.cell(row=ws.max_row, column=1).fill = INPUT_FILL
        ws.cell(row=ws.max_row, column=2).fill = INPUT_FILL
        lo = band["max_min"]
    last = ws.max_row
    _name(wb, "BandFrom", f"Settings!$A${first}:$A${last}")
    _name(wb, "BandPenalty", f"Settings!$B${first}:$B${last}")
    _name(wb, "BandTrip", f"Settings!$C${first}:$C${last}")
    ferry_floor = [b["trip"] for b in cfg["scoring"]["trip_bands"]].index(cfg["scoring"]["ferry_min_trip"]) + 1
    ws.append(["Ferry venues: minimum band", ferry_floor, "band number (3 = long weekend)"])
    _name(wb, "FerryBand", f"Settings!$B${ws.max_row}")


def _hav(lat: str, lon: str, lat0: str, lon0: str) -> str:
    return (f"2*6371*ASIN(SQRT(SIN(RADIANS({lat}-{lat0})/2)^2+COS(RADIANS({lat0}))*COS(RADIANS({lat}))"
            f"*SIN(RADIANS({lon}-{lon0})/2)^2))")


COLS = [  # (header, width, python key or None for formula)
    ("Rank", 6), ("Venue", 30), ("Country", 12), ("Region", 8), ("Hub", 24), ("Type", 16),
    ("Status", 14), ("Tier", 15), ("Score /10", 8), ("E-MTB fit", 9), ("Ferry", 6), ("No drive", 7),
    ("Lat", 9), ("Lon", 9), ("Airport", 26), ("Transfer min", 9), ("Drive adj", 8), ("Fly adj", 8),
    ("Straight km", 9), ("Road miles", 8), ("Drive min", 8), ("Fly min", 8), ("Mode", 10), ("Minutes", 8),
    ("Band", 6), ("Trip length", 20), ("Penalty", 8), ("Fit adj", 7), ("Priority", 8),
    ("Best for", 28), ("Bike hire", 8), ("Uplift", 14), ("E-bike rules", 28), ("Website", 30),
]


def _glossary(wb: Workbook, venues: list[dict[str, Any]]) -> None:
    ws = wb.create_sheet("Ranked Glossary", 0)
    _header(ws, [c[0] for c in COLS], [c[1] for c in COLS])
    col = {name: get_column_letter(i) for i, (name, _) in enumerate(COLS, 1)}
    n_last = len(venues) + 1
    for r, v in enumerate(venues, start=2):
        c = {k: f"{col[k]}{r}" for k in col}
        active = bool(v["act"]) and v["sc"] is not None
        uk = v["reg"] == "UK"
        straight = _hav(c["Lat"], c["Lon"], "OriginLat", "OriginLon") if uk else _hav(c["Lat"], c["Lon"], "CalaisLat", "CalaisLon")
        miles = f"=UkMiA+UkMiB*{c['Straight km']}" if uk else f"=EuRoad*{c['Straight km']}/1.609344"
        drive = (f"=IF({c['No drive']}=1,\"\",UkMinC+UkMinD*{c['Road miles']}+{c['Drive adj']})" if uk else
                 f"=IF({c['No drive']}=1,\"\",(EuFolk+EuTunnel+EuRoad*{c['Straight km']}/EuSpeed)*60*(1+EuBuffer)+{c['Drive adj']})")
        fly = (f"=IF(OR(FlyOn=0,{c['Transfer min']}=\"\"),\"\",(FlyTo+FlyAirport+"
               f"{_hav(c['Lat'], c['Lon'], 'AirLat', 'AirLon')}/FlyCruise+FlyTaxi+FlyArrive)*60+{c['Transfer min']}+{c['Fly adj']})")
        mode = (f"=IF({c['No drive']}=1,\"Fly & hire\",IF(AND({c['Fly min']}<>\"\",{c['Drive min']}>FlyMinDrive*60,"
                f"{c['Fly min']}<{c['Drive min']}),\"Fly & hire\",\"Drive\"))")
        row = [
            f"=IF({c['Priority']}=\"\",\"\",RANK({c['Priority']},${col['Priority']}$2:${col['Priority']}${n_last}))",
            v["n"], v["ctry"], v["reg"], v["hub"], v["type"], v["st"], v["tier"],
            v["sc"], v["fit"], 1 if v.get("ferry") else 0, 1 if v.get("no_drive") else 0,
            v["lat"], v["lon"], v.get("ap", ""), transfer_minutes(v.get("ap", "")) if v.get("ap") else "",
            v.get("drive_adj", 0), v.get("fly_adj", 0),
            "=" + straight, miles, drive, fly, mode,
            f"=IF({c['Mode']}=\"Fly & hire\",{c['Fly min']},{c['Drive min']})",
            (f"=IF({c['Ferry']}=1,MAX(MATCH({c['Minutes']},BandFrom,1),FerryBand),MATCH({c['Minutes']},BandFrom,1))"
             if active else ""),
            f"=INDEX(BandTrip,{c['Band']})" if active else "—",
            f"=INDEX(BandPenalty,{c['Band']})" if active else "",
            f"=IFERROR(VLOOKUP({c['E-MTB fit']},FitTable,2,FALSE),0)" if active else "",
            f"=ROUND({c['Score /10']}+{c['Fit adj']}-{c['Penalty']},2)" if active else "",
            v.get("best", ""), v.get("hire", ""), v.get("up", ""), v.get("ebp", ""), v.get("link", ""),
        ]
        ws.append(row)
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLS))}{n_last}"
    tier_col = col["Tier"]
    for text, colour in [("Bucket list", "2B2B2B"), ("Must ride", "F4C7C3"), ("Worth the trip", "C9DAF8"),
                         ("Good if passing", "D9EAD3")]:
        ws.conditional_formatting.add(
            f"{tier_col}2:{tier_col}{n_last}",
            CellIsRule(operator="equal", formula=[f'"{text}"'], fill=PatternFill("solid", fgColor=colour),
                       font=Font(color="FFFFFF" if text == "Bucket list" else "000000")),
        )


def _hubs(wb: Workbook) -> None:
    ws = wb.create_sheet("Trip Hubs")
    _header(ws, ["Rank", "Hub", "Region", "Hub score", "Trip length", "Itinerary", "Premier Inn bases"],
            [6, 30, 8, 9, 20, 80, 50])
    for name, h in sorted(load("hubs").items(), key=lambda kv: kv[1]["rank"]):
        ws.append([h["rank"], name, h["reg"], h["pri"], h["trip"], h["itin"], h["pis"]])
        ws.cell(row=ws.max_row, column=6).alignment = Alignment(wrap_text=True, vertical="top")


def _routes(wb: Workbook) -> None:
    ws = wb.create_sheet("Local Routes")
    _header(ws, ["Route", "Level", "Miles", "Climb m", "High m", "% planned", "Hours", "Why", "Watch for"],
            [26, 9, 7, 8, 7, 9, 7, 70, 50])
    for r in load("local")["routes"]:
        ws.append([r["n"], r["lvl"], r["mi"], r["asc"], r["hi"], r["new"], r["hrs"], r["why"], r["warn"]])


def build_workbook(cfg: dict[str, Any], path: Path) -> Path:
    venues = compute_venues(cfg, load("venues"))
    venues.sort(key=lambda v: (v["rk"] is None, v["rk"] or 0, -(v["sc"] or 0), v["n"]))
    wb = Workbook()
    wb.remove(wb.active)
    _glossary(wb, venues)
    _hubs(wb)
    _routes(wb)
    _settings(wb, cfg)
    wb.calculation.fullCalcOnLoad = True
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
