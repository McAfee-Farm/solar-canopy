"""Fit checks on the generated geometry: timbers must not occupy the same space, crossing bolts must miss
each other, and bolts and lags must have their edge and end distances."""

import itertools
import math

import numpy as np
import pytest

from canopy.docs import TIE_ROOM
from canopy.geometry import SECTIONS

# pairs of roles that are meant to intersect, with the joint that removes the overlap
ALLOWED = {
    frozenset(("brace_ns", "rafter_bent")): "brace is dapped over the rafter",
    frozenset(("rafter_bent", "beam")): "birdsmouth",
    frozenset(("rafter_field", "beam")): "birdsmouth",
    frozenset(("rafter_bent", "post_south")): "post top cut on the roof slope",  # same plane at the faces only
    frozenset(("rafter_bent", "post_north")): "post top cut on the roof slope",
}


def _box(m):
    """Centre, axes and half extents of a member as an oriented box."""
    p0, p1 = np.array(m.p0), np.array(m.p1)
    ax = (p1 - p0) / np.linalg.norm(p1 - p0)
    dd = np.array(m.depth_dir, dtype=float)
    dd = dd - ax * dd.dot(ax)
    dd /= np.linalg.norm(dd)
    bb = np.cross(ax, dd)
    return (p0 + p1) / 2, np.array([ax, dd, bb]), np.array([m.length_in / 2, m.d_in / 2, m.b_in / 2])


def _penetration(a, b):
    """Smallest overlap of two oriented boxes along any separating axis (<= 0 means they are apart)."""
    ca, aa, ha = a
    cb, ab, hb = b
    axes = list(aa) + list(ab) + [np.cross(u, v) for u in aa for v in ab]
    depth = math.inf
    for ax in axes:
        n = np.linalg.norm(ax)
        if n < 1e-9:
            continue
        ax = ax / n
        ra = sum(h * abs(ax.dot(u)) for h, u in zip(ha, aa))
        rb = sum(h * abs(ax.dot(u)) for h, u in zip(hb, ab))
        depth = min(depth, ra + rb - abs(ax.dot(cb - ca)))
    return depth


def test_no_two_timbers_share_space(g):
    boxes = [(m, _box(m)) for m in g.members]
    clashes = []
    for (ma, ba), (mb, bb) in itertools.combinations(boxes, 2):
        if frozenset((ma.role, mb.role)) in ALLOWED:
            continue
        if np.linalg.norm(ba[0] - bb[0]) > ma.length_in / 2 + mb.length_in / 2 + 12:
            continue
        pen = _penetration(ba, bb)
        if pen > 0.05:
            clashes.append((ma.id, mb.id, round(pen, 2)))
    assert not clashes, clashes


def test_brace_tops_stay_below_the_rails(g):
    # the brace box runs to the rafter top edge on its centreline; the corner that pokes above is trimmed off.
    # What matters is that the lap zone does not reach a mid-span blocking line.
    for line in "SN":
        lo, hi = g.brace_ns[line].lap_u
        for u in g.blocking_u:
            assert not (lo - 1.0 < u < hi + 1.0), (line, lo, hi, u)


def test_crossing_bolts_miss_each_other(g):
    """East-west and north-south bolts through the same post must be at least 1-3/4 in apart in height;
    parallel bolts at least 3 diameters apart."""
    by_post = {}
    for b in g.bolts:
        if b.post:
            by_post.setdefault(b.post, []).append(b)
    assert len(by_post) == 2 * len(g.post_x)
    for post, bolts in by_post.items():
        for a, b in itertools.combinations(bolts, 2):
            dz = abs(a.pos[2] - b.pos[2])
            if a.axis != b.axis:
                assert dz >= 1.75, (post, a.use, b.use, dz)
            else:
                k = 0 if a.axis == "y" else 1
                d = math.hypot(dz, a.pos[k] - b.pos[k])
                assert d >= 3 * a.dia - 1e-6, (post, a.use, b.use, d)


def test_bolts_pass_through_the_members_they_join(g):
    """Every bolt axis must lie inside the cross-section of the post it is assigned to, with edge distance."""
    pw = g.post_w
    for b in g.bolts:
        if not b.post:
            continue
        i = int(b.post[2:]) - 1
        yp = g.y_post_s if b.post[1] == "S" else g.y_post_n
        off = b.pos[0] - g.post_x[i] if b.axis == "y" else b.pos[1] - yp
        assert pw / 2 - abs(off) >= 1.5 * b.dia, (b.use, off)


def _along_rafter(g, y, z):
    """(distance along the rafter from its low end, depth below its top edge) of a point in the plane of a bent rafter."""
    c, s = math.cos(g.theta), math.sin(g.theta)
    dz = z - g.zc(0.0)
    return y * c + dz * s, g.rafter_d / 2 - (-y * s + dz * c)


def test_racking_lags_clear_of_bolts_and_screws(p, g):
    """L-foot lags enter the top edge of the bent rafters; keep them 2 in along the rafter from any bolt or screw
    that crosses the rafter, unless that fastener is deeper than the lag reaches."""
    crossing = [q.pos for q in g.bolts if q.axis == "x"] + [q.pos for q in g.screws]
    assert crossing
    for _x, y, z in crossing:
        u, depth = _along_rafter(g, y, z)
        if depth > p.rail.lag_length_in + 0.5:
            continue
        near = min(abs(u - ur) for ur in g.rail_u)
        assert near >= 2.0, (y, z, u, near)


def test_rafter_screws_keep_the_code_report_distances(p, g):
    """ESR-2236 Table 4A, the geometry that goes with the Table 3 value used for the bent rafter to post screws.

    The grain is plumb in the post and on the slope in the rafter, so a "row" in one is not a row in the other. Every pair
    of screws must therefore be a full spacing apart in any direction, which satisfies the table in both members."""
    cn, rp = p.connectors, g.rafter_post
    assert rp.n == sum(p.frame.rafter_post_screws_per_column) and len(g.screws) == rp.n * 2 * 2 * len(g.post_x)
    pts = rp.offsets
    for a, b in itertools.combinations(pts, 2):
        assert math.dist(a, b) >= cn.sds_spacing_in - 1e-9, (a, b)
    assert rp.min_pair == pytest.approx(min(math.dist(a, b) for a, b in itertools.combinations(pts, 2)))
    half_v = g.rafter_d / 2 / math.cos(g.theta)
    depths = []
    for y, z in pts:
        assert g.post_w / 2 - abs(y) >= cn.sds_edge_in                               # post edge
        assert half_v + y * math.tan(g.theta) - z >= cn.sds_end_in                   # along the post grain, below the sloping cut
        for y_post in (g.y_post_s, g.y_post_n):
            u, depth = _along_rafter(g, y_post + y, z + g.zc(y_post))
            assert min(depth, g.rafter_d - depth) >= cn.sds_edge_in                  # rafter edges
            assert min(u, p.frame.rafter_length_in - u) >= cn.sds_end_in             # rafter ends
            depths.append(depth)
    assert rp.edge_dist_rafter == pytest.approx(min(min(q, g.rafter_d - q) for q in depths))
    # the screw passes through the 1-1/2 in rafter and stops short of the screw driven from the opposite face
    assert rp.penetration == pytest.approx(p.frame.rafter_post_screw_length_in - SECTIONS[p.frame.rafter][0])
    assert g.post_w - 2 * rp.penetration >= 1.0
    # NDS 3.4.3.3 distances used by the splitting rows: from the edge the force pushes toward to the farthest screw
    assert rp.de_post == pytest.approx(g.post_w / 2 + max(abs(y) for y, _ in pts))
    assert rp.de_rafter_up == pytest.approx(max(depths)) and rp.de_rafter_down == pytest.approx(g.rafter_d - min(depths))
    # the reading of end distance at the sloping post top that assumptions.md states
    assert rp.end_dist_post_low_edge < rp.end_dist_post_square < rp.end_dist_post
    # the birdsmouth's inside corner is a cut across the rafter's grain: keep every screw two inches from it, and
    # keep the figure that assumptions.md quotes
    assert min(rp.birdsmouth_dist.values()) >= 2.0
    assert rp.birdsmouth_dist["N"] < rp.birdsmouth_dist["S"]


def test_beam_ply_screws_fit(p, g):
    """Screws that tie the three beam plies together at each beam end of a butt joint (strap on the outer ply, bolts at
    the inner ply). ESR-2236 Table 4A distances in the beam, inside the strap's length, clear of everything else there."""
    cn, f = p.connectors, p.frame
    head = 0.3                                                       # radius of the screw's washer head
    assert len(g.ply_screws) == 2 * g.ply_screws_per_interface * 2 * g.beam_splices
    assert f.rafter_post_screw_length_in <= g.beam_w + 1e-9          # the point does not come out of the far face
    ends = {}
    for q in g.ply_screws:
        ends.setdefault((q.line, q.joint_x, q.side), []).append(q)
        assert q.dx >= cn.sds_end_in                                 # from the beam end
        assert g.beam_d / 2 - abs(q.dz) >= cn.sds_edge_in            # from the beam's top and bottom edges
        assert q.dx + head <= cn.strap_length_in / 2                 # inside the length the strap covers
        assert abs(q.dz) - head - cn.strap_width_in / 2 >= 1.0       # clear of the strap and its nails
        if q.face == "inner":                                        # driven beside the post: room for the drill
            assert q.dx - g.post_w / 2 >= 3.0
        else:                                                        # clear of the beam bolts' 3 in plate washers
            assert q.dx - head - (g.post_w / 4 + 1.5) >= 1.0
        for x in g.bent_rafter_x:                                    # the bent rafters sit on the beam beside the post
            assert abs(q.pos[0] - x) - SECTIONS[f.rafter][0] / 2 >= 1.5
        for x in g.field_rafter_x:                                   # hurricane ties on the beam faces at field rafters
            assert abs(q.pos[0] - x) >= 6.0
    for grp in ends.values():
        assert len(grp) == 2 * g.ply_screws_per_interface
        assert sum(q.face == "outer" for q in grp) == sum(q.face == "inner" for q in grp) == g.ply_screws_per_interface
        for a, b in itertools.combinations(grp, 2):                  # the middle ply holds both sets
            assert math.hypot(a.dx - b.dx, a.dz - b.dz) >= cn.sds_spacing_in - 1e-9
    # east-west brace on the outer beam face, and its bolts through all three plies
    half = SECTIONS[f.brace_ew][1] / 2 * math.sqrt(2)
    for drop in (f.brace_ew_drop_south_in, f.brace_ew_drop_north_in):
        reach = max(max(f.beam_end_ply_screws_outer_x_in), max(f.beam_end_ply_screws_inner_x_in))
        assert drop - f.beam_end_ply_screw_z_in - half - reach - head >= 2.0
    for b in g.bolts:
        if b.axis == "y":
            for q in g.ply_screws:
                same_line = (b.pos[1] < g.plan_depth / 2) == (q.line == "S")
                if same_line and abs(b.pos[2] - q.pos[2]) < g.beam_d:
                    assert math.hypot(b.pos[0] - q.pos[0], b.pos[2] - q.pos[2]) >= 2.5, (b.use, q.pos)


def test_rafter_screws_miss_the_bolts_in_the_post(g):
    """A screw runs east-west, 3 in into the post face. Bolts that run the same way must be 1-1/2 in away; bolts that
    cross it must pass 1 in above or below, or beyond the screw's tip."""
    bolts = {}
    for b in g.bolts:
        if b.post:
            bolts.setdefault(b.post, []).append(b)
    for sc in g.screws:
        i = int(sc.post[2:]) - 1
        xp = g.post_x[i]
        tip = g.post_w / 2 - g.rafter_post.penetration  # distance of the screw tip from the post centreline
        for b in bolts[sc.post]:
            dz = abs(sc.pos[2] - b.pos[2])
            if b.axis == "x":
                assert math.hypot(dz, sc.pos[1] - b.pos[1]) >= 1.5, (sc.post, b.use)
            else:
                same_side = (b.pos[0] - xp) * (sc.pos[0] - xp) > 0 or abs(b.pos[0] - xp) < 1e-9
                beyond_tip = tip - abs(b.pos[0] - xp) >= b.dia / 2 + 0.5 if same_side else True
                assert dz >= 1.0 or beyond_tip, (sc.post, b.use, dz)


def test_beam_strap_sits_clear_of_washers_and_braces(p, g):
    """The strap lies on the outer beam face at mid-depth, centred on each butt joint over an interior post."""
    cn, f = p.connectors, p.frame
    half_l, half_w = cn.strap_length_in / 2, cn.strap_width_in / 2
    assert g.beam_splices == 2 * (len(g.post_x) - 2)
    # 3 in plate washers of the beam bolts, above and below the strap. The gap is small, so the strap is nailed first
    # and the bolts are marked from its edges (assembly step 6): the gap is then a marking tolerance, not a drilling one.
    lowest_washer_edge = f.beam_bolt_spacing_in / 2 - 1.5
    assert lowest_washer_edge - half_w >= 0.25
    # the nearest east-west brace laps the same beam face one drop away from its own post
    brace_half = SECTIONS[f.brace_ew][1] / 2 * math.sqrt(2) + half_w
    for drop in (f.brace_ew_drop_south_in, f.brace_ew_drop_north_in):
        assert drop - brace_half - half_l >= 2.0
    # nails: half of them each side of the joint, and the beam is thick enough for a 2-1/2 in nail
    assert cn.strap_nails_per_side * 2 <= 26 and g.beam_w >= 2.5


def test_east_west_braces_clear_the_hurricane_ties(p, g):
    """Where a brace lies on the beam face it must leave room for the tie beside each field rafter (review S5-7).
    The brace end is not trimmed: its end distance depends on the square cut."""
    t_r = SECTIONS[p.frame.rafter][0]
    flange = p.connectors.h10a_flange_in
    for m in (m for m in g.members if m.role == "brace_ew"):
        zb = g.z_beam_s_bot if abs(m.p0[1] - g.y_beam_s) < abs(m.p0[1] - g.y_beam_n) else g.z_beam_n_bot
        a_, b_, dd = np.array(m.p0), np.array(m.p1), np.array(m.depth_dir) * m.d_in / 2
        poly = [(q[0], q[2]) for q in (a_ - dd, b_ - dd, b_ + dd, a_ + dd)]
        # the part of the brace's outline at or above the beam's underside
        xs = []
        for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
            if z0 >= zb:
                xs.append(x0)
            if (z0 - zb) * (z1 - zb) < 0:
                xs.append(x0 + (x1 - x0) * (zb - z0) / (z1 - z0))
        assert xs, m.id
        for xr in g.field_rafter_x:
            lo, hi = xr - t_r / 2 - flange, xr + t_r / 2 + flange
            clear = max(lo - max(xs), min(xs) - hi)
            assert clear >= TIE_ROOM, (m.id, xr, round(clear, 2))


def test_brace_foot_plate_washers_fit(p, g):
    """The two bolts at an east-west brace foot each carry a 3 in plate under the nut: set plumb they need the 1/4 in trim
    that the assembly steps call for (review S5-8)."""
    from canopy import bom

    plate, trim = 3.0, 0.25
    assert "E-W brace and block to post" in bom.PLATE_NUT_USES
    assert p.frame.bolt_spacing_in >= plate - trim


def test_foot_block_bolts_sit_in_the_block_clear_of_the_brace(p, g):
    f = p.frame
    blocks = [b for b in g.bolts if b.use == "Foot block to post"]
    assert len(blocks) == len(f.foot_block_bolts_in) * 2 * len(g.post_x)
    half = SECTIONS[f.brace_ew][1] / 2                          # the brace is at 45 degrees: measure square to its edge
    for o in f.foot_block_bolts_in:
        assert abs(o) / math.sqrt(2) - half - 1.0 >= 0.4        # 2 in washer clear of the brace edge
    assert g.brace_ew.foot_block_end_dist >= 7 * f.brace_bolt_dia_in
    for line in "SN":                                           # every foot-block bolt is inside a block on that line
        zs = {round(b.pos[2], 3) for b in blocks if b.post[1] == line}
        for z in zs:
            assert any(z0 + 7 * f.brace_bolt_dia_in <= z <= z1 - 7 * f.brace_bolt_dia_in + 1e-6 for _k, z0, z1 in g.seat_block[line].blocks), (line, z)


def test_bolts_outside_the_posts_keep_their_distances(p, g):
    """Bolts that pass through no post (brace tops to rafters, east-west brace tops to beams)."""
    f = p.frame
    free = [b for b in g.bolts if not b.post]
    assert {b.use.split(",")[0] for b in free} == {"N-S brace to rafter", "E-W brace to beam"}
    for a, b in itertools.combinations(free, 2):
        if a.axis != b.axis:
            continue
        k = (1, 2) if a.axis == "x" else (0, 2)
        along = 0 if a.axis == "x" else 1
        if abs(a.pos[along] - b.pos[along]) > 1.0:               # not in the same joint
            continue
        d = math.hypot(a.pos[k[0]] - b.pos[k[0]], a.pos[k[1]] - b.pos[k[1]])
        assert d >= 4 * a.dia - 1e-6, (a.use, b.use, d)
    # east-west brace tops: beyond the end of the strap and away from the beam-to-post bolts
    beam_bolts = [b for b in g.bolts if b.use == "Beam to post"]
    for b in (q for q in free if q.use == "E-W brace to beam"):
        near = min(abs(b.pos[0] - q.pos[0]) for q in beam_bolts if abs(q.pos[1] - b.pos[1]) < 12)
        assert near >= p.connectors.strap_length_in / 2 + 6, near
    # north-south brace tops: well away from the screws at the post
    for b in (q for q in free if q.use.startswith("N-S brace to rafter")):
        near = min(math.hypot(b.pos[1] - sc.pos[1], b.pos[2] - sc.pos[2]) for sc in g.screws)
        assert near >= 12, near
    assert f.brace_bolts_per_end == 2


def test_sections_known():
    for name in ("4x6", "2x8", "2x10", "2x12", "8x8"):
        assert name in SECTIONS
