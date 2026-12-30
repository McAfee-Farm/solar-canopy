"""Vehicle access (canopy/access.py): hand-worked openings, the table of review round 10, and the tractor on each path."""

import hashlib
import json
import math

import pytest

from canopy import access, geometry, params

WIDE = {"frame.rafter_length_in": 168, "foundation.pier_dia_in": 36, "frame.rafter_blocking_u_in": [43.0, 78.0, 121.0]}
# The review's figures belong to these inputs, whatever design is selected in params.toml.
ROUND10 = {"frame.rafter_length_in": 144, "frame.clear_height_in": 90, "frame.rafter_blocking_u_in": [43.0, 94.0],
           "frame.beam_from_rafter_end_in": 10, "frame.bay_in": 141, "foundation.pier_dia_in": 30, "frame.pier_projection_in": 6, "layout.tilt_deg": 22.5,
           "frame.brace_ns_run_south_in": 40, "frame.brace_ns_run_north_in": 40, "frame.brace_ns_drop_south_in": 38, "frame.brace_ns_drop_north_in": 48,
           "frame.brace_ew_drop_south_in": 38, "frame.brace_ew_drop_north_in": 63}


def variant(**kw):
    p = params.load(**{**ROUND10, **kw})
    return p, geometry.build(p)


@pytest.fixture(scope="module")
def eq():
    return access.load_equipment()


@pytest.fixture(scope="module")
def current():
    return variant()


@pytest.fixture(scope="module")
def tables(eq, current):
    """Rows by (path, vehicle) for the round-10 design and the wide trial, each at 90 and 96 in under the south beam."""
    out = {}
    for name, kw in (("base90", {}), ("base96", {"frame.clear_height_in": 96}), ("wide90", WIDE), ("wide96", {**WIDE, "frame.clear_height_in": 96})):
        out[name] = {(r["path"], r["vehicle"]): r for r in access.rows(*variant(**kw), eq)}
    return out


def one_path(obs, lateral=0, centre=0.0):
    return access.path("test", lateral, centre, obs)


# ---- hand-worked cases ----------------------------------------------------------------------------------------------------
def test_a_single_pair_of_posts():
    """Posts 8 in square at x = -50 and 50: 92 in between faces, so a 60 in vehicle has 32 in and its centreline -16 to 16."""
    obs = [access.box(f"P{i}", "post", (x - 4, -4, 0), (x + 4, 4, 120)) for i, x in enumerate((-50, 50))]
    r = access.corridor(one_path(obs), [(0, 80, 30)])
    assert (r.lo, r.hi, r.room) == pytest.approx((-16, 16, 32))
    assert r.fits and math.isinf(r.overhead) and (r.low_side.id, r.high_side.id) == ("P0", "P1")
    too_wide = access.corridor(one_path(obs), [(0, 80, 46.5)])
    assert too_wide.room == pytest.approx(-1) and not too_wide.fits


def test_steps_at_different_heights_share_one_centreline():
    """A kerb on the left holds the wheels and a bracket on the right holds the cab: each side has its own governing height."""
    obs = [access.box("KERB", "pier", (-60, 0, 0), (-40, 10, 6)), access.box("BRACKET", "post", (30, 200, 70), (60, 210, 100))]
    r = access.corridor(one_path(obs), [(0, 60, 35), (60, 90, 25)])
    assert (r.lo, r.hi) == pytest.approx((-5, 5))  # -40 + 35 and 30 - 25, although the two stand 200 in apart along the path
    assert (r.low_side.id, r.low_side.step, r.high_side.id, r.high_side.step) == ("KERB", 0, "BRACKET", 1)


def test_a_sloping_brace_is_met_at_the_top_of_the_load():
    """Underside of the brace from (-40, 50) to (0, 90), 45 degrees: at a height of 70 it has come in to -20."""
    pts = [(x, y, z) for y in (0, 4) for x, z in ((-40, 50), (0, 90), (-40, 90))]
    obs = [access.solid("K", "brace", pts), access.box("P", "post", (40, 0, 0), (48, 8, 120))]
    r = access.corridor(one_path(obs, centre=10), [(0, 70, 0)])
    assert (r.lo, r.hi) == pytest.approx((-20, 40)) and r.low_side.z == pytest.approx(70)


def test_overhead_touching_is_allowed_and_a_lower_beam_blocks():
    beam = [access.box("B", "beam", (-100, 0, 96), (100, 5, 107)), access.box("P", "post", (-100, 0, 0), (-92, 8, 96)), access.box("Q", "post", (92, 0, 0), (100, 8, 96))]
    assert access.corridor(one_path(beam), [(0, 96, 30)]).fits
    r = access.corridor(one_path(beam), [(0, 98, 30)])
    assert not r.fits and r.overhead == pytest.approx(-2) and r.over.id == "B"


def test_allowances_come_off_both_sides(eq):
    allow = params.P(steering_each_side_in=5, tolerance_each_side_in=1, cross_slope_pct=2, vertical_in=2)
    grown = access.with_allowances([(0, 60, 30)], allow)
    assert grown[0][0] == 0 and grown[-1][1] == pytest.approx(62)
    assert grown[-1][2] == pytest.approx(30 + 6 + 0.02 * 62)
    assert all(v >= 0 for v in eq.allowances.values())


# ---- review round 10 --------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(("change", "table"), [
    ({}, (72.6, 72.6, 70.5, 66.1)),
    ({"foundation.pier_dia_in": 36}, (66.6, 66.6, 66.6, 63.1)),
    (WIDE, (88.7, 88.7, 88.7, 85.2)),
    ({**WIDE, "foundation.pier_dia_in": 30}, (94.7, 94.7, 92.6, 88.2)),
])
def test_round_10_table(change, table):
    """Wheel opening (load no taller than the pier tops), then loads 7, 7-1/2 and 8 ft tall."""
    p, g = variant(**change)
    got = [access.widest_rectangle(p, g, h).width for h in (p.frame.pier_projection_in, 84, 90, 96)]
    assert got == pytest.approx(table, abs=0.06)


def test_round_10_reproduction_targets(current):
    p, g = variant(**WIDE)
    assert g.post_spacing_ns == pytest.approx(124.73, abs=0.005)
    assert access.widest_rectangle(p, g, 6).width == pytest.approx(88.73, abs=0.005)
    eight = access.widest_rectangle(p, g, 96)
    assert eight.width == pytest.approx(85.22, abs=0.005)
    assert eight.low_side.label.startswith("north-south brace") and eight.high_side.label.startswith("pier")
    assert access.widest_rectangle(p, g, 91.4).width == pytest.approx(88.6, abs=0.05)
    assert access.widest_rectangle(*current, 91.4).width == pytest.approx(69.4, abs=0.05)


def test_brace_reach_agrees_with_the_closed_form(current):
    """The reach of the south brace, worked from its angle as docs.ns_reach does, against the projected solid."""
    p, g = current
    b, a = g.brace_ns.S, math.radians(g.brace_ns.S.angle_deg)
    reach = (96 - b.z_post + geometry.SECTIONS[p.frame.brace_ns][1] / 2 / math.cos(a)) / math.tan(a)
    assert access.widest_rectangle(p, g, 96).lo - g.y_post_s == pytest.approx(reach, abs=1e-6)


# ---- the vehicles --------------------------------------------------------------------------------------------------------------
def test_profiles_match_the_data_sheets(eq):
    v = {q.key: q for q in eq.vehicles}
    for key in ("t2410_rops_box", "t2410_rops"):  # rollover protection upright, never folded
        assert v[key].steps[-1].z_in[1] == 91.4
    assert all(max(s.full_width_in for s in v[k].steps) == 71.6 for k in v if k.startswith("t2410"))
    assert v["t2410_cab"].steps[-1].z_in[1] == 88.25
    for key, mm in (("cat_420f_std", 3577), ("cat_420f_ext", 3631)):
        assert v[key].steps[-1].z_in[1] == pytest.approx(mm / 25.4, abs=0.01)
        assert [s.full_width_in for s in v[key].steps] == pytest.approx([2425 / 25.4, 2322 / 25.4], abs=0.01)


def test_south_beam_height_and_the_upright_rollover_bar(tables):
    for name in ("base90", "wide90"):
        for bay in ("west", "middle", "east"):
            r = tables[name][f"south entry, {bay} bay", "t2410_rops"]
            assert not r["fits"] and r["overhead_room_in"] == pytest.approx(90 - 91.4) and "beam" in r["governs_overhead"]
    for name in ("base96", "wide96"):
        r = tables[name]["south entry, west bay", "t2410_rops"]
        assert r["fits"] and r["overhead_room_in"] == pytest.approx(96 - 91.4)


def test_tractor_in_the_east_west_passage(tables):
    r = tables["base90"]["east-west passage", "t2410_rops"]
    assert r["side_room_in"] == pytest.approx(0.96, abs=0.01) and not r["fits_with_allowances"]
    assert not tables["base90"]["east-west passage", "t2410_rops_box"]["fits"]  # 71.6 in wide at 91.4 in against 69.4 in
    assert tables["wide90"]["east-west passage", "t2410_rops_box"]["side_room_in"] == pytest.approx(17.0, abs=0.05)


def test_the_two_braces_of_the_middle_bay_narrow_the_south_entry(tables):
    """At the ROPS height both braces lean into the middle bay; an end bay has one."""
    t = tables["wide96"]
    middle, end = (t[f"south entry, {b} bay", "t2410_rops_box"] for b in ("middle", "west"))
    assert middle["side_room_in"] < end["side_room_in"]
    assert "east-west brace" in middle["governs_low_side"] and "east-west brace" in middle["governs_high_side"]


def test_cat_420f_passes_in_the_lane_only(tables):
    for t in tables.values():
        for (path, vehicle), r in t.items():
            if vehicle.startswith("cat_"):
                assert r["fits"] == path.startswith("lane"), (path, vehicle)


def test_east_and_west_bays_mirror_each_other(tables, eq):
    for t in tables.values():
        for line in ("south", "north"):
            for v in eq.vehicles:
                w, e = (t[f"{line} entry, {b} bay", v.key] for b in ("west", "east"))
                assert w["side_room_in"] == pytest.approx(e["side_room_in"], abs=0.02)
                assert w["centreline_from_in"] == pytest.approx(-e["centreline_to_in"], abs=0.02)
                assert w["overhead_room_in"] == pytest.approx(e["overhead_room_in"], abs=0.02)


def test_lane_between_the_bollards(current, eq):
    p, g = current
    lane = next(q for q in access.paths(p, g, eq) if q.kind == "lane")
    r = access.corridor(lane, [(0, 12, 0)])
    posts = g.module_x[1] - g.module_x[0] - (g.post_x[-1] - g.post_x[0])
    assert r.room == pytest.approx(posts - p.foundation.pier_dia_in - 2 * (eq.bollards.gap_from_pier_in + eq.bollards.diameter_in))


def test_rows_are_plain_data(tables):
    rows = list(tables["base90"].values())
    assert json.loads(json.dumps(rows)) == rows


# ---- drawing --------------------------------------------------------------------------------------------------------------------
def test_shapes_and_dxf(tmp_path, current, eq):
    import ezdxf

    p, g = current
    d = access.drawing_shapes(p, g, eq)
    assert json.loads(json.dumps(d))["vehicle"] == "t2410_rops_box"
    assert len(d["corridors"]) == len(access.paths(p, g, eq))
    assert sum(q["kind"] == "pier" and q["type"] == "circle" for q in d["plan"]) == len(g.piers) + 2  # and the first bent of the other canopy
    digests = set()
    for k in range(2):
        out = access.access_dxf(p, g, eq, tmp_path / f"{k}.dxf")
        digests.add(hashlib.sha256(out.read_bytes()).hexdigest())
    assert len(digests) == 1
    text = " ".join(e.dxf.text for e in ezdxf.readfile(tmp_path / "0.dxf").modelspace().query("TEXT"))
    assert "LOOKING EAST" in text and "LOOKING NORTH" in text and "PLAN" in text and f'{g.post_spacing_ns:.2f}"' in text


def test_the_drawing_never_shows_a_bay_without_driving_room_as_passing(eq):
    """Review round 11, finding A11-1: the middle bay clears on paper by 6 in and has no room to drive."""
    from canopy import study

    v = next(q for q in study.load_variants() if q["id"] == "c_wide96")
    p = study.variant_params(v)
    d = access.drawing_shapes(p, geometry.build(p), eq)
    state = {c["path"]: c["state"] for c in d["corridors"]}
    assert state["south entry, middle bay"] == "tight" and state["south entry, west bay"] == "fits"
    for c in d["corridors"]:
        assert (c["state"] == "fits") == c["fits_with_allowances"]


def test_no_headroom_is_given_where_the_vehicle_is_too_wide(tables):
    for t in tables.values():
        for r in t if isinstance(t, list) else t.values():
            a, b = r["overhead_room_in"], r["overhead_room_after_allowances_in"]
            assert r["side_room_in"] is None or r["side_room_in"] >= 0 or a is None
            assert a is None or b is None or b <= a


def test_knee_braces_a_variant_leaves_out_do_not_narrow_its_stalls(eq):
    from canopy import study

    vs = {q["id"]: study.variant_params(q) for q in study.load_variants()}
    room = {}
    for vid in ("a_stalls_pier_anchor", "a_stalls_pier_anchor_knees"):
        rows = study.access_summary(vs[vid], geometry.build(vs[vid]))
        room[vid] = next(r["side_room_after_allowances_in"] for r in rows if r["path"] == "south entry, west bay" and r["vehicle"] == "t2410_rops_box")
        assert all(r["side_room_in"] is None for r in rows if r["blocked"])
    assert room["a_stalls_pier_anchor"] > room["a_stalls_pier_anchor_knees"] + 10
