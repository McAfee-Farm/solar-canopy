"""The plan on steel posts (canopy/steel.py): results on file are current, statics balance, parts fit, lists agree with the model."""

import csv
import itertools
import math

import pytest

from canopy import steel, steel_doc


@pytest.fixture(scope="module")
def design():
    p, c = steel.inputs()
    return p, c, steel.geometry(p, c)


@pytest.fixture(scope="module")
def result():
    return steel.case(steel.CASES[0])


def stored(name):
    return list(csv.DictReader((steel.OUT / name).open()))


def test_every_check_of_the_design_is_within_its_limit(result):
    over = [(r["item"], r["check"], r["ratio"]) for r in result["rows"] if r["ratio"] > 1.0]
    assert not over


def test_the_checks_on_file_are_those_of_the_current_inputs(result):
    rows = stored("checks.csv")
    assert len(rows) == len(result["rows"])
    for a, b in zip(rows, result["rows"]):
        assert (a["item"], a["check"]) == (b["item"], b["check"])
        assert float(a["ratio"]) == pytest.approx(b["ratio"], rel=2e-4), a["check"]


def test_clear_height_and_post_positions(design):
    _p, c, g = design
    assert g.pt(0, -g.beam_d / 2)[1] == pytest.approx(c.layout.clear_height_in)
    assert g.pt(0, -g.beam_d / 2)[1] == min(g.pt(u, h)[1] for u in (0, g.length) for h in (-g.beam_d / 2, g.beam_d / 2))
    run = g.seat["N"][0] - g.seat["S"][0]
    assert run == pytest.approx((g.length - 2 * c.layout.post_from_beam_end_in) * math.cos(math.radians(c.layout.tilt_deg)))


def test_angles_stay_clear_of_the_saddles(design):
    """Side plates and angles both lie on the sides of the sloped beam."""
    _, c, g = design
    for mark, post in itertools.product(g.cross_u, g.post_u.values()):
        corner = mark - g.cross_w / 2
        assert corner - c.clip.leg_in >= post + c.saddle.seat_along_in / 2 or corner <= post - c.saddle.seat_along_in / 2, (mark, post)


def test_bolts_keep_their_distances(design):
    _, c, g = design
    q, s = c.clip, c.saddle
    d = q.bolt_dia_in
    a, b = q.beam_bolts_below_top_in
    assert b - a >= 4 * d and a >= 4 * d and g.beam_d - b >= 1.5 * d  # NDS Tables 12.5.1C, D
    assert g.cross_d - q.cross_bolt_above_in >= 1.5 * d and q.cross_bolt_above_in >= 4 * d
    assert q.above_beam_in - q.cross_bolt_above_in >= 1.25 * d
    below_in_angle = q.length_in - q.above_beam_in
    assert below_in_angle - b >= 1.25 * d  # steel edge
    assert s.bolts_along[1] - s.bolts_along[0] >= 4 * s.bolt_dia_in
    assert g.beam_d - s.bolt_above_seat_in >= 1.5 * s.bolt_dia_in and s.bolt_above_seat_in >= 4 * s.bolt_dia_in


def test_lists_agree_with_the_solids(design):
    p, c, g = design
    qn = steel.quantities(p, c, g)
    n = p.layout.modules
    count = {}
    for q in steel_doc.parts(p, c, g):
        count[q.role] = count.get(q.role, 0) + 1
    assert count["post"] * n == qn.posts == count["pier"] * n
    items = {r["item"]: float(r["quantity"]) for r in stored("bom.csv")}
    assert items["South post with its saddle"] + items["North post with its saddle"] == qn.posts
    assert items["Angle for the crossbeams"] == 2 * qn.joints == 2 * n * len(g.post_x) * len(g.cross_u)
    assert {r["part"]: int(r["count"]) for r in stored("cut_list.csv")} == {q["part"]: q["count"] for q in qn["cut"]}
    assert max(q["length_in"] for q in qn["cut"] if q["section"] == c.layout.crossbeam) <= 240
    assert qn.total == sum(float(r["cost_usd"]) for r in stored("bom.csv"))


def test_pole_formula_against_a_separate_calculation(design, result):
    """IBC 1807.3.2.1 written out: d = A/2 (1 + sqrt(1 + 4.36 h / A)), A = 2.34 P / (S1 b), S1 = twice the table value at a third of the depth."""
    p, c, _g = design
    row = next(r for r in result["rows"] if r["check"] == "depth, soil pressure doubled")
    need = []
    for rx, _ry, rz, mx, mz in result["reactions"][row["combo"]].values():
        push, moment = math.hypot(rx, rz), math.hypot(mx, mz) / 12
        h, b = c.pier.projection_in / 12 + moment / push, c.pier.dia_in / 12
        d = 5.0
        for _ in range(200):
            a = 2.34 * push / (2 * p.foundation.soil_lateral_psf_per_ft * d / 3 * b)
            d = a / 2 * (1 + math.sqrt(1 + 4.36 * h / a))
        need.append(d)
    assert max(need) == pytest.approx(row["demand"], rel=0.005)


def test_the_depth_holds_when_the_soil_helps_less(design, result):
    """Every soil case is within the depth drawn. The first is the pole formula with the plain table value, solved here on its own."""
    p, c, _g = design
    soil, d = result["info"]["soil"], c.pier.depth_in / 12
    assert max(soil.values()) <= d
    row = next(r for r in result["rows"] if r["check"] == "depth, soil pressure doubled")
    assert row["demand"] < min(soil.values())
    need = []
    for r in result["reactions"].values():
        for rx, _ry, rz, mx, mz in r.values():
            push, h = math.hypot(rx, rz), c.pier.projection_in / 12 + math.hypot(mx, mz) / 12 / max(math.hypot(rx, rz), 1)
            lo, hi = 0.5, 20.0
            for _ in range(60):
                m = (lo + hi) / 2
                a = 2.34 * push / (p.foundation.soil_lateral_psf_per_ft * m / 3 * c.pier.dia_in / 12)
                lo, hi = (m, hi) if a > 1e-9 and a / 2 * (1 + math.sqrt(1 + 4.36 * h / a)) > m else (lo, m)
            need.append(hi)
    assert max(need) == pytest.approx(soil["without the code's doubled soil pressure"], rel=0.005)


def test_reactions_balance_the_loads(design, result):
    """Dead load adds up to the parts' weights and pushes no way sideways; an east-west wind gives back its whole push."""
    p, c, g = design
    total = lambda combo, k: sum(v[k] for v in result["reactions"][combo].values())
    qn = steel.quantities(p, c, g)
    above = [z - g.z_pier_top for z in g.post_top.values()]
    weight = result["dead_psf"] * g.area_ft2 + 3 * qn.beam_lb + 8 * qn.cross_lb + 3 * sum(above) / 12 * c.post.weight_plf
    assert total("D", 1) == pytest.approx(weight, rel=0.08)  # saddles and angles are a few percent
    assert abs(total("D", 0)) < 1 and abs(total("D", 2)) < 1
    assert abs(total("0.6D+0.6WE-", 0)) == pytest.approx(0.6 * result["ew_drag_lb"], rel=0.01)
