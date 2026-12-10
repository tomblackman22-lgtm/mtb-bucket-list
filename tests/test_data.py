"""Invariants of the published data (data/processed/)."""
from mtbquest.config import load_config
from mtbquest.export import compute_venues, load
from mtbquest.geo import haversine_m

CFG = load_config()
DERIVED = {"mi", "dmin", "fmin", "mins", "mode", "trip", "pri", "rk"}


def test_venues_hold_facts_not_derived_travel():
    venues = load("venues")
    assert len(venues) == 390
    assert not DERIVED & set().union(*venues), "derived fields belong to the build, not the data"


def test_every_active_venue_gets_a_rank_and_trip():
    out = compute_venues(CFG, load("venues"))
    active = [v for v in out if v["act"] and v["sc"] is not None]
    assert len(active) == 381
    assert all(v["rk"] >= 1 and v["trip"] != "—" for v in active)
    assert min(v["rk"] for v in active) == 1


def test_known_ranking_from_public_origin():
    top = sorted((v for v in compute_venues(CFG, load("venues")) if v["rk"]), key=lambda v: v["rk"])
    assert top[0]["n"] == "BikePark Wales"
    surrey = next(v for v in top if v["n"].startswith("Surrey Hills"))
    assert surrey["trip"] == "Day trip (0 nights)" and surrey["mode"] == "Drive"


def test_local_routes_start_and_end_at_the_public_anchor():
    local = load("local")
    a = local["anchor"]
    for r in local["routes"]:
        first, last = r["pts"][0], r["pts"][-1]
        assert haversine_m(a["lat"], a["lon"], first[0], first[1]) < 50, r["id"]
        assert haversine_m(a["lat"], a["lon"], last[0], last[1]) < 150, r["id"]
        assert len(r["pts"]) == len(r["nw"])


def test_route_text_is_public_wording():
    for r in load("local")["routes"]:
        text = " ".join([r["why"], r["warn"], *r["sec"]]).lower()
        for word in ("home", "your ", "strava", "you "):
            assert word not in text, (r["id"], word)
