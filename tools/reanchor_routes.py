"""Re-anchor the local routes to a public car park (one-off, run by the owner only).

Inputs (both git-ignored, never published):
  source_artifact/extracted/LOCAL.json   routes recovered from the original map
  .private/home.txt                      "lat,lon" centre of the privacy zone

Output: data/processed/local.json - public, privacy-safe routes.

Method
  1. Join each loop at the point nearest the public anchor (Lower Upnor Car Park).
  2. Follow the original ridden/planned track.
  3. Leave the track before it enters the privacy zone, stepping back a further
     *secret-random* distance so the leave points do not sit on a circle whose
     centre could be solved for (the classic Strava privacy-zone weakness).
  4. Route the gap back to the car park with BRouter (OSM, mtb profile), with a
     no-go circle around the PUBLIC Hoo village centre so the link cannot pass
     the house. Only public coordinates are ever sent to BRouter.
  5. Recompute distance, climbing and new-vs-ridden share; fail if anything
     lands inside the privacy zone.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mtbquest.geo import haversine_m  # noqa: E402
from mtbquest.routes import route_stats, trim_to_public_anchor  # noqa: E402

ANCHOR = {"name": "Lower Upnor Car Park", "lat": 51.41332, "lon": 0.53304}  # OSM way 23190100
NOGO_CENTRE = (51.4175, 0.566)  # Hoo village centre - a public place label
ZONE_RADIUS_M = 1100   # cut the track here on the way home
SAFE_RADIUS_M = 800    # nothing published may come closer than this
BROUTER = "https://brouter.de/brouter"
CACHE = ROOT / "source_artifact" / "brouter_cache"

# Public wording. Rewritten from the originals: no first-person history, no ride dates.
TEXT = {
    "cockham-laps": {
        "why": "Short, hard session: three runs down the Upnor descent and back up the Cockham Woods climb, then the Chattenden singletrack. Best for building skill and fitness per mile.",
        "sec": [
            "Lower Upnor Car Park → Cockham Woods",
            "Laps ×3 · Upnor descent (518 m, roots) ↔ Cockham climb (479 m, 10% avg, 19% max)",
            "Chattenden singletrack loops (tight and twisty)",
            "Back to Lower Upnor (planned link)",
        ],
        "warn": "Cockham is clay. From Nov to Mar it is unrideable after rain.",
    },
    "woods-classic": {
        "why": "Every wooded section on the peninsula with no flat filler: Cockham, Upnor, Chattenden, the High Halstow ridge and the Ropers Lane descent.",
        "sec": [
            "Lower Upnor Car Park → Cockham Woods → Upnor descent → Cockham climb",
            "Chattenden singletrack loops",
            "Tank Rd / Lochat Rd fast gravel → pinch gate climb (~60 m, highest point)",
            "High Halstow ridge → Ropers Lane descent → back to Lower Upnor (planned link)",
        ],
        "warn": "Lodge Hill / Chattenden is ex-MoD land with informal access. Check current access before riding.",
    },
    "peninsula-ridges": {
        "why": "The Woods Classic plus an out-and-back to the far east of the peninsula (the Kingsnorth and Hoo marsh loop). Adds easy, fast miles at the end.",
        "sec": [
            "As Hoo Woods Classic to Ropers Lane",
            "Ropers Lane junction → east past Kingsnorth",
            "Back to Ropers Lane, then to Lower Upnor (planned link)",
        ],
        "warn": "The eastern section is flat and exposed. Ride it into the wind first.",
    },
    "hoo-xl": {
        "why": "Same eastern section as Peninsula Ridges, but it returns along the Hoo sea wall instead of retracing. Almost all of it is previously ridden ground.",
        "sec": [
            "As Hoo Woods Classic to Ropers Lane",
            "East to the Kingsnorth loop",
            "South along the Hoo sea wall (flat, gravel and grass)",
            "Back to Lower Upnor (planned link)",
        ],
        "warn": "The sea wall is muddy in winter. Some sections are footpath only, so ride slowly or push.",
    },
    "cliffe-cooling": {
        "why": "Adds the north-west of the peninsula: Cliffe Woods, Cliffe village, Cooling Castle and the climb back up to the High Halstow ridge. Low tech, big views over the Thames marshes.",
        "sec": [
            "Lower Upnor → Cockham → Chattenden singletrack → Lochat Rd",
            "NEW · Lochat Rd → Cliffe Woods → Cliffe (lanes and tracks)",
            "NEW · Cliffe → Cooling (castle gatehouse) → climb to High Halstow ridge",
            "Ridge east → Kingsnorth loop → sea wall → back to Lower Upnor (planned link)",
        ],
        "warn": "New sections were planned with an MTB router on OpenStreetMap, not ridden. Expect some lane riding, and check gates on the day.",
    },
    "darnley": {
        "why": "The best real woodland riding within pedalling range. Over the Medway to Ranscombe, then the Darnley Trail through Cobham Park, Jeskyns, Ashenbank and Shorne Woods, back via Higham and Cliffe Woods. Doubles the climbing of any peninsula loop.",
        "sec": [
            "Lower Upnor Car Park → Upnor",
            "NEW · Upnor → Frindsbury → Strood → Cuxton (roads and cycle paths)",
            "NEW · Ranscombe → Cobham Park / Darnley Mausoleum → Jeskyns (Darnley Trail, graded Hard)",
            "NEW · Jeskyns → Ashenbank Wood → Shorne Woods (two steep pitches)",
            "NEW · Shorne → Higham → Cliffe Woods",
            "Chattenden singletrack → back to Lower Upnor (planned link)",
        ],
        "warn": "The router approximates the Darnley Trail, so follow the waymarkers over the GPX in the woods. Ranscombe and Cobham sit in an SSSI: stay on the bridleways.",
    },
    "grand-tour": {
        "why": "The Darnley Trail Raid, but from Chattenden it takes the long way back over the High Halstow ridge and down Ropers Lane. Every wooded area from Shorne to High Halstow in one ride.",
        "sec": [
            "As Darnley Trail Raid to the Chattenden singletrack",
            "Tank Rd / Lochat Rd → pinch gate climb → High Halstow ridge",
            "Ropers Lane descent → back to Lower Upnor (planned link)",
        ],
        "warn": "E-bike battery: about 30 mi and 700 m of climbing. Use the lower assist modes on road sections.",
    },
}


def secret_offset_m(route_id: str, secret: bytes) -> float:
    """250-1200 m, deterministic for the owner, unpredictable without .private/."""
    h = hashlib.sha256(secret + route_id.encode()).digest()
    return 250 + (int.from_bytes(h[:4], "big") / 2**32) * 950


def brouter_link(a: tuple[float, float], b: tuple[float, float], nogo_r: int) -> list[list[float]]:
    CACHE.mkdir(parents=True, exist_ok=True)
    key = f"{a[0]:.5f}_{a[1]:.5f}_{b[0]:.5f}_{b[1]:.5f}_{nogo_r}"
    cached = CACHE / f"{key}.json"
    if cached.exists():
        data = json.loads(cached.read_text(encoding="utf-8"))
    else:
        url = (
            f"{BROUTER}?lonlats={a[1]},{a[0]}|{b[1]},{b[0]}&profile=mtb&alternativeidx=0"
            f"&format=geojson&nogos={NOGO_CENTRE[1]},{NOGO_CENTRE[0]},{nogo_r}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "mtb-quest-map/1.0"})
        data = json.load(urllib.request.urlopen(req, timeout=60))
        cached.write_text(json.dumps(data), encoding="utf-8")
        time.sleep(1)  # be polite to the public server
    coords = data["features"][0]["geometry"]["coordinates"]
    return [[round(c[1], 5), round(c[0], 5), round(c[2], 1) if len(c) > 2 else None] for c in coords]


def main() -> int:
    src = json.loads((ROOT / "source_artifact/extracted/LOCAL.json").read_text(encoding="utf-8"))
    secret = (ROOT / ".private/home.txt").read_bytes()
    zone = tuple(float(x) for x in secret.decode().strip().split(",")[:2])
    anchor = (ANCHOR["lat"], ANCHOR["lon"])
    out = []
    for r in src:
        pts, nw = r["pts"], r["nw"]
        start, end = trim_to_public_anchor(pts, anchor, zone, ZONE_RADIUS_M)
        # step back a secret-random distance so leave points are not on a circle
        back, walked = secret_offset_m(r["id"], secret), 0.0
        while end > start + 1 and walked < back:
            walked += haversine_m(pts[end][0], pts[end][1], pts[end - 1][0], pts[end - 1][1])
            end -= 1
        kept, kept_nw = [list(p) for p in pts[start : end + 1]], list(nw[start : end + 1])

        link = None
        for nogo_r in (1300, 1100, 900):
            try:
                cand = brouter_link((kept[-1][0], kept[-1][1]), anchor, nogo_r)
            except Exception as e:  # unreachable start inside the no-go circle etc.
                print(f"  {r['id']}: nogo {nogo_r} m failed ({e})")
                continue
            if min(haversine_m(*zone, p[0], p[1]) for p in cand) >= SAFE_RADIUS_M:
                link = cand
                break
        if link is None:
            raise SystemExit(f"{r['id']}: no safe return link found")
        for p in link:  # links without elevation borrow the last known height
            if p[2] is None:
                p[2] = kept[-1][2]

        start_pt = [anchor[0], anchor[1], kept[0][2]]
        route = [start_pt] + kept + link[1:]
        flags = [1] + kept_nw + [1] * (len(link) - 1)
        closest = min(haversine_m(*zone, p[0], p[1]) for p in route)
        assert closest >= SAFE_RADIUS_M, (r["id"], closest)

        s = route_stats(route, flags)
        out.append({
            "id": r["id"], "n": r["n"], "tag": r["tag"], "lvl": r["lvl"],
            **TEXT[r["id"]],
            "mi": s.miles, "asc": s.ascent_m, "hi": s.high_m, "lo": s.low_m,
            "new": s.new_pct, "hrs": s.hours,
            "pts": route, "nw": flags,
        })
        print(f"{r['id']:17s} {r['mi']:5.1f} -> {s.miles:5.1f} mi | asc {r['asc']}->{s.ascent_m} m | "
              f"new {r['new']}->{s.new_pct}% | link {len(link)} pts | closest {closest:.0f} m")

    dest = ROOT / "data/processed/local.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"anchor": ANCHOR, "routes": out}, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8", newline="\n")
    print(f"wrote {dest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
