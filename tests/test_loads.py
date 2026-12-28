"""Loads against hand calculations (ASCE 7-16)."""

import math

import pytest

from canopy import geometry, loads, params


def test_velocity_pressure_hand(p, g):
    w = loads.wind(p, g)
    # Kz below 15 ft, Exposure C: 2.01 (15/900)^(2/9.5); qh = 0.00256 Kz Kzt Kd Ke V^2
    kz = 2.01 * (15 / 900) ** (2 / 9.5)
    assert w.kz == pytest.approx(kz, rel=1e-3)
    assert w.qh_psf == pytest.approx(0.00256 * kz * 1.0 * 0.85 * 1.0 * 115**2, rel=1e-3)
    assert w.qh_psf == pytest.approx(24.4, abs=0.1)


def test_free_roof_coefficients_interpolate_between_table_rows(p, g):
    # Fig. 27.3-4, gamma = 0, clear flow, case A: 22.5 deg (-1.5, -1.6), 30 deg (-1.8, -1.8).
    # The design tilt is 22.5 deg, a table row; 25 deg (the tilt until review round 4) checks the interpolation.
    assert p.layout.tilt_deg == 22.5
    pat = {q.name: q for q in loads.wind(p, g).patterns}
    assert pat["W0CA"].cnw == pytest.approx(-1.5) and pat["W0CA"].cnl == pytest.approx(-1.6)
    assert len(pat) == 8  # two directions x clear/obstructed x cases A/B
    p25 = params.load(**{"layout.tilt_deg": 25})
    pat = {q.name: q for q in loads.wind(p25, geometry.build(p25)).patterns}
    assert pat["W0CA"].cnw == pytest.approx(-1.5 + (2.5 / 7.5) * (-1.8 + 1.5))
    assert pat["W0CA"].cnl == pytest.approx(-1.6 + (2.5 / 7.5) * (-1.8 + 1.6))


def test_wind_pressure_is_qh_g_cn(p, g):
    w = loads.wind(p, g)
    for q in w.patterns:
        assert q.pw_psf == pytest.approx(w.qh_psf * p.design_criteria.gust_factor * q.cnw)


def test_snow_hand(p, g):
    s = loads.snow(p, g)
    assert s.pf_psf == pytest.approx(0.7 * 1.0 * 1.2 * 1.0 * 20)  # 16.8 psf, Ce = 1.0 (sheltered by the tree line)
    assert s.ps_psf == pytest.approx(s.pf_psf)  # no slope reduction taken


def test_dead_load(p, g):
    d = loads.dead(p, g)
    assert d.panels_lb == pytest.approx(20 * p.panel.weight_lb)
    assert 2.0 < d.psf < 3.0


def test_combinations_cover_every_pattern(p, g):
    names = [c.name for c in loads.combinations(loads.wind(p, g))]
    for pat in ("W0CA", "W0OB", "W180CA", "W180OB"):
        assert f"D+0.6{pat}" in names and f"0.6D+0.6{pat}" in names and f"D+0.45{pat}+0.75S" in names
    assert "D+S" in names
    for pat in ("WE+", "WE-", "WW+", "WW-"):  # wind along the canopy, roof pressure down or up
        assert f"D+0.6{pat}" in names and f"0.6D+0.6{pat}" in names and f"D+0.45{pat}+0.75S" in names


def test_east_west_wind_uses_force_coefficients_not_the_minimum(p, g):
    w = loads.wind(p, g)
    c = p.design_criteria
    assert w.ew_lateral_lb == w.ew_cf_lb > 3 * w.ew_min_lb
    posts = next(q for q in w.ew_parts if q.name == "posts")
    hand_area = 8 * (g.z_post_s_top + g.z_post_n_top) / 2 / 12 * 7.5 / 12
    assert posts.area_ft2 == pytest.approx(hand_area)
    assert posts.force_lb == pytest.approx(w.qh_psf * c.gust_factor * c.ew_cf_member * hand_area)
    # roof pressure for wind along the canopy: worst within h of the windward end, falling with distance
    west_end, east_end = -g.array_w / 2 + 1, g.array_w / 2 - 1
    assert loads.ew_roof_pressure(w, g, "WE-", west_end) == pytest.approx(w.qh_psf * c.gust_factor * -1.2)
    assert loads.ew_roof_pressure(w, g, "WE-", east_end) == pytest.approx(w.qh_psf * c.gust_factor * -0.6)
    assert loads.ew_roof_pressure(w, g, "WW+", east_end) == pytest.approx(w.qh_psf * c.gust_factor * 0.8)


def test_wind_resultants_have_the_right_sense(p, g):
    res = {r.name: r for r in loads.summary(p, g).resultants}
    assert res["W0CA"].vertical_lb > 0 and res["W180CA"].vertical_lb < 0  # wind on the high edge lifts
    th = math.radians(p.layout.tilt_deg)
    r = res["W0CA"]
    assert abs(r.horizontal_lb / r.vertical_lb) == pytest.approx(math.tan(th), rel=1e-6)
