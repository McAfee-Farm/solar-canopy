"""Drawings of the parking study: 3D views, plan with the parked tractor, section through a stall, front and rear elevations, roof bracing."""

from __future__ import annotations

import itertools
import math
from pathlib import Path

import numpy as np

from . import guide_pic, parking
from . import render3d as r3
from .drawings import FILL, Sheet, _hull, ftin
from .geometry import SECTIONS
from .params import P

STAMP = "CONCEPT STUDY - NOT FOR CONSTRUCTION. No size here is approved. The construction hold stands."
KIND = {"post": "post", "beam": "beam", "rafter_bent": "rafter", "rafter_field": "rafter", "diag_ns": "brace", "diag_ew": "brace", "roof_diag": "steel", "seat_block": "block", "spacer": "block",
        "roof_block": "block", "pair_block": "block", "cleat": "block", "packing": "block", "blocking": "blocking"}
TRACTOR = "#c0392b"


def corners(m: P) -> np.ndarray:
    ax = (m.b - m.a) / np.linalg.norm(m.b - m.a)
    dd = m.depth_dir - ax * float(m.depth_dir @ ax)
    dd = dd / np.linalg.norm(dd)
    bb = np.cross(ax, dd)
    t, d = SECTIONS[m.section]
    return np.array([e + s1 * d / 2 * dd + s2 * t / 2 * bb for e in (m.a, m.b) for s1 in (-1, 1) for s2 in (-1, 1)])


def timbers(s: Sheet, g: P, axes, depth_axis, sign, roles, keep=lambda m: True) -> None:
    for m in g.members:
        if m.role in roles and keep(m):
            cs = corners(m)
            s.poly(_hull([(q[axes[0]], q[axes[1]]) for q in cs]), KIND[m.role], sign * float(cs[:, depth_axis].mean()), m.role.upper())


def tractor_side(s: Sheet, y0: float, tr: P, label=True) -> None:
    """Side view, nose at y0 (south). The dashed box is what is checked; the outline inside it is a sketch, not a measured shape."""
    ln, h = tr.length, tr.height
    for a, b in itertools.pairwise([(y0, 1), (y0 + ln, 1), (y0 + ln, h), (y0, h), (y0, 1)]):
        s.line(a, b, "TRACTOR", "--", 1.4, TRACTOR)
    s.circle((y0 + 24, 15), 15, "TRACTOR")
    s.circle((y0 + 24 + 74.8, 26), 26, "TRACTOR")
    pts = [(y0 + 3, 24), (y0 + 3, 50), (y0 + 62, 56), (y0 + 74, 56), (y0 + 80, 40), (y0 + 112, 40), (y0 + 112, h), (y0 + 116, h), (y0 + 116, 36), (y0 + 134, 24)]
    for a, b in itertools.pairwise(pts):
        s.line(a, b, "TRACTOR", "-", 1.0, TRACTOR)
    if label:
        s.text((y0 + ln / 2 + 6, 84), f"T2410 box: {ln:g} x {h:g} in", 7.5, color=TRACTOR)


def plan(p: P, c: P, g: P, room: P) -> Sheet:
    s = Sheet(f"{g.con.id} plan: posts, braces and parking ({g.con.title}, {g.con.tilt_deg:g} degrees)", f"{g.con.id}_plan")
    s.stamp = STAMP
    k = c.common
    h = g.array_w / 2
    s.poly([(-h, g.rear_drip), (h, g.rear_drip), (h, g.front_drip), (-h, g.front_drip)], "panel", 90, "DRIP", fill=False)
    s.text((-h + 4, g.front_drip + 5), "front (north) drip line: open side", 8, ha="left")
    s.text((-h + 4, g.rear_drip - 6), "rear (south) drip line", 8, ha="left")
    for ln in "SN":
        for i, x in enumerate(g.post_x):
            y = g.y_post[ln]
            s.circle((x, y), k.pier_dia_in / 2, "PIER", None, ":")
            q = k.pedestal_square_in / 2
            s.poly([(x - q, y - q), (x + q, y - q), (x + q, y + q), (x - q, y + q)], "pier", 1)
            s.text((x + 21, y + (-14 if ln == "N" else 14)), f"{ln}{i + 1}", 9)
    timbers(s, g, (0, 1), 2, 1, ("post", "diag_ns", "diag_ew"))
    tr = room.tractor
    first = True
    for st in room.stalls:
        t = st.tractor
        for y0, style, lw, word in ((t.y_nose, "-", 1.8, "parked"), (g.front_drip - 30, "--", 0.8, "going in"), (g.front_drip + 110, ":", 0.8, "approach")):
            a = [(st.x - tr.width / 2, y0), (st.x + tr.width / 2, y0), (st.x + tr.width / 2, y0 + tr.length), (st.x - tr.width / 2, y0 + tr.length)]
            for q, r in zip(a, a[1:] + a[:1], strict=True):
                s.line(q, r, "TRACTOR", style, lw, TRACTOR)
            if word == "parked" or first:
                s.text((st.x, y0 + tr.length / 2 + (16 if word == "parked" else 40)), f"T2410 {word}", 7.5, color=TRACTOR)
        s.line((st.x, t.y_nose + 24), (st.x, t.y_nose + 6), "TRACTOR", "-", 1.0, TRACTOR)
        s.text((st.x, t.y_nose + 46), f"stall {st.bay + 1}\n{st.width_above:.0f} x {st.depth:.0f} clear\n{'inside drip line' if t.outside_drip <= 0.01 else f'{t.outside_drip:.0f} in out'}\n"
               f"{f'{t.one_side_bare:.0f} in to get off' if t.headroom >= 0 else 'TOO TALL at beam'}", 7)
        s.dim((st.x - st.width_above / 2, g.y_post["N"] + 34), (st.x + st.width_above / 2, g.y_post["N"] + 34), 0, f"{st.width_above:.1f} clear")
        first = False
    for j in g.con.front:
        s.text(((g.post_x[j] + g.post_x[j + 1]) / 2, (g.y_post["S"] + g.y_post["N"]) / 2), "braced front and rear:\nstorage from the side,\nno vehicles", 8)
    ap = g.front_drip + c.parking.apron_ft * 12
    tn, xc = parking.turn(c, tr, g.front_drip), room.stalls[0].x
    for r, style in ((tn.outer, "-"), (tn.mid, ":"), (tn.inner, "-")):
        arc = [(xc + tn.mid - r * math.cos(math.radians(q)), tn.axle_y + r * math.sin(math.radians(q))) for q in range(0, 91, 5)]
        for q, w_ in itertools.pairwise(arc):
            s.line(q, w_, "TURN", style, 0.9, "#2e7d32")
    s.text((xc + tn.mid + 60, tn.axle_y + tn.outer - 60), f"quarter turn at the assumed {tn.outer / 12:g} ft\nneeds {tn.apron_in / 12:.0f} ft; backing out is the same path", 7.5, ha="left", color="#2e7d32")
    s.line((-h, ap), (h, ap), "APRON", "--", 0.8, "#2e7d32")
    s.text((0, ap - 10), f"level apron, {c.parking.apron_ft:g} ft: turn in, straighten, back out the same way", 8, color="#2e7d32")
    for a, b in itertools.pairwise(g.post_x):
        s.dim((a, g.rear_drip - 14), (b, g.rear_drip - 14), -14, ftin(b - a))
    s.dim((-h, g.rear_drip - 14), (h, g.rear_drip - 14), -34, ftin(g.array_w))
    s.dim((h, g.rear_drip), (h, g.front_drip), -26, ftin(g.plan_depth))
    s.dim((g.post_x[-1], g.y_post["S"]), (g.post_x[-1], g.y_post["N"]), -72, ftin(g.y_post["N"] - g.y_post["S"]))
    s.text((-h - 20, (g.front_drip + ap) / 2), "N", 14)
    s.line((-h - 20, g.front_drip + 40), (-h - 20, (g.front_drip + ap) / 2 - 12), "NOTES", "-", 1.2)
    return s


def section(p: P, c: P, g: P, room: P) -> Sheet:
    st = room.stalls[-1]
    t = st.tractor
    s = Sheet(f"{g.con.id} section through stall {st.bay + 1}, looking west: tractor, partition diagonal and roof", f"{g.con.id}_section")
    s.stamp = STAMP
    k = c.common
    x0 = g.post_x[st.bay]
    for ln in "SN":
        y, r, q = g.y_post[ln], k.pier_dia_in / 2, k.pedestal_square_in / 2
        s.poly([(y - r, -g.con.pier_depth_in), (y + r, -g.con.pier_depth_in), (y + r, -k.pedestal_below_grade_in), (y - r, -k.pedestal_below_grade_in)], "pier", 1)
        s.poly([(y - q, -k.pedestal_below_grade_in), (y + q, -k.pedestal_below_grade_in), (y + q, g.z_pier_top), (y - q, g.z_pier_top)], "pier", 1)
    s.line((g.rear_drip - 40, 0), (g.front_drip + 160, 0), "GRADE", "-", 1.4, "#5d4037")
    timbers(s, g, (1, 2), 0, 1, ("post", "seat_block", "beam", "diag_ns", "spacer", "diag_ew", "cleat"), lambda m: min(m.a[0], m.b[0]) < x0 + 20 and max(m.a[0], m.b[0]) > x0 - 20 or m.role == "beam")
    timbers(s, g, (1, 2), 0, 1, ("rafter_field",), lambda m: abs(m.a[0] - max(g.field_x)) < 1)
    timbers(s, g, (1, 2), 0, 1, ("roof_diag",))
    cs, sn = math.cos(g.theta), math.sin(g.theta)
    for _, u, _, up in g.panels[:: g.cols]:
        off = g.rafter_d / 2 + p.frame.stack_rafter_to_panel_in
        a, b = (u * cs - off * sn, g.zc(u * cs) + off * cs), ((u + up) * cs - off * sn, g.zc((u + up) * cs) + off * cs)
        s.poly([a, b, (b[0] - g.panel_t * sn, b[1] + g.panel_t * cs), (a[0] - g.panel_t * sn, a[1] + g.panel_t * cs)], "panel", 500)
    tractor_side(s, t.y_nose, room.tractor)
    zb = g.z_beam_top["S"] - g.beam_d
    s.dim((g.rear_drip - 20, 0), (g.rear_drip - 20, zb), 12, f"{zb:.0f} clear")
    zn = g.z_beam_top["N"] - g.beam_d
    s.dim((g.front_drip + 150, 0), (g.front_drip + 150, zn), -14, f"{zn:.0f} clear")
    s.dim((g.y_post["S"], -20), (g.y_post["N"], -20), -14, ftin(g.y_post["N"] - g.y_post["S"]))
    over = parking.headroom(g, t.y_nose)
    s.dim((t.y_nose + 2, room.tractor.height), (t.y_nose + 2, over), 0, f"{over - room.tractor.height:.0f} over")
    s.dim((g.rear_drip, -g.con.pier_depth_in - 10), (g.front_drip, -g.con.pier_depth_in - 10), -10, f"roof {ftin(g.plan_depth)} on the ground")
    s.dim((t.y_nose, 104), (t.y_tail, 104), 0, f"{room.tractor.length:g}")
    s.text((g.front_drip + 40, 45), f"tail {abs(t.spare_depth):.0f} in {'inside' if t.spare_depth >= 0 else 'outside'}\nthe drip line", 7.5, ha="left", color=TRACTOR)
    s.leader(((g.y_post["S"] + g.y_post["N"]) / 2 + 30, g.z_ns_top - (g.z_ns_top - g.z_ns_foot) * (0.5 + 30 / (g.y_post["N"] - g.y_post["S"]))), (g.front_drip + 62, 92), f"partition diagonal: two {k.diagonal_ns},\none on each side of the posts", 7.5)
    s.text((g.y_post["N"] + 24, -g.con.pier_depth_in / 2), f"{k.pier_dia_in:g} in x {g.con.pier_depth_in / 12:g} ft pier", 7.5, ha="left")
    s.text((g.rear_drip - 20, g.zc(0) + 40), "S", 14)
    s.text((g.front_drip + 40, g.zc(0) + 40), "N", 14)
    return s


def elevation(p: P, c: P, g: P, room: P, ln: str) -> Sheet:
    word = "Front (north) side, looking south" if ln == "N" else "Rear (south) line seen from the stalls, looking south"
    s = Sheet(f"{g.con.id}: {word[0].lower() + word[1:]}", f"{g.con.id}_{'front' if ln == 'N' else 'rear'}")
    s.stamp = STAMP
    if ln == "S":
        s.text((0, -g.con.pier_depth_in - 14), "The dashed boxes are parked tractors, seen in front of the bracing: they stop 2 in short of it.", 8)
    k = c.common
    flip = -1  # looking south, east is on the left
    y = g.y_post[ln]
    for x in g.post_x:
        r, q = k.pier_dia_in / 2, k.pedestal_square_in / 2
        s.poly([(flip * x - r, -g.con.pier_depth_in), (flip * x + r, -g.con.pier_depth_in), (flip * x + r, -k.pedestal_below_grade_in), (flip * x - r, -k.pedestal_below_grade_in)], "pier", 1)
        s.poly([(flip * x - q, -k.pedestal_below_grade_in), (flip * x + q, -k.pedestal_below_grade_in), (flip * x + q, g.z_pier_top), (flip * x - q, g.z_pier_top)], "pier", 1)
    s.line((-g.array_w / 2 - 30, 0), (g.array_w / 2 + 30, 0), "GRADE", "-", 1.4, "#5d4037")
    near = {"post", "cleat", "beam", "seat_block", "diag_ew", "spacer", "rafter_bent", "rafter_field"} | ({"diag_ns"} if ln == "N" else set())
    for m in g.members:
        if m.role not in near or abs((m.a[1] + m.b[1]) / 2 - y) > 25 and m.role not in ("rafter_bent", "rafter_field", "diag_ns"):
            continue
        if m.role == "spacer" and not m.id.startswith(f"DE{ln}"):
            continue
        cs = corners(m)
        if m.role.startswith("rafter"):  # cut where it crosses the beam
            z = g.zc(g.y_beam[ln])
            t = g.rafter_b / 2
            x = flip * m.a[0]
            s.poly([(x - t, z - g.half_v), (x + t, z - g.half_v), (x + t, z + g.half_v), (x - t, z + g.half_v)], "rafter", 5)
            continue
        s.poly(_hull([(flip * q[0], q[2]) for q in cs]), KIND[m.role], float(cs[:, 1].mean()), m.role.upper())
    tr = room.tractor
    for st in room.stalls:
        x = flip * st.x
        a = [(x - tr.width / 2, 1), (x + tr.width / 2, 1), (x + tr.width / 2, tr.height), (x - tr.width / 2, tr.height)]
        for q, r in zip(a, a[1:] + a[:1], strict=True):
            s.line(q, r, "TRACTOR", "--", 1.3, TRACTOR)
        s.dim((x - st.width_above / 2, 112), (x + st.width_above / 2, 112), 0, f"{st.width_above:.1f} clear")
        s.dim((x - st.width_ground / 2, 10), (x + st.width_ground / 2, 10), 0, f"{st.width_ground:.1f} at the piers")
        s.text((x, 60), f"stall {st.bay + 1}: tractor box\n{tr.width:g} x {tr.height:g}", 7.5, color=TRACTOR)
    for a, b in itertools.pairwise(g.post_x):
        s.dim((flip * b, -30), (flip * a, -30), -12, ftin(b - a))
    zb = g.z_beam_top[ln] - g.beam_d
    s.dim((-g.array_w / 2 - 20, 0), (-g.array_w / 2 - 20, zb), 10, f"{zb:.0f}")
    s.text((-g.array_w / 2 - 20, zb + 30), "E", 14)
    s.text((g.array_w / 2 + 20, zb + 30), "W", 14)
    return s


def joint(p: P, c: P, g: P) -> Sheet:
    """The rear end post seen from the south: beam, slotted bolts, cleats, seat block, and the screws of both diagonals."""
    k = c.common
    s = Sheet(f"{g.con.id}: beam and diagonals at a rear end post, seen from the south, everything drawn see-through", f"{g.con.id}_joint")
    s.stamp = STAMP
    x, zt = g.post_x[0], g.z_beam_top["S"]
    zb, h = zt - g.beam_d, g.post_w / 2

    def rect(x0, x1, z0, z1, kind, depth):
        s.poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], kind, depth)

    west = -(g.con.beam_end_x - max(g.post_x))
    rect(west, 34, zb, zt, "beam", 1)
    rect(-SECTIONS["2x8"][1] / 2, SECTIONS["2x8"][1] / 2, zb - k.seat_block_length_in, zb, "block", 1)
    for m in g.members:
        if m.role == "cleat" and m.id.startswith("CS0"):
            z0 = float(m.a[2]) - SECTIONS["2x10"][1] / 2
            xa, xb = sorted((float(m.a[0]) - x, float(m.b[0]) - x))
            rect(xa, xb, z0, z0 + SECTIONS["2x10"][1], "block", 2)
            for i in range(k.cleat_screw_columns):
                for t in range(k.cleat_screw_rows):
                    s.circle(((xa + xb) / 2 + 3.0 * (i - (k.cleat_screw_columns - 1) / 2), float(m.a[2]) + 3.0 * (t - (k.cleat_screw_rows - 1) / 2)), 0.25, "SCREW")
    z_top = g.z_post_top["S"]
    for a, b in (((-h, g.z_post_bot), (-h, z_top)), ((h, g.z_post_bot), (h, z_top)), ((-h, z_top), (h, z_top)), ((-h, g.z_post_bot), (h, g.z_post_bot))):
        s.line(a, b, "POST", "-", 1.8)
    for t in range(k.beam_bolts_per_end):
        z = zt - g.beam_d / 2 + k.beam_bolt_spacing_in * (t - (k.beam_bolts_per_end - 1) / 2)
        s.circle((0, z), p.frame.beam_bolt_dia_in / 2, "BOLT")
        for e in (-1, 1):
            w = k.beam_slot_half_in + p.frame.beam_bolt_dia_in / 2
            s.line((-w, z + e * 0.4), (w, z + e * 0.4), "SLOT", "-", 0.8)
    q = next(v for v in g.pairs if v.name == "DES0")
    for i in k.screw_columns_in:
        for z in q.rows:
            s.circle((i, float(q.a[2]) + z), 0.25, "SCREW")
    ang = math.radians(q.angle)
    d, n = (math.cos(ang), math.sin(ang)), (-math.sin(ang), math.cos(ang))
    a0, a1 = (-q.past * d[0], float(q.a[2]) - q.past * d[1]), (36 * d[0], float(q.a[2]) + 36 * d[1])
    for e in (-1, 1):
        s.line((a0[0] + e * q.d / 2 * n[0], a0[1] + e * q.d / 2 * n[1]), (a1[0] + e * q.d / 2 * n[0], a1[1] + e * q.d / 2 * n[1]), "DIAGONAL", "-", 1.2, "#8a6a3a")
    s.line((a0[0] - q.d / 2 * n[0], a0[1] - q.d / 2 * n[1]), (a0[0] + q.d / 2 * n[0], a0[1] + q.d / 2 * n[1]), "DIAGONAL", "-", 1.2, "#8a6a3a")
    rect(-k.pedestal_square_in / 2, k.pedestal_square_in / 2, 0, g.z_pier_top, "pier", 0)
    s.leader((-0.3, zt - g.beam_d / 2), (46, zt + 8), f"{k.beam_bolts_per_end} bolts 3/4 in, {k.beam_bolt_spacing_in:g} in apart, in level slots\n{k.beam_slot_half_in:g} in free each way: they hold the beam down\nand against the post, never sideways", 8, ha="left")
    s.leader((h + 6, zt - 6), (46, zt - 12), f"2x10 cleat, {k.cleat_length_in:g} in, {k.cleat_screw_columns * k.cleat_screw_rows} SDS 1/4 x 4-1/2 into the beam;\nits end bears on the post. Shim again after the post dries", 8, ha="left")
    s.leader((2, zb - 8), (46, zb - 14), f"seat block of three 2x8 under the beam, {k.seat_block_bolts} bolts", 8, ha="left")
    s.leader((2, float(q.a[2])), (46, 14), f"rear diagonal: {k.diagonal} on each face, {q.screws // 2} SDS 1/4 x 4-1/2 each,\njoint {q.a[2]:g} in above grade", 8, ha="left")
    s.dim((-22, 0), (-22, zb), 0, f"{zb:.0f} under the beam")
    return s


def roof_plan(p: P, c: P, g: P) -> Sheet:
    s = Sheet(f"{g.con.id} roof framing from above: rails, rafters and flat diagonals, with the way wind goes to the ground", f"{g.con.id}_roof")
    s.stamp = STAMP
    timbers(s, g, (0, 1), 2, 1, ("post", "beam", "rafter_bent", "rafter_field", "blocking", "roof_block", "pair_block", "roof_diag", "cleat"))
    cs = math.cos(g.theta)
    for x, u, w, up in g.panels:
        s.poly([(x, u * cs), (x + w, u * cs), (x + w, (u + up) * cs), (x, (u + up) * cs)], "panel", 900, "PANELS", fill=False)
    for x in g.rail_x or []:
        s.line((x, g.rear_drip), (x, g.front_drip), "RAIL", "-", 1.2, "#5b6b8c")
    top, side = g.front_drip, g.array_w / 2
    s.text((0, g.rear_drip - 14), "wind from the north or south: rafters -> posts -> partition diagonals -> north piers", 8)
    s.text((0, g.rear_drip - 24), "wind from the east or west: north half of the roof -> flat diagonals -> rear line; rear line -> rear diagonals -> south piers;", 8)
    s.text((0, g.rear_drip - 34), "the turning that this causes goes into the partition diagonals of the two ends as a pair", 8)
    s.leader((g.roof[0].a[0] + 40, g.roof[0].a[1] - 45) if g.roof else (0, 0), (-side - 90, 60), "flat 2x6 under\nthe rafters", 7.5, ha="left")
    s.leader((g.post_x[0], g.y_beam["S"]), (-side - 90, 20), "3-2x12 beam", 7.5, ha="left")
    s.dim((side, g.rear_drip), (side, g.front_drip), -20, ftin(g.plan_depth))
    s.text((-side - 60, top), "N up", 10)
    return s


TONE = {"post": "new", "diag_ns": "temp", "diag_ew": "temp", "roof_diag": "steel_new", "packing": "stone", "spacer": "stone"}


def iso(p: P, c: P, g: P, out: Path) -> str:
    """Two views in three dimensions: as it would stand, from the south-east, and the timber from the open side. Parallel projection, so sizes can be compared."""
    k = c.common
    slope, up = np.array([0, math.cos(g.theta), math.sin(g.theta)]), np.array([0, -math.sin(g.theta), math.cos(g.theta)])

    def on_roof(x, u, off):
        return np.array([x, 0, g.zc(0)]) + u * slope + off * up

    frame, roof = [], []
    for m in g.members:
        t, d = SECTIONS[m.section]
        faces = r3.box((m.a + m.b) / 2, m.b - m.a, m.depth_dir, (float(np.linalg.norm(m.b - m.a)), t, d))
        if m.role == "post":  # the box runs to its high corner; the top is cut to the roof's slope
            z = max(m.a[2], m.b[2])
            y = float(m.a[1])
            faces = r3.box((m.a[0], y, (min(m.a[2], m.b[2]) + z) / 2), (0, 0, 1), (0, 1, 0), (abs(m.b[2] - m.a[2]) + 2 * g.post_w, t, d))
            faces = r3.clip(faces, on_roof(m.a[0], 0, g.rafter_d / 2), up)
            faces = r3.clip(faces, (0, 0, g.z_post_bot), (0, 0, -1))
        frame.append(r3.Solid(m.id, faces, TONE.get(m.role, "built")))
    for ln in "SN":
        for i, x in enumerate(g.post_x):
            q, top = k.pedestal_square_in, g.z_pier_top
            frame.append(r3.Solid(f"pier{ln}{i}", r3.box((x, g.y_post[ln], top / 2), (1, 0, 0), (0, 0, 1), (q, q, top)), "concrete"))
            s = p.connectors.mpb_sleeve_height_in + g.z_post_bot - top
            frame.append(r3.Solid(f"base{ln}{i}", r3.box((x, g.y_post[ln], top + s / 2), (1, 0, 0), (0, 0, 1), (g.post_w + 0.3, g.post_w + 0.3, s)), "steel"))
    lift = g.rafter_d / 2 + p.frame.stack_rafter_to_panel_in + g.panel_t / 2
    for i, (x, u, w, h) in enumerate(g.panels):
        roof.append(r3.Solid(f"panel{i}", r3.box(on_roof(x + w / 2, u + h / 2, lift), (1, 0, 0), up, (w, h, g.panel_t)), "panel"))
    focus = [v for q in [*frame, *roof] for f in q.faces for v in f]
    pic = guide_pic.Pic()
    south, north = r3.Camera(150, 28), r3.Camera(35, 20)
    pic.view([*frame, *roof], south, focus, (20, 100, 780, 800), margin=8)
    pic.view(frame, north, focus, (800, 100, 780, 800), margin=8)
    pic.text((20, 24), STAMP, 14, color=guide_pic.RED, weight="bold")
    pic.text((20, 62), f"{g.con.id}: one canopy in three dimensions, {g.con.tilt_deg:g} degrees", 17, weight="bold")
    pic.text((410, 880), f"from the south-east, with its {len(g.panels)} panels", 15, ha="center")
    pic.text((1190, 880), "from the north-east (open side in front), without the panels", 15, ha="center")
    pic.text((20, 940), "Yellow: posts. Green: diagonals. Red: flat diagonals under the rafters. Dark grey: spacers and packing. Light: beams, rafters, blocking.", 13)
    pic.text((20, 970), "Screws, bolts, rails and the concrete below the ground are not drawn. The second canopy is the same.", 13)
    name = f"{g.con.id}_iso"
    pic.save(out / f"{name}.png")
    return name


def draw(p: P, c: P, g: P, out: Path, full: bool = False) -> list[str]:
    room = parking.parking(c, g)
    sheets = [plan(p, c, g, room), section(p, c, g, room)]
    if full:
        sheets += [elevation(p, c, g, room, "N"), elevation(p, c, g, room, "S"), roof_plan(p, c, g), joint(p, c, g)]
    for q in sheets:
        q.save(out)
    return [q.name for q in sheets] + ([iso(p, c, g, out)] if full else [])


__all__ = ["FILL", "draw"]
