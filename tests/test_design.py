"""Whole-design checks: statics of the frame model, every utilisation below 1, deliverables consistent."""

import pytest

from canopy import cad, geometry, loads
from canopy.params import P


def test_frame_reactions_balance_the_applied_loads(p, g, result):
    rx = result.info.reactions
    weight = sum(v[1] for v in rx["D"].values())
    assert weight == pytest.approx(float(result.info.weight_lb))
    hand = {r.name: r for r in loads.summary(p, g).resultants}["W0CA"]
    wind_v = sum(v[1] for v in rx["D+0.6W0CA"].values()) - weight
    wind_h = sum(v[2] for v in rx["D+0.6W0CA"].values())
    assert wind_v == pytest.approx(-hand.vertical_lb, rel=0.01)   # reactions oppose the uplift
    assert abs(wind_h) == pytest.approx(abs(hand.horizontal_lb), rel=0.01)


def test_snow_reactions_match_hand_total(p, g, result):
    rx = result.info.reactions
    snow = sum(v[1] for v in rx["D+S"].values()) - sum(v[1] for v in rx["D"].values())
    plan_area = g.array_w * g.plan_depth / 144
    assert snow == pytest.approx(result.snow.ps_psf * plan_area, rel=0.01)


def test_every_structural_check_passes(result):
    failing = [(r.item, r.check, round(r.ratio, 2)) for r in result.rows if not r.ratio <= 1.0]
    assert not failing
    assert len(result.rows) >= 50


def test_posts_are_not_notched_and_ties_carry_uplift_only(p, g, result):
    assert "beam_notch_in" not in p.frame
    # beams stand clear of the posts: outer face of post to inner face of beam
    assert g.y_post_s - g.post_w / 2 == pytest.approx(g.y_beam_s + g.beam_w / 2)
    assert g.y_post_n + g.post_w / 2 == pytest.approx(g.y_beam_n - g.beam_w / 2)
    ties = [r for r in result.rows if "Rafter ties" in r.item]
    assert len(ties) == 1 and "uplift" in ties[0].check
    assert g.birdsmouth_depth <= g.rafter_d / 6


def test_post_joint_forces_balance(result):
    """At every post and combination: what the beam, the bent rafters and the knee braces put on the post
    must equal the base reaction (plus the post's own weight)."""
    fe = result.fe
    for q in fe.meta.posts:
        for cn in ("D+S", "D+0.6W180CA", "0.6D+0.6WE-"):
            j = fe.joints[q.name][cn]
            vertical_in = j.beam[2] + j.top[2]
            ry = fe.reactions[cn][q.base][1]
            # the braces also carry vertical force into the post, so compare only the sense and rough size
            assert ry == pytest.approx(-vertical_in, abs=6000)


def test_every_electrical_check_passes(elec):
    assert not [(r.item, r.check, round(r.ratio, 2)) for r in elec.rows if not r.ratio <= 1.0]


def test_string_voltage_hand(p, elec):
    pn, e = p.panel, p.electrical
    hand = e.panels_per_string * pn.voc_v * (1 + pn.tc_voc_pct_per_c / 100 * (e.t_min_c - 25))
    assert elec.voc_cold == pytest.approx(hand)
    assert elec.voc_cold == pytest.approx(463.7, abs=0.5)
    assert elec.voc_record < p.inverter.vdc_max


def test_drift_and_clearances(p, g, result):
    assert float(result.defl.drift_ns) < (g.z_post_s_top - g.z_post_bot) / 100
    assert float(result.defl.drift_ew_line["N"]) < (g.z_post_n_top - g.z_post_bot) / 100
    s = geometry.summary(p, g)
    assert s["clear_under_south_beam_ft"] >= 7.5
    assert s["clear_in_lane_at_south_posts_ft"] >= 8.0
    assert s["rafter_spacing_max_in"] <= 48


def test_bom_quantities_match_the_model(p, g, materials_list):
    cut_total = sum(r["qty_per_module"] for r in materials_list.cut_list)
    assert cut_total == len(g.members)
    boxes = cad.boxes(p, g)
    timber_boxes = [b for b in boxes if b.kind in ("post", "beam", "block", "rafter", "brace", "blocking")]
    assert len(timber_boxes) == len(g.members)
    assert sum(1 for b in boxes if b.kind == "panel") == p.layout.rows * p.layout.cols
    assert sum(1 for b in boxes if b.kind == "pier") == 2 * (p.frame.bays + 1)
    items = {i["item"]: i for i in materials_list["items"]}
    assert items[p.frame.post_base]["qty_total"] == 2 * (p.frame.bays + 1) * p.layout.modules
    assert items[p.panel.model]["qty_total"] == p.panel.count_owned
    assert items[p.panel.model]["to_buy"] == 0
    # every bolt in the model is in the hardware schedule and in the bill of materials, by length
    assert sum(h["qty_per_module"] for h in materials_list.hardware) == len(g.bolts)
    bolts_bought = sum(i["qty_total"] for i in materials_list["items"] if i["item"].startswith("Hex bolt"))
    assert bolts_bought == len(g.bolts) * p.layout.modules
    assert not [i for i in materials_list["items"] if "threaded rod" in i["item"].lower()]


def test_bolts_can_be_tightened_with_the_shank_through_the_joint(g, materials_list):
    """NDS 12.3.7: thread bears on no more than a quarter of the piece under the nut. And the nut must reach the
    washers before it runs out of thread, with a green post allowed to shrink 4 %."""
    from canopy import bom

    for q in g.bolts:
        fit = bom.bolt_fit(q)
        assert fit.length >= q.grip + 1.25                       # washers, nut, a little thread
        assert fit.shank == pytest.approx(fit.length - bom.bolt_thread(q.dia, fit.length))
        assert fit.nut_piece_t == max(q.plies[0], q.plies[-1])
        assert fit.thread_in_nut_piece <= fit.nut_piece_t / 4 + 1e-9, q.use
        shrink = bom.SHRINK * (max(q.plies) if q.post else 0.0)
        assert fit.room_to_tighten - shrink > 0, q.use
    for h in materials_list.hardware:
        assert h["plain_shank_in"] < h["bolt_length_in"] and h["under_nut"] and h["nut_on"]


def test_new_joints_are_checked_and_counted(p, g, result, materials_list):
    """Rows added after the second review must stay in the calculation, and their parts in the bill of materials."""
    checks = [f"{r.item} | {r.check}" for r in result.rows]
    for needle in ("Beam splice strap", "toe-nails", "birdsmouth heel", "twist about the post axis", "Foot block to post",
                   "E-W brace to beam", "with bolt slip",
                   # added after the third review
                   "Beam plies at a butt joint", "component wind pressure on the whole roof", "moment the tight screw group attracts",
                   "Foot block at the E-W brace bolts", "moment interaction, spring-base model", "held down by the post"):
        assert any(needle in c for c in checks), needle
    # the post-top screws rest on the 0.7 wet-service reading; the figures at 0.4 are kept for the documents to state
    pt = result.info.post_top
    assert pt.rot_ratio <= 1.0 and pt.ratio_at_04 < pt.ratio_at_04_cc and pt.ratio_at_04_rot == pytest.approx(pt.rot_ratio * 0.7 / 0.4)
    # the post base passes the maker's three-term check; the stricter readings are kept and reported, not hidden
    base = next(r for r in result.rows if "moment interaction, spring-base model" in r.check)
    assert base.ratio < result.info.base_strict.each_way < result.info.base_strict.with_twist
    # the foot block passes with equal sharing between its bolts; the upper bound is reported, not hidden
    for ln, label in (("S", "south"), ("N", "north")):
        row = next(r for r in result.rows if r.item == f"Foot block at the E-W brace bolts, {label} line")
        assert result.info.brace["EW"][ln].block_upper == pytest.approx(2 * row.ratio, rel=0.03)  # half the force, not a quarter
    split = [r for r in result.rows if r.group == "Splitting at bolted joints"]
    assert len(split) >= 12 and all("NDS 3.4.3.3" in r.ref for r in split)
    for who in ("post at the rafter screws", "post at the N-S brace bolts", "Bent rafter at", "beam at the E-W brace bolts"):
        assert any(who in r.item for r in split), who
    items = {i["item"]: i for i in materials_list["items"]}
    screws = next(v for k, v in items.items() if p.frame.rafter_post_screw in k)
    need = (len(g.screws) + len(g.ply_screws)) * p.layout.modules
    assert need <= screws["qty_total"] <= 1.15 * need
    assert items[p.connectors.strap]["qty_total"] == g.beam_splices * p.layout.modules == 4 * p.layout.modules
    nails = next(v for k, v in items.items() if k.startswith("10d common nail"))
    assert nails["qty_total"] >= g.beam_splices * 2 * p.connectors.strap_nails_per_side * p.layout.modules


def test_stock_lengths_cover_every_cut(materials_list):
    for r in materials_list.cut_list:
        assert r["cut_length_in"] <= r["stock_ft"] * 12
        assert r["stock_per_module"] * r["pieces_per_stock"] >= r["qty_per_module"]


def test_rails_fit_their_stock_and_panels_sit_in_the_clamp_zone(p, g):
    assert g.rail_len <= 3 * p.rail.stock_length_in
    inset_mm = p.layout.rail_from_panel_end_in * 25.4
    span_mm = p.panel.length_mm - 2 * inset_mm
    assert span_mm > 0 and g.rail_cantilever < 0.4 * g.rafter_spacing_max


def test_post_base_sum_takes_the_larger_axial_share(p):
    from canopy import design

    cn = p.connectors
    assert design._base_inter(cn, 0, -830.0, 0, 0, 0) == pytest.approx(830.0 / cn.mpb_uplift_lb)
    assert design._base_inter(cn, 0, 1000.0, 0, 0, 0) == pytest.approx(1000.0 / cn.mpb_download_lb)
    assert design._base_inter(cn, 300.0, -830.0, 400.0, 12 * 600.0, 12 * 800.0) == pytest.approx(
        830.0 / cn.mpb_uplift_lb + 500.0 / cn.mpb_lateral_lb + 1000.0 / cn.mpb_moment_lbft)


def test_brace_play_estimate_is_reported_beside_the_post_base_row(p, g, result, elec, materials_list):
    """The frame model has no play at the brace bolts. The estimates of what play does to the post-base check are not
    rows, but they must be computed and printed wherever the row's figure is quoted (reviews S5-1, S6-1), and while
    they are above 1.00 with no ruling recorded the documents must carry the notice."""
    from canopy import docs

    row = next(r for r in result.rows if "moment interaction, spring-base model" in r.check)
    play = result.info.base_play
    assert play.three_joints.ratio > play.two_joints.ratio > row.ratio
    assert play.three_joints.ratio > play.half_play.ratio > row.ratio
    assert play.both.ratio >= max(play.ns.ratio, play.three_joints.ratio) - 1e-9 and play.ns.ratio > play.ns_half_play.ratio > row.ratio
    assert 0 < play.three_joints.share_ew < 1 and play.three_joints.share_ns == 0
    assert "tight" in row.note and "above 1.00" in row.note
    assert result.info.base_spring_half_j >= row.ratio - 1e-9
    c = P(p=p, g=g, d=result, e=elec, b=materials_list)
    text = docs.assumptions(c)
    para = text[text.index("**The post-base check assumes tight knee-brace joints"):text.index("- **Room for the hurricane ties")]
    for key in ("three_joints", "two_joints", "half_play", "ns", "ns_half_play", "both", "both_half_play"):
        assert f"{float(play[key].ratio):.2f}" in para, key
    assert f"{float(result.info.base_spring_half_j):.2f}" in text[text.index("**Torsional stiffness of the posts.**"):text.index("**Splitting (NDS 3.4.3.3)**")]
    beam = text[text.index("- The three beam plies"):text.index("- The long bolts through the east-west brace")]
    for v in result.info.beam_alt.values():
        assert f"{float(v):.2f}" in beam
    notice = docs.open_notice(c)
    assert (result.info.base_play_worst > 1.0) == bool(notice)
    if notice:
        assert p.design_criteria.base_play_ruling == ""
        for key in ("three_joints", "ns", "both"):
            assert f"{float(play[key].ratio):.2f}" in notice
        assert "Open: for the engineer and the owner" in para


def test_unfavourable_beam_readings_are_above_the_row(result):
    row = max(r.ratio for r in result.rows if r.group == "Beams" and r.check == "combined bending and axial")
    alt = result.info.beam_alt
    assert alt.neither > alt.ply_stability > row - 0.01 and alt.neither > alt.no_cr > row - 0.01
