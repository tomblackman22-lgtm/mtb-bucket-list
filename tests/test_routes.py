import pytest

from mtbquest.geo import decode_polyline, haversine_m
from mtbquest.routes import ascent_with_hysteresis, route_stats, trim_to_public_anchor


def test_decode_polyline_reference_example():
    # Google's documented example
    pts = decode_polyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@")
    assert pts == [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]


def test_ascent_ignores_gps_jitter():
    flat_but_noisy = [10, 12, 9, 13, 10, 12, 11]
    assert ascent_with_hysteresis(flat_but_noisy) == 0
    assert ascent_with_hysteresis([0, 10, 5, 20]) == 25


def test_route_stats_counts_new_share():
    pts = [[51.0, 0.0, 0], [51.01, 0.0, 10], [51.02, 0.0, 20]]  # two ~1.1 km legs
    s = route_stats(pts, [0, 0, 1])
    assert s.new_pct == 50
    assert s.ascent_m == 20


def _loop():
    # out along a line from a "private" point, round, and back
    out = [[51.40 + i * 0.002, 0.50, 0] for i in range(20)]
    back = [[51.44 - i * 0.002, 0.52, 0] for i in range(21)]
    return out + back


def test_trim_cuts_both_ends_outside_the_zone():
    pts = _loop()
    zone = (51.40, 0.51)
    start, end = trim_to_public_anchor(pts, anchor=(51.43, 0.50), zone_centre=zone, zone_radius_m=1500)
    assert start > 0 and end < len(pts) - 1
    assert all(haversine_m(*zone, p[0], p[1]) >= 1500 for p in pts[start : end + 1])


def test_trim_refuses_a_route_that_crosses_the_zone():
    pts = _loop()
    pts.insert(25, [51.40, 0.51, 0])  # a mid-route point inside the zone
    with pytest.raises(ValueError):
        trim_to_public_anchor(pts, anchor=(51.43, 0.50), zone_centre=(51.40, 0.51), zone_radius_m=1500)
