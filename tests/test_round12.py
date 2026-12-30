"""Review round 12: absent members are absent, every load is counted once and comes out at the supports, drawn paths are
drivable, and the open frame on hinged bases (canopy/open_frame.py)."""

import itertools
import json
import math

import numpy as np
import pytest

from canopy import (
    access,
    bom,
    buckling,
    design,
    frame,
    geometry,
    open_frame,
    study,
    timber,
)

IDS = ("filed_adopted", "a_stalls_pier_anchor", "a_stalls_pier_anchor_lapped", "b_bents_pier_anchor", "d_open_8x8")


@pytest.fixture(scope="module")
def variants():
    return {v["id"]: study.variant_params(v) for v in study.load_variants()}


@pytest.fixture(scope="module")
def built(variants):
    """Solved models of a few variants, spring bases (the open frame: hinges)."""
    out = {}
    for k in IDS:
        p = variants[k]
        g = geometry.build(p)
        m, meta = frame.build(p, g, base_spring=k != "d_open_8x8")
        m.analyze_linear(check_statics=False)
        out[k] = (p, g, m, meta)
    return out


@pytest.fixture(scope="module")
def stored():
    return {r["id"]: r for r in json.loads((study.OUT / "variants.json").read_text())}


def test_left_out_knee_braces_are_not_in_the_model(built):
    for k, ns, ew in (("a_stalls_pier_anchor", 0, 0), ("b_bents_pier_anchor", 0, 8), ("filed_adopted", 8, 8), ("d_open_8x8", 8, 12)):
        names = set(built[k][2].members)
        assert sum(n.startswith("KN") for n in names) == ns, k
        assert sum(n.startswith(("KE", "KF")) for n in names) == ew, k
        assert ew or not any(n.startswith("LE") for n in names), k  # nor the stub that held the brace's foot


def _applied(m, factors) -> np.ndarray:
    """Force and moment about the origin of every load in the model, from the load lists and the geometry alone."""
    tot = np.zeros(6)

    def add(point, force):
        tot[:3] += force
        tot[3:] += np.cross(point, force)

    unit = {"FX": np.array([1.0, 0, 0]), "FY": np.array([0, 1.0, 0]), "FZ": np.array([0, 0, 1.0])}
    for mem in m.members.values():
        a = np.array([mem.i_node.X, mem.i_node.Y, mem.i_node.Z])
        b = np.array([mem.j_node.X, mem.j_node.Y, mem.j_node.Z])
        u = (b - a) / mem.L()
        for d, w1, w2, x1, x2, case, *_ in mem.DistLoads:
            assert w1 == w2
            add(a + u * (x1 + x2) / 2, unit[d] * w1 * (x2 - x1) * factors.get(case, 0.0))
        for d, q, x, case, *_ in mem.PtLoads:
            add(a + u * x, unit[d] * q * factors.get(case, 0.0))
    for n in m.nodes.values():
        for d, q, case, *_ in n.NodeLoads:
            add(np.array([n.X, n.Y, n.Z]), unit[d] * q * factors.get(case, 0.0))
    return tot


@pytest.mark.parametrize("vid", IDS)
def test_loads_and_reactions_balance_in_force_and_moment(built, vid):
    _p, _g, m, meta = built[vid]
    for cb in meta.combos:
        if cb.name not in ("D+S", "D+0.6W180CA", "0.6D+0.6W0OB", "D+0.6WE+", "0.6D+0.6WW-"):
            continue
        react = np.zeros(6)
        for n in [*meta.bases, *(a.node for a in meta.anchors)]:
            nd = m.nodes[n]
            f = np.array([nd.RxnFX[cb.name], nd.RxnFY[cb.name], nd.RxnFZ[cb.name]], float)
            react[:3] += f
            react[3:] += np.cross([nd.X, nd.Y, nd.Z], f) + np.array([nd.RxnMX[cb.name], nd.RxnMY[cb.name], nd.RxnMZ[cb.name]], float)
        assert react == pytest.approx(-_applied(m, cb.factors), abs=30.0), (vid, cb.name)  # lb and lb-in


def test_drag_totals_quoted_are_the_loads_in_the_model(built):
    for vid, (_p, g, m, meta) in built.items():
        got = _applied(m, {"WE+": 1.0})[0]
        assert got == pytest.approx(meta.ew_drag_lb, rel=1e-3), vid
        roof = sum(-q * f for mem in m.members.values() for d, q, _x, c, f in ((*pl[:4], 1.0) for pl in mem.PtLoads) if d == "FZ" and c == "W180CA")
        assert abs(_applied(m, {"W180CA": 1.0})[2] + roof) == pytest.approx(meta.ns_drag_lb, rel=1e-3), vid


def test_a_diagonal_shows_its_projected_length_to_the_wind(built):
    p, g, m, meta = built["a_stalls_pier_anchor"]
    qd = meta.wind.qh_psf * meta.wind.g * p.design_criteria.ew_cf_member / 144
    s, n = g.zc(g.y_post_s) - g.z_pier_top - 12, g.zc(g.y_post_n) - g.z_pier_top - 12
    out = {a.node.split("_")[-1]: math.hypot(a.dx, a.dz) for a in meta.anchors}  # the feet stand beside the post bases (review round 13)
    bent, south, north = math.hypot(n, g.post_spacing_ns - out["WB1"]), math.hypot(s, 141 - out["WLS"]), math.hypot(n, 141 - out["WLN"])
    assert (bent, south, north) == pytest.approx((168.5, 163.8, 192.6), abs=1.5)  # 173, 171 and 198.5 with the foot on the pier's centre: review F12-2
    # east-west wind: the bents' diagonals at full length, the side ones at their rise
    assert meta.ew_parts_lb["wall diagonals"] == pytest.approx(qd * 5.5 * (4 * bent + s + n), rel=1e-6)
    ns = {name: sum(w * (x2 - x1) for d, w, _w, x1, x2, c, *_ in m.members[name].DistLoads if d == "FZ" and c == "W180CA") for name in ("WB1", "WLS", "WLN")}
    assert [abs(ns[k]) for k in ("WB1", "WLS", "WLN")] == pytest.approx([qd * 5.5 * v for v in (n, south, north)], rel=1e-6)
    assert "north-south braces" not in {k for k, v in meta.ew_parts_lb.items() if v} and "east-west braces" not in {k for k, v in meta.ew_parts_lb.items() if v}


def test_posts_buckle_over_the_length_that_is_really_held(variants):
    p = variants["a_stalls_pier_anchor"]
    g = geometry.build(p)
    full = g.zc(g.y_post_n) - g.z_pier_top
    assert design.post_effective_lengths(p, g, "N") == pytest.approx((full, full))
    p = variants["b_bents_pier_anchor"]
    ew, ns = design.post_effective_lengths(p, geometry.build(p), "N")
    assert ns == pytest.approx(full) and ew == pytest.approx(2.1 * (g.brace_ew.N.z_post - g.z_pier_top))


def test_the_pier_twist_from_an_offset_anchor(variants):
    """Review F12-5: the anchor's part at PS1 in lapped A, 0.6D+0.6W180CA. The review found -1,133 lb-ft on the earlier wind areas."""
    p = variants["a_stalls_pier_anchor_lapped"]
    r = frame.analyze(p, geometry.build(p), base_spring=True)
    cb = "0.6D+0.6W180CA"
    part = sum(a.dz * r.anchor_reactions[cb][a.node][0] - a.dx * r.anchor_reactions[cb][a.node][2] for a in r.meta.anchors if a.base == "PS1_0") / 12
    assert part == pytest.approx(-1133, rel=0.12)
    assert r.pier_torque[cb]["PS1_0"] / 12 == pytest.approx(part + r.model.nodes["PS1_0"].RxnMY[cb] / 12)


def test_purchase_lengths_and_spares_follow_the_parts_really_bought(variants):
    assert (study.wall_stock_ft(173), study.wall_stock_ft(198.5)) == (18, 20)
    p = variants["a_stalls_pier_anchor"]
    g = study.as_built(p, geometry.build(p))
    assert not {m.role for m in g.members} & {"brace_ns", "brace_ew", "foot_block"}
    assert not [b for b in g.bolts if "brace" in b.use]
    assert not [c for c in bom.cut_list(g) if c["section"] == "4x6"]


def test_every_green_centre_is_inside_the_interval_that_leaves_the_allowances(variants):
    eq = access.load_equipment()
    steps = access.vehicle_steps(access.drawn_vehicle(eq))
    seen = 0
    for vid in ("filed_adopted", "c_wide96", "d_open_8x8"):
        p = variants[vid]
        g = geometry.build(p)
        by_name = {q.name: q for q in access.paths(p, g, eq)}
        for c in access.drawing_shapes(p, g, eq)["corridors"]:
            if c["state"] != "fits":
                continue
            seen += 1
            q = by_name[c["path"]]
            lo, hi = c["drive"]
            grown = access.corridor(q, access.with_allowances(steps, eq.allowances))
            assert grown.lo <= c["drawn_centre"] <= grown.hi and (lo, hi) == pytest.approx((grown.lo, grown.hi), abs=0.006)
            across = [pt[q.lateral] for pt in c["plan"]]
            hw = max(s[2] for s in steps)
            assert (min(across) + hw, max(across) - hw) == pytest.approx((grown.lo, grown.hi))  # the ground swept, no wider
            assert c["centreline"][0] <= lo + 0.01 and hi - 0.01 <= c["centreline"][1]
    assert seen > 10


def test_the_west_south_entry_of_wide_c(variants):
    """Review A12-1: allowed interval -133.168 to -131.534 in, centre -132.351; it was drawn at -134.168."""
    p = variants["c_wide96"]
    c = next(c for c in access.drawing_shapes(p, geometry.build(p))["corridors"] if c["path"] == "south entry, west bay")
    assert c["drive"] == pytest.approx((-133.168, -131.534), abs=0.01) and c["drawn_centre"] == pytest.approx(-132.351, abs=0.002)


# ---- the open frame on hinged bases -------------------------------------------------------------------------------------
def test_bolts_in_steel_plates_by_hand():
    """NDS Table 12.3.1A by hand for a 3/4 in bolt in a 1-1/2 in southern pine member between steel plates: the wood crushes, D lm Fe / 4."""
    fe = timber.dowel_bearing(0.75, 0)
    assert timber.bolt_z_steel(0.75, 1.5, 0.25, 0, "both sides").z == pytest.approx(0.75 * 1.5 * fe / 4)
    thick = timber.bolt_z_steel(0.75, 20, 0.5, 0, "both sides")  # and in a thick one: the bolt bends
    re = fe / timber.FE_STEEL
    fyb = timber.materials().general.bolt_fyb
    assert thick.z == pytest.approx(min(thick.modes.values()))
    assert thick.modes["IV"] == pytest.approx(2 * 0.75**2 / 3.2 * math.sqrt(2 * fe * fyb / (3 * (1 + re))))


def test_the_open_frame_stands_on_hinges_that_turn_freely(built):
    _p, _g, m, meta = built["d_open_8x8"]
    for b in meta.bases:
        nd = m.nodes[b]
        assert not (nd.support_RX or nd.support_RY or nd.support_RZ)
        for cb in meta.combos:
            assert max(abs(float(q[cb.name])) for q in (nd.RxnMX, nd.RxnMY, nd.RxnMZ)) < 1.0
    assert max(abs(float(m.nodes[q.top].DX["D+0.6WE+"])) for q in meta.posts) < 1.5


def test_centred_parts_are_in_one_plane_and_do_not_overlap(variants):
    p = variants["d_open_8x8"]
    g = geometry.build(p)
    for ln, y in (("S", g.y_post_s), ("N", g.y_post_n)):
        group = [m for m in g.members if m.id.startswith((f"P{ln}", f"B{ln}", f"KE{ln}")) and m.role != "blocking_seat"]
        mean = [np.mean([m.p0[1] for m in group if m.role == r]) for r in ("beam", "brace_ew")]
        assert mean == pytest.approx([y, y])
    posts = [m for m in g.members if m.role.startswith("post")]
    for post, other in itertools.product(posts, [m for m in g.members if m.role in ("beam", "rafter_bent")]):
        dx = min(abs(q[0] - post.p0[0]) for q in (other.p0, other.p1))
        assert dx >= g.post_w / 2 + (other.b_in / 2 if other.role == "rafter_bent" else 0) - 1e-6
    for v in open_frame.crossings(p, g, open_frame.steel()).values():
        assert v["least_gap_in"] >= 1.5


def test_the_conclusions_the_study_states_are_in_its_results(stored):
    assert "mechanism" in stored["a_stalls_pier_anchor_twist_free"] and "mechanism" in stored["a_stalls_pier_anchor_twist_free_grip"]
    assert "mechanism" not in stored["b_bents_pier_anchor_twist_free"] and "mechanism" not in stored["d_open_8x8"]
    assert stored["a_stalls_pier_anchor_twist_free"]["base_tight"]["ratio"] > 1.8  # what the base itself carries (review round 13)
    for k in ("a_stalls_pier_anchor", "b_bents_pier_anchor"):  # the foot beside the post base: more uplift than the pier's own weight
        assert 1.0 < stored[k]["piers"]["uplift"]["ratio_weight_only"] < 1.1, k
        assert not [q for q in stored[k]["rows"] if q["applies"] and q["check"].startswith("embedment for base shear")]
    second = {k: next(q["demand"] for q in stored[k]["rows"] if "second-order" in q["item"]) for k in ("b_bents_pier_anchor", "b_bents_pier_anchor_twist_free")}
    assert second["b_bents_pier_anchor"] < 0.10 < second["b_bents_pier_anchor_twist_free"]
    for k in ("d_open_8x8", "d_open_10x10"):
        assert stored[k]["rows_over_1"] == 0, k
        assert all(a["fits_with_allowances"] for a in stored[k]["access_rows"]), k
    assert stored["d_open_8x8_no2"]["rows_over_1"] > 0


def test_the_open_frames_bolts_have_their_distances_and_its_plates_touch_what_they_grip(variants):
    st = open_frame.steel()
    for vid in ("d_open_8x8", "d_open_10x10"):
        p = variants[vid]
        g = geometry.build(p)
        bad = [q for q in open_frame.placements(p, g, st) if not q["ok"]]
        assert not bad, (vid, bad)
        # the brace, a plate on each side, and the rafters fill the width between the two rafter pairs exactly
        inner = min(abs(m.p0[0] - g.post_x[0]) - m.b_in / 2 for m in g.members if m.role == "rafter_bent" and m.id.startswith("RB1"))
        width = next(m.b_in for m in g.members if m.role == "brace_ns")
        assert inner == pytest.approx(width / 2 + st.ns_brace.plate_t_in)


def test_a_placement_that_is_wrong_is_found(variants):
    p = variants["d_open_8x8"]
    st = open_frame.steel()
    st.head.bolt_dia_in = 1.0  # the first issue of the joint: 3.7 in where 4 are needed
    assert [q["where"] for q in open_frame.placements(p, geometry.build(p), st) if not q["ok"]].count("Post head: bolts in the bent rafters") >= 1


def test_buckling_calculation_against_textbook_columns():
    ei, h = 1.0e8, 100.0
    euler = math.pi**2 * ei / h**2
    pinned = buckling.Plane()
    pinned.node("a", 0, 0)
    pinned.node("b", 0, h)
    pinned.member("a", "b", 1e8, ei, parts=8)
    pinned.held = {("a", 0), ("a", 1), ("b", 0)}
    pinned.loads["b"] = (0.0, -1.0)
    assert pinned.critical_factor() == pytest.approx(euler, rel=1e-3)
    flag = buckling.Plane()  # fixed at the foot, free at the top: a quarter of that
    flag.node("a", 0, 0)
    flag.node("b", 0, h)
    flag.member("a", "b", 1e8, ei, parts=8)
    flag.held = {("a", 0), ("a", 1), ("a", 2)}
    flag.loads["b"] = (0.0, -1.0)
    assert flag.critical_factor() == pytest.approx(euler / 4, rel=1e-3)


def test_the_open_frames_buckling_lengths_exceed_the_usual_rule_on_the_south_line(variants):
    p = variants["d_open_8x8"]
    g = geometry.build(p)
    le = buckling.post_lengths(p, g)
    assert le["S"][1] > 2.1 * (g.brace_ns.S.z_post - g.z_pier_top)
    assert all(120 < v < 280 for pair in le.values() for v in pair)
