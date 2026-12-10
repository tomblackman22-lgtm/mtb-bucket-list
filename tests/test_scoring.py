import pytest

from mtbquest.config import load_config
from mtbquest.export import competition_rank
from mtbquest.scoring import priority, tier_for, trip_band

CFG = load_config()


@pytest.mark.parametrize(
    "minutes, trip, penalty",
    [
        (60, "Day trip (0 nights)", 0.0),
        (149, "Day trip (0 nights)", 0.0),
        (150, "Weekend (1–2 nights)", 0.75),
        (299, "Weekend (1–2 nights)", 0.75),
        (300, "Long weekend (3 nights)", 1.5),
        (479, "Long weekend (3 nights)", 1.5),
        (480, "Trip (4+ nights / ferry)", 2.25),
    ],
)
def test_trip_bands(minutes, trip, penalty):
    band = trip_band(CFG, minutes)
    assert (band["trip"], band["penalty"]) == (trip, penalty)


def test_ferry_is_never_a_day_trip():
    assert trip_band(CFG, 90, ferry=True)["trip"] == "Long weekend (3 nights)"
    assert trip_band(CFG, 600, ferry=True)["trip"] == "Trip (4+ nights / ferry)"


def test_priority_example():
    # Surrey Hills: 8.2/10, great e-bike fit, a day trip -> 8.2 + 0.3 - 0
    assert priority(CFG, 8.2, "Great", 93) == 8.5
    # same venue 8 hours away drops below a closer 7/10 venue
    assert priority(CFG, 8.2, "Great", 500) < priority(CFG, 7.0, "Good", 90)


def test_unknown_fit_is_neutral():
    assert priority(CFG, 7.0, "", 60) == priority(CFG, 7.0, "Good", 60) == 7.0


@pytest.mark.parametrize("score, tier", [(9.6, "Bucket list"), (8.0, "Must ride"), (7.9, "Worth the trip"),
                                         (6.0, "Good if passing"), (5.9, "Local spot")])
def test_tiers(score, tier):
    assert tier_for(CFG, score) == tier


def test_competition_rank_matches_excel():
    assert competition_rank([8.85, 8.5, 7.65, 7.65, 7.55]) == [1, 2, 3, 3, 5]
