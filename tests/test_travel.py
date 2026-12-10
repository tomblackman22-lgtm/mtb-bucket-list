import pytest

from mtbquest.config import load_config
from mtbquest.travel import europe_drive, transfer_minutes, travel_for

CFG = load_config()


@pytest.mark.parametrize(
    "note, minutes",
    [
        ("GVA (Geneva) – ~1h15 transfer", 75),
        ("INN (Innsbruck) – ~1h transfer", 60),
        ("FNC (Funchal) – ~25m transfer", 25),  # regression: '~45m' style was once missed
        ("EDI (Edinburgh) – ~45 min transfer", 45),
        ("", None),
        ("no airport", None),
    ],
)
def test_transfer_minutes(note, minutes):
    assert transfer_minutes(note) == minutes


def test_europe_drive_formula():
    # 115 km/h over 1.18x the straight line from Calais, plus 2 h to cross, plus 15 %
    miles, minutes = europe_drive(CFG, *CFG["europe_drive"]["calais"])
    assert miles == 0
    assert minutes == pytest.approx(120 * 1.15)


def _venue(**kw):
    base = {"reg": "Europe", "lat": 46.0, "lon": 8.0, "ap": "", "drive_adj": 0, "fly_adj": 0}
    return base | kw


def test_drives_when_no_airport():
    t = travel_for(CFG, _venue())
    assert t.mode == "Drive" and t.fly_min is None and t.minutes == t.drive_min


def test_flies_only_when_drive_is_long_and_flying_is_quicker():
    far = travel_for(CFG, _venue(ap="XXX – ~30m transfer"))
    assert far.drive_min > 7 * 60 and far.fly_min < far.drive_min
    assert far.mode == "Fly & hire"


def test_short_drive_never_flies_even_if_flight_looks_quicker():
    # The Belgium bug: a 5 h drive must stay a drive, whatever the flight time.
    near = travel_for(CFG, _venue(lat=50.85, lon=4.35, ap="BRU – ~30m transfer", fly_adj=-300))
    assert near.drive_min < 7 * 60
    assert near.fly_min < near.drive_min
    assert near.mode == "Drive"


def test_not_drivable_venues_fly():
    t = travel_for(CFG, _venue(lat=32.7, lon=-16.9, ap="FNC (Funchal) – ~25m transfer", no_drive=True))
    assert t.mode == "Fly & hire" and t.drive_min is None and t.minutes == t.fly_min


def test_calibration_is_added():
    plain = travel_for(CFG, {"reg": "UK", "lat": 51.19, "lon": -0.445, "ap": ""})
    adj = travel_for(CFG, {"reg": "UK", "lat": 51.19, "lon": -0.445, "ap": "", "drive_adj": 12})
    assert adj.drive_min - plain.drive_min == 12
