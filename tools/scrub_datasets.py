"""One-off: turn the recovered datasets into public input data (owner-only run).

Reads source_artifact/extracted/*.json (git-ignored) and writes data/processed/*.json.

* venues.json  - researched facts only. Everything derived from the old private origin
                 (road miles, drive/fly minutes, mode, trip length, priority, rank) is
                 dropped: the pipeline recomputes it from config.yaml's public origin.
                 Each venue keeps ``drive_adj``/``fly_adj``: formula-vs-routed calibration
                 in minutes (ferries, estuaries, road quirks), independent of the origin.
* premier.json, hubs.json, places.json, pois.json, land.json - copied, checked.

It also prints a fidelity report: the rebuilt models run from the OLD origin, compared
with the numbers the original map showed.
"""
from __future__ import annotations

import copy
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mtbquest.config import load_config  # noqa: E402
from mtbquest.scoring import priority, trip_band  # noqa: E402
from mtbquest.travel import travel_for  # noqa: E402

SRC = ROOT / "source_artifact" / "extracted"
OUT = ROOT / "data" / "processed"
DERIVED = {"mi", "dmin", "fmin", "mins", "mode", "trip", "pri", "rk"}


# First-person phrasing from the original personal list -> neutral public wording.
# Applied to every dataset as plain string replacements.
TEXT_FIXES = [
    ("Hopwas Woods (your 'Hopwood')", "Hopwas Woods"),
    ("Your closest quality venue.", "The closest quality venue to the Medway towns."),
    (" – 45 mins from home", ""),
    ("45 mins from home", "under an hour from the Medway towns"),
    (", 15 mins from home", ""),
    (" 20 mins from home", ""),
    ("Local woods 10 mins from home", "Local woods near Rochester"),
    ("Only worth it because it's on your doorstep", "Only worth it for riders based nearby"),
]


def load(name: str):
    text = (SRC / f"{name}.json").read_text(encoding="utf-8")
    for old, new in TEXT_FIXES:
        text = text.replace(json.dumps(old, ensure_ascii=False)[1:-1], json.dumps(new, ensure_ascii=False)[1:-1])
    return json.loads(text)


def write(name: str, value) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(
        json.dumps(value, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n"
    )


def main() -> int:
    cfg = load_config()
    lat, lon = ((ROOT / ".private/home.txt").read_text(encoding="utf-8").strip().split(",") + [""])[:2]
    old = copy.deepcopy(cfg)
    old["origin"].update(lat=float(lat), lon=float(lon))

    venues = []
    for v in load("V"):
        pub = {k: val for k, val in v.items() if k not in DERIVED}
        if v["reg"] == "Europe" and not v["dmin"]:
            pub["no_drive"] = True  # the original's NOT_DRIVABLE list
        base = travel_for(old, pub)  # formula only, no calibration yet
        if v["dmin"]:
            pub["drive_adj"] = v["dmin"] - base.drive_min
        if v["fmin"] and base.fly_min is not None:
            pub["fly_adj"] = v["fmin"] - base.fly_min
        venues.append(pub)

    # --- fidelity report: rebuilt models from the OLD origin vs the original numbers ---
    d_err, f_err, mode_ok, trip_ok, pri_err = [], [], 0, 0, []
    for v, pub in zip(load("V"), venues):
        t = travel_for(old, pub)
        if v["dmin"]:
            d_err.append(t.drive_min - v["dmin"])
        if v["fmin"] and t.fly_min:
            f_err.append(t.fly_min - v["fmin"])
        mode_ok += t.mode == v["mode"]
        if v["act"] and v["sc"] is not None and v["pri"] is not None:
            trip_ok += trip_band(old, t.minutes, bool(v["ferry"]))["trip"] == v["trip"]
            pri_err.append(abs(priority(old, v["sc"], v["fit"], t.minutes, bool(v["ferry"])) - v["pri"]))
    n_act = len(pri_err)
    print(f"drive minutes: median error {statistics.median(d_err):+.0f}, "
          f"90% within ±{sorted(map(abs, d_err))[int(.9 * len(d_err))]:.0f} min (n={len(d_err)})")
    print(f"fly minutes:   median error {statistics.median(f_err):+.0f}, max ±{max(map(abs, f_err)):.0f} min (n={len(f_err)})")
    print(f"mode agrees:   {mode_ok}/{len(venues)}   trip length agrees: {trip_ok}/{n_act}   "
          f"priority exact: {sum(e < 0.01 for e in pri_err)}/{n_act}")

    write("venues", venues)
    write("premier", load("PI"))
    write("hubs", load("HUBS"))
    write("places", load("PLACES"))
    write("pois", load("POIS"))
    write("land", load("LAND"))
    print(f"wrote {len(venues)} venues and 5 other datasets to data/processed/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
