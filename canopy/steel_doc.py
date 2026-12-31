"""Pictures, drawings, 3D model, tables and documents of the current plan (steel.py) -> docs/plan/."""

from __future__ import annotations

import hashlib
import math

import numpy as np

from . import guide_pic, solar, steel
from . import render3d as r3
from .cad import _fix_step_timestamp
from .drawings import FILL, Sheet
from .params import MM_PER_IN, P
from .steel import OUT, feet_inches, frac, write_csv

STAMP = "NOT FOR CONSTRUCTION: waiting for the engineers. See docs/plan/plan.md"
EW, UP = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
TONE = {"post": "steel", "saddle": "steel", "angle": "steel", "bolt": "steel", "beam": "built", "cross": "built", "rail": "rail", "foot": "steel", "panel": "panel", "pier": "concrete"}


# ---- parts --------------------------------------------------------------------------------------------------------------
def parts(p: P, c: P, g: P) -> list[P]:
    """Every part as a box (or a round), with its size along `x_dir`, across, and along `z_dir`."""
    slope, normal = np.array([0, g.cs, g.sn]), np.array([0, -g.sn, g.cs])
    out = []

    def at(x, u, h):
        y, z = g.pt(u, h)
        return np.array([x, y, z])

    def add(role, name, center, x_dir, z_dir, size, **k):
        out.append(P(role=role, name=name, center=np.asarray(center, float), x_dir=x_dir, z_dir=z_dir, size=size, **k))

    sd, cl, top = c.saddle, c.clip, g.beam_d / 2
    for i, x in enumerate(g.post_x):
        for ln in "SN":
            u, (y, _z) = g.post_u[ln], g.seat[ln]
            n = f"{ln}{i + 1}"
            add("pier", f"pier {n}", (x, y, (g.z_pier_top - c.pier.depth_in) / 2), EW, UP, (c.pier.dia_in, c.pier.dia_in, c.pier.depth_in + g.z_pier_top), round=True)
            hi = g.post_top[ln] + 2
            add("post", f"post {n}", (x, y, (hi + g.foot) / 2), EW, UP, (c.post.side_in, c.post.side_in, hi - g.foot), cut=(at(x, u, -top - sd.seat_plate_in), normal))
            add("saddle", f"seat {n}", at(x, u, -top - sd.seat_plate_in / 2), slope, normal, (sd.seat_along_in, sd.seat_across_in, sd.seat_plate_in))
            for s in (-1, 1):
                add("saddle", f"side plate {n}{'we'[s > 0]}", at(x + s * (sd.gap_in + sd.side_plate_in) / 2, u, -top + sd.side_height_in / 2), slope, normal, (sd.seat_along_in, sd.side_plate_in, sd.side_height_in))
            for b in sd.bolts_along:
                add("bolt", f"saddle bolt {n}", at(x, u + b, -top + sd.bolt_above_seat_in), slope, EW, (1.1, 1.1, sd.gap_in + 2 * sd.side_plate_in + 1.0), round=True)
        for k in range(c.layout.beam_plies):
            add("beam", f"beam {i + 1} plank {k + 1}", at(x + (k - (c.layout.beam_plies - 1) / 2) * 1.5, g.length / 2, 0), slope, normal, (g.length, 1.5, g.beam_d))
        for j, u in enumerate(g.cross_u):
            face = u - g.cross_w / 2
            mid = top + cl.above_beam_in - cl.length_in / 2
            for s in (-1, 1):
                a, t = f"angle {i + 1}{'abcd'[j]}{'we'[s > 0]}", cl.thickness_in
                add("angle", a, at(x + s * (g.beam_w + t) / 2, face - cl.leg_in / 2, mid), slope, normal, (cl.leg_in, t, cl.length_in))
                add("angle", a, at(x + s * (g.beam_w / 2 + cl.leg_in / 2), face - t / 2, mid), EW, normal, (cl.leg_in, t, cl.length_in))
                add("bolt", a + " bolt", at(x + s * (g.beam_w / 2 + cl.gauge_in), u - t / 2, top + cl.cross_bolt_above_in), EW, slope, (1.0, 1.0, g.cross_w + t + 1.0), round=True)
            for b in cl.beam_bolts_below_top_in:
                add("bolt", f"crossing bolt {i + 1}{'abcd'[j]}", at(x, face - cl.gauge_in, top - b), slope, EW, (1.0, 1.0, g.beam_w + 2 * cl.thickness_in + 1.0), round=True)
    for j, u in enumerate(g.cross_u):
        ln = g.cross_half - 0.125
        for s in (-1, 1):
            add("cross", f"crossbeam {'abcd'[j]}{'we'[s > 0]}", at(s * (0.125 + ln / 2), u, g.cross_h), EW, normal, (ln, g.cross_w, g.cross_d))
        h = top + g.cross_d
        for x in g.foot_x:
            add("foot", f"foot {'abcd'[j]}", at(x, u - 0.9, h + 1.6), EW, normal, (1.5, 0.25, 3.2))
        add("rail", f"rail {'abcd'[j]}", at(0, u, g.panel_h0 - p.rail.height_in / 2), EW, normal, (g.rail_len, 1.2, p.rail.height_in))
    for r in range(p.layout.rows):
        for k in range(p.layout.cols):
            add("panel", f"panel {r + 1}-{k + 1}", at(-g.array_w / 2 + g.panel_w / 2 + k * (g.panel_w + p.layout.col_gap_in), -g.overhang + g.panel_h / 2 + r * (g.panel_h + p.layout.row_gap_in), g.panel_h0 + g.panel_t / 2),
                EW, normal, (g.panel_w, g.panel_h, g.panel_t))
    return out


def solid(q: P, tone: str | None = None) -> r3.Solid:
    if q.get("round"):
        z = q.z_dir * q.size[2] / 2
        return r3.Solid(q.name, r3.prism(q.center - z, q.center + z, q.size[0] / 2, 32 if q.role == "pier" else 16), tone or TONE[q.role], True)
    f = r3.box(q.center, q.x_dir, q.z_dir, q.size)
    if "cut" in q:
        f = r3.clip(f, *q.cut)
    return r3.Solid(q.name, f, tone or TONE[q.role])


def scene(pt: list[P], roles: str, new: str = "", keep=lambda q: True) -> list[r3.Solid]:
    hot = {"rail": "rail_new", "panel": "panel_new", "cross": "new", "beam": "new"}
    return [solid(q, hot.get(q.role, "steel_new") if q.role in new.split() else None) for q in pt if q.role in roles.split() and keep(q)]


def ground(q: P) -> P:
    """A pier or a post as seen above the ground."""
    h = q.center[2] + q.size[2] / 2
    return P({**q, "center": np.array([q.center[0], q.center[1], h / 2]), "size": (q.size[0], q.size[1], h)})


def corners(q: P) -> np.ndarray:
    y = np.cross(q.z_dir, q.x_dir)
    return np.array([q.center + a * q.size[0] / 2 * q.x_dir + b * q.size[1] / 2 * y + d * q.size[2] / 2 * q.z_dir for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)])


# ---- pictures -----------------------------------------------------------------------------------------------------------
def pictures(p: P, c: P, g: P, qn: P) -> None:
    pt = parts(p, c, g)
    up = [ground(q) if q.role in ("pier", "post") else q for q in pt]
    box = np.vstack([corners(q) for q in up if q.role == "panel"] + [corners(q) for q in up if q.role == "pier"])
    allr = "pier post saddle angle bolt beam cross foot rail"

    def new(title, sub=""):
        pic = guide_pic.Pic()
        pic.text((24, 26), "NOT FOR CONSTRUCTION - waiting for the engineers", 12, color=guide_pic.RED, weight="bold")
        pic.text((24, 62), title, 21, weight="bold")
        if sub:
            pic.text((24, 98), sub, 13)
        return pic

    v = new("One canopy: six steel posts, three sloped beams, four crossbeams, 20 panels", "No diagonals. The second canopy is the same.")
    v.view(scene(up, allr + " panel"), r3.Camera(150, 24), box, (20, 120, 780, 760))
    b = v.view(scene(up, allr), r3.Camera(28, 16), box, (800, 120, 780, 760))
    v.text((410, 900), "from the south-east", 14, ha="center")
    v.text((1190, 900), "from the north-east, panels left out", 14, ha="center")
    v.note(b, (g.post_x[0], g.seat["N"][0], 50), "galvanized steel post, 6 in square,\nfoot " + feet_inches(-g.foot) + " down, in concrete", (-330, 190), 12)
    v.note(b, (g.post_x[2], *g.pt(100, 0)), "sloped beam: three 2x12", (-20, 330), 12)
    v.note(b, (60, *g.pt(g.cross_u[3], g.cross_h)), "crossbeam: 4x8", (30, -90), 12)
    save(v, "overview.png")

    # one post, one step at a time
    steps = [
        ("1", "Drill the holes, stand the posts, pour", "pier post saddle", "post saddle"),
        ("2", "Lay the sloped beams in the saddles and bolt them", "pier post saddle beam", "beam"),
        ("3", "Bolt on the angles, then the crossbeams", "pier post saddle beam angle cross bolt", "angle cross"),
        ("4", "Screw the rails to the crossbeams, then clamp the panels", allr + " panel", "rail panel"),
    ]
    sd, cl = c.saddle, c.clip
    for num, title, roles, hot in steps:
        v = new(f"Step {num}: {title}")
        view = v.view(scene(up, roles, hot, (lambda q: q.role != "panel" or q.name.startswith("panel 2") or int(q.name.split("-")[1]) < 6)), r3.Camera(150 if num != "4" else 160, 26), box, (20, 120, 1000, 800))
        if num == "1":
            for a_, b_, off in (((g.post_x[0], g.seat["S"][0], 0), (g.post_x[1], g.seat["S"][0], 0), (0, 60)), ((g.post_x[1], g.seat["S"][0], 0), (g.post_x[2], g.seat["S"][0], 0), (0, 60))):
                v.dim(view, a_, b_, off, feet_inches(b_[0] - a_[0]))
            v.dim(view, (g.post_x[2], g.seat["S"][0], 0), (g.post_x[2], g.seat["N"][0], 0), (60, 20), feet_inches(g.seat["N"][0] - g.seat["S"][0]))
            rows = [("3", "", f"south posts, {feet_inches(g.post_len['S'])} long,\nabout {round(qn.post_lb['S'], -1):.0f} lb"), ("3", "", f"north posts, {feet_inches(g.post_len['N'])} long,\nabout {round(qn.post_lb['N'], -1):.0f} lb"), ("", "", "")]
            rows[2] = (f"{qn.concrete_yd3 / 2:.1f}", "", "cubic yards of concrete in the holes")
            tip = (f"Holes {c.pier.dia_in:g} in wide, {feet_inches(c.pier.depth_in)} deep.\nPost foot {c.post.bottom_cover_in:g} in above the bottom of the hole.\nSaddles all face the same way, high side north.\nNobody goes into a hole.\n"
                   f"Middle of the seat above the ground:\n  south {feet_inches(g.seat['S'][1])}, north {feet_inches(g.seat['N'][1])}.\nBrace each post two ways. Check height, line and\nplumb again before the concrete sets.")
        elif num == "2":
            rows = [("3", "", f"beams of three 2x12, {feet_inches(g.length)} long,\nabout {round(qn.beam_lb, -1):.0f} lb each"), ("12", "", f"bolts {frac(sd.bolt_dia_in)} x 7-1/2 in")]
            tip = (f"Screw the three planks together on the ground.\nLow end {feet_inches(g.post_u['S'])} down the slope from the middle\nof the south saddle.\nCut the beam's lower edges at the saddles by {frac(sd.beam_chamfer_in)} in.\nFill the 1/4 in of play with galvanized shims.\n"
                   "Drill through the holes in the plates.")
        elif num == "3":
            rows = [("24", "", f"steel angles, {feet_inches(cl.length_in)} long"), ("8", "", f"crossbeams 4x8, {feet_inches(g.cross_half - 0.125)} long,\nabout {round(qn.cross_lb, -1):.0f} lb each"), ("24", "", f"bolts {frac(cl.bolt_dia_in)} x 7 in, through the beam"), ("24", "", f"bolts {frac(cl.bolt_dia_in)} x 5 in, through the crossbeam")]
            tip = ("Crossbeams, middle of each, from the low end\nof the beam: " + ", ".join(feet_inches(u) for u in g.cross_u[:2]) + ",\n" + ", ".join(feet_inches(u) for u in g.cross_u[2:]) + ".\nAngles on the downhill side of each crossbeam.\nThe two pieces meet over the middle beam.")
        else:
            rows = [("4", "", f"rail lines, {feet_inches(g.rail_len)} long"), ("40", "", "feet with lag screws"), ("20", "", "panels")]
            tip = ("Rails lie along the top of the crossbeams.\nA foot every " + feet_inches(g.foot_x[1] - g.foot_x[0]) + ".\nStart with the upper row of panels.\nGrounding and wiring: see the electrical design.")
        y = v.parts_box(rows, width=430, title="For one canopy")
        v.warning((1140, y + 110), tip, 11.5)
        if num == "2":
            t = np.array([g.post_x[2], *g.pt(g.post_u["S"], -2)])
            v.magnify(view, t, scene(up, "post saddle beam bolt", "saddle", lambda q: "crossing" not in q.name and "angle" not in q.name), r3.Camera(125, 18), 15, (1290, 720), 230)
        if num == "3":
            t = np.array([g.post_x[2], *g.pt(g.cross_u[1] - 2, g.beam_d / 2)])
            v.magnify(view, t, scene(up, "beam angle cross bolt", "angle"), r3.Camera(148, 22), 14, (1290, 740), 230)
        save(v, f"step{num}.png")


def save(pic: guide_pic.Pic, name: str) -> None:
    pic.save(OUT / name)
    if pic.faults:
        raise ValueError(f"{name}: " + "; ".join(pic.faults))


# ---- drawings -----------------------------------------------------------------------------------------------------------
def drawings(p: P, c: P, g: P) -> None:
    qn_posts = 2 * len(g.post_x) * p.layout.modules
    pt = parts(p, c, g)
    kind = {"post": "steel", "saddle": "steel", "angle": "steel", "beam": "beam", "cross": "rafter", "rail": "rail", "panel": "panel", "pier": "pier", "foot": "steel", "bolt": "steel"}
    Sheet.stamp = STAMP
    from .drawings import _hull

    def draw(s, roles, i, j, k, sign, keep=lambda q: True):
        for q in pt:
            if q.role in roles.split() and keep(q):
                pts = corners(q)
                if "cut" in q:
                    pts = np.vstack(r3.clip(r3.box(q.center, q.x_dir, q.z_dir, q.size), *q.cut))
                s.poly(_hull([(a[i], a[j]) for a in pts]), kind[q.role], sign * float(q.center[k]) + {"bolt": 500}.get(q.role, 0), q.role.upper())

    # layout of both canopies
    s = Sheet("P1 Where the holes go: both canopies, seen from above, north up", "P1_layout")
    pitch = g.array_w + p.layout.module_gap_ft * 12
    ys, yn = g.seat["S"][0], g.seat["N"][0]
    for m in (0, 1):
        x0 = m * pitch
        lo, hi = g.pt(-g.overhang, g.panel_h0)[0], g.pt(g.length + g.overhang, g.panel_h0)[0]
        s.poly([(x0 - g.array_w / 2, lo), (x0 + g.array_w / 2, lo), (x0 + g.array_w / 2, hi), (x0 - g.array_w / 2, hi)], "panel", -9, "PANELS", False)
        for x in g.post_x:
            for y in (ys, yn):
                s.circle((x0 + x, y), c.pier.dia_in / 2, "PIER", FILL["pier"])
                s.poly([(x0 + x + a * 3, y + b * 3) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "steel", 5, "POST")
        s.dim((x0 + g.post_x[0], ys), (x0 + g.post_x[1], ys), -52)
        s.dim((x0 + g.post_x[1], ys), (x0 + g.post_x[2], ys), -52)
        s.dim((x0 - g.array_w / 2, hi), (x0 + g.array_w / 2, hi), 24, "panels " + feet_inches(g.array_w))
    s.dim((g.post_x[2], ys), (pitch + g.post_x[0], ys), -52)
    s.dim((g.post_x[0], ys), (g.post_x[0], yn), 75)
    s.dim((g.post_x[0], ys), (g.post_x[1], yn), 0, "diagonal " + feet_inches(math.hypot(g.post_x[1] - g.post_x[0], yn - ys)))
    s.text((pitch / 2, (ys + yn) / 2), f"open lane\n{p.layout.module_gap_ft:g} ft between panels", 9)
    s.save(OUT / "drawings", size=(18, 6))

    s = Sheet("P2 Section through a post pair, looking west", "P2_section")
    x = g.post_x[0]
    draw(s, "pier post saddle beam cross rail panel angle foot", 1, 2, 0, 1, lambda q: q.role in ("cross", "rail", "panel") or abs(q.center[0] - x) < 12)
    s.line((-60, 0), (210, 0), "GRADE", "-", 1.6, "#5a4632")
    y0 = g.pt(0, -g.beam_d / 2)
    s.dim((y0[0], 0), y0, 30, feet_inches(y0[1]))
    for ln, off in (("S", -14), ("N", -40)):
        s.dim((g.seat[ln][0], 0), g.seat[ln], off, feet_inches(g.seat[ln][1]))
    s.dim((g.pt(g.length + g.overhang, 0)[0] + 5, 0), (g.pt(g.length + g.overhang, 0)[0] + 5, g.panel_high), -34, "highest " + feet_inches(g.panel_high))
    s.dim((ys, -c.pier.depth_in), (yn, -c.pier.depth_in), -16)
    s.dim((yn + 18, 0), (yn + 18, -c.pier.depth_in), 14, feet_inches(c.pier.depth_in))
    s.dim((yn, 0), (yn, g.foot), 11, feet_inches(-g.foot))
    s.text((ys, -c.pier.depth_in - 6), f"{c.pier.dia_in:g} in round", 8)
    s.text((-45, 4), "ground", 8)
    s.save(OUT / "drawings", size=(12, 11))

    sd = c.saddle
    s = Sheet("P3 Saddle, welded to the top of every post (12 alike). Left: along the beam. Right: from the end of the beam", "P3_saddle")
    a, w, h, t, sp = sd.seat_along_in, sd.seat_across_in, sd.side_height_in, sd.seat_plate_in, sd.side_plate_in
    rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    s.poly(rect(-a / 2, 0, a / 2, h), "steel", 1, "PLATE")
    s.poly(rect(-a / 2, -t, a / 2, 0), "steel", 1, "PLATE")
    k = g.sn / g.cs
    s.poly([(-3 / g.cs, -t), (3 / g.cs, -t), (3 / g.cs - 9 * k, -t - 9), (-3 / g.cs - 9 * k, -t - 9)], "steel", 0, "POST")
    for b in sd.bolts_along:
        s.circle((b, sd.bolt_above_seat_in), (sd.bolt_dia_in + 1 / 16) / 2, "BOLTS", "white")
    s.dim((-a / 2, 0), (-a / 2, h), 2.2, frac_in(h))
    s.dim((a / 2, 0), (a / 2, sd.bolt_above_seat_in), -2.2, frac_in(sd.bolt_above_seat_in))
    s.dim((sd.bolts_along[0], h), (sd.bolts_along[1], h), 1.4, frac_in(sd.bolts_along[1] - sd.bolts_along[0]))
    s.dim((-a / 2, h), (a / 2, h), 3.0, frac_in(a))
    s.text((0, -11.5), f"post cut at {c.layout.tilt_deg:g} degrees; uphill (north) is to the right", 9)
    o = 22
    s.poly(rect(o - w / 2, -t, o + w / 2, 0), "steel", 1, "PLATE")
    for e in (-1, 1):
        x0 = o + e * sd.gap_in / 2
        s.poly(rect(min(x0, x0 + e * sp), 0, max(x0, x0 + e * sp), h), "steel", 1, "PLATE")
    s.poly(rect(o - 3, -t - 9, o + 3, -t), "steel", 0, "POST")
    s.poly(rect(o - g.beam_w / 2, 0, o + g.beam_w / 2, g.beam_d), "beam", 0, "BEAM")
    s.dim((o - sd.gap_in / 2, g.beam_d), (o + sd.gap_in / 2, g.beam_d), 1.4, "gap " + frac_in(sd.gap_in))
    c0, c1 = o - g.beam_w / 2, o + g.beam_w / 2
    for x0, e in ((c0, 1), (c1, -1)):
        s.poly([(x0, 0), (x0 + e * sd.beam_chamfer_in, 0), (x0, sd.beam_chamfer_in)], "steel", 2, "WELDS")
    s.dim((o - w / 2, -t), (o + w / 2, -t), -1.8, frac_in(w))
    s.line((-16, -18), (32, -18), "NOTES", "-", 0.1, "white")
    s.text((11, -14.5), f"Plates: seat {frac(t)} in, sides {frac(sp)} in, ASTM A36. Fillet welds {frac(sd.weld_in)} in (E70): both sides of each side plate, all round the post.\n"
           f"Holes 13/16 in for {frac(sd.bolt_dia_in)} in bolts. Vent hole close under the seat, size by the galvanizer; foot of the post open. Hot-dip galvanize after all welding and drilling.", 8.5)
    s.save(OUT / "drawings", size=(12, 9))

    cl = c.clip
    s = Sheet("P4 Crossbeam on a sloped beam. Left: looking along the crossbeam. Right: the two legs of an angle (24 left-hand, 24 right-hand)", "P4_crossing")
    top, face = g.beam_d, -g.cross_w / 2
    s.poly(rect(-14, 0, 12, top), "beam", 0, "BEAM")
    s.poly(rect(face, top, -face, top + g.cross_d), "rafter", 0, "CROSSBEAM")
    lo = top + cl.above_beam_in - cl.length_in
    s.poly(rect(face - cl.leg_in, lo, face, lo + cl.length_in), "steel", 2, "ANGLE")
    for b in cl.beam_bolts_below_top_in:
        s.circle((face - cl.gauge_in, top - b), 0.5, "BOLTS", "white")
    s.poly(rect(face - cl.thickness_in - 0.5, top + cl.cross_bolt_above_in - 0.3, -face + 0.6, top + cl.cross_bolt_above_in + 0.3), "steel", 3, "BOLTS")
    s.text((-11, 2), "downhill", 9)
    s.text((8, 2), "uphill", 9)
    s.text((0, -2.2), "The other angle is on the far side of the beam. Slope drawn level.", 8.5)
    lower = cl.length_in - cl.above_beam_in
    for o, x, holes in ((24, cl.gauge_in, [lower - b for b in cl.beam_bolts_below_top_in]), (38, cl.leg_in - cl.gauge_in, [lower + cl.cross_bolt_above_in])):
        s.poly(rect(o, 0, o + cl.leg_in, cl.length_in), "steel", 0, "ANGLE")
        corner = 0 if x == cl.gauge_in else cl.leg_in
        for n, hh in enumerate(sorted(holes)):
            s.circle((o + x, hh), (cl.bolt_dia_in + 1 / 16) / 2, "BOLTS", "white")
            s.dim((o + cl.leg_in, 0), (o + cl.leg_in, hh), -1.6 - 1.6 * n, "" if hh < 3 else frac_in(hh))
            if hh < 3:
                s.text((o + cl.leg_in + 0.9, hh + 0.6), frac_in(hh), 7.5, color="#1f4e9c")
        s.dim((o + min(x, corner), cl.length_in), (o + max(x, corner), cl.length_in), 1.4, frac_in(cl.gauge_in))
        s.dim((o, 0), (o, cl.length_in), 1.6, frac_in(cl.length_in))
    s.text((26, -2.2), "leg on the beam,\nseen from the west", 8.5)
    s.text((40, -2.2), "leg on the crossbeam,\nseen from the south", 8.5)
    s.text((17, -5.6), f"Drawn: the angle for the WEST side of a beam. {cl.name}, ASTM A36, holes 11/16 in for {frac(cl.bolt_dia_in)} in bolts, hot-dip galvanized after drilling.\nThe angles on the two sides of a beam are mirror images: order 24 left-hand and 24 right-hand. Widths are measured from the corner of the angle; see P6 for the pair.", 8.5)
    s.line((-16, -8), (44, -8), "NOTES", "-", 0.1, "white")
    s.save(OUT / "drawings", size=(15, 8))

    # the whole post, for the fabricator; drawn upright, looking west
    s = Sheet("P5 Posts with their saddles, looking west (north is to the right). For both canopies", "P5_posts")
    for x0, ln, word in ((0, "S", "SOUTH"), (110, "N", "NORTH")):
        half = c.post.side_in / 2
        long, short = g.post_len[ln], g.post_len[ln] - c.post.side_in * k
        s.poly([(x0 - half, 0), (x0 + half, 0), (x0 + half, long), (x0 - half, short)], "steel", 0, "POST")
        m = np.array([x0, (long + short) / 2])
        e1, e2 = np.array([g.cs, g.sn]), np.array([-g.sn, g.cs])
        for u0, u1, h0, h1 in ((-a / 2, a / 2, 0, t), (-a / 2, a / 2, t, t + h)):
            s.poly([tuple(m + u * e1 + v * e2) for u, v in ((u0, h0), (u1, h0), (u1, h1), (u0, h1))], "steel", 1, "PLATE")
        for b in sd.bolts_along:
            s.circle(tuple(m + b * e1 + (t + sd.bolt_above_seat_in) * e2), 0.6, "BOLTS", "white")
        s.circle((x0, 12), 0.6, "BOLTS", "white")
        s.dim((x0 + half, 0), (x0 + half, long), -14, feet_inches(long))
        s.dim((x0 - half, 0), (x0 - half, short), 12, feet_inches(short))
        s.text((x0, -11), f"{word} post, {qn_posts // 2} pieces\n{feet_inches(long)} on the north side\n{feet_inches(short)} on the south side", 11)
    s.line((-60, -52), (170, -52), "NOTES", "-", 0.1, "white")
    s.text((55, -38), f"{c.post.name}, ASTM A500 Grade C. Top cut at {c.layout.tilt_deg:g} degrees, saddle as P3 with its two bolt holes in line north-south.\n"
           "Lengths to the tube, without the saddle: +/- 1/8 in.\n"
           "Vent hole close under the seat on the low side, size by the galvanizer, plugged afterwards; foot open.\n"
           "One 3/4 in hole through both east and west walls 12 in above the foot, for a #5 bar 18 in long that holds the post in the concrete.\n"
           "Hot-dip galvanize (ASTM A123) after all welding and drilling. Mark each post S or N.", 8.5)
    s.save(OUT / "drawings", size=(14, 14))

    pic = guide_pic.Pic()
    pic.text((24, 26), "NOT FOR CONSTRUCTION - waiting for the engineers", 12, color=guide_pic.RED, weight="bold")
    pic.text((24, 62), "P6 The pair of angles at one crossing, seen from the south-east", 21, weight="bold")
    pair = [q for q in parts(p, c, g) if q.name.startswith("angle 2b") and q.role == "angle"]
    full = [q for q in parts(p, c, g) if (q.name.startswith("angle 2b") and q.role == "angle") or q.name == "crossing bolt 2b" or q.name.startswith("angle 2b")]
    view = pic.view([solid(q, "new" if q.role == "angle" else None) for q in full], r3.Camera(150, 22), np.vstack([corners(q) for q in pair]), (250, 130, 1100, 720))
    for x, word, off in ((-1, "WEST side of the beam", (-150, 170)), (1, "EAST side of the beam", (130, 170))):
        pic.note(view, tuple(next(q for q in pair if q.name.endswith("we"[x > 0])).center), word, off, 14)
    pic.text((800, 930), f"The beam lies between them. The end with one hole is up. {qn_posts * 2} west and {qn_posts * 2} east pieces for both canopies.", 14, ha="center")
    pic.save(OUT / "drawings" / "P6_angle_pair.png")


def frac_in(v: float) -> str:
    return feet_inches(v, 16)


def step_file(p: P, c: P, g: P) -> None:
    """Written only when the parts change: the exporter numbers its lines differently on every run. The header carries the parts' fingerprint."""
    path = OUT / "canopy.step"
    text = repr([[q.role, q.name, *(np.round(np.asarray(v, float), 4).tolist() for v in (q.center, q.x_dir, q.z_dir, q.size, *q.get("cut", ())))] for q in parts(p, c, g)])
    mark = "parts " + hashlib.sha256(text.encode()).hexdigest()[:16]
    if path.is_file() and mark in path.read_text()[:400]:
        return
    from build123d import Box, Color, Compound, Cylinder, Plane, export_step

    k, big, out = MM_PER_IN, 60.0, []
    col = {"steel": (0.6, 0.65, 0.7), "built": (0.85, 0.72, 0.5), "rail": (0.8, 0.8, 0.82), "panel": (0.15, 0.2, 0.4), "concrete": (0.8, 0.8, 0.8)}
    for q in parts(p, c, g):
        pl = Plane(origin=tuple(q.center * k), x_dir=tuple(q.x_dir), z_dir=tuple(q.z_dir))
        if q.get("round"):
            s = pl * Cylinder(q.size[0] / 2 * k, q.size[2] * k)
        elif q.role == "post":
            t = q.size[0] - 2 * 0.25
            s = pl * Box(*(v * k for v in q.size)) - pl * Box(t * k, t * k, 2 * q.size[2] * k)
            at, n = q.cut
            s = s - Plane(origin=tuple((at + n * big / 2) * k), x_dir=(1, 0, 0), z_dir=tuple(n)) * Box(big * k, big * k, big * k)
        else:
            s = pl * Box(*(v * k for v in q.size))
        s.label, s.color = q.name, Color(*col[TONE[q.role]])
        out.append(s)
    export_step(Compound(children=out, label="canopy"), OUT / "canopy.step")
    _fix_step_timestamp(path)
    path.write_text(path.read_text().replace("'Open CASCADE Model'", f"'{mark}'", 1))


# ---- documents ----------------------------------------------------------------------------------------------------------
def table(head: list[str], rows: list[list]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(str(v) for v in r) + " |" for r in rows)])


def usd(v: float) -> str:
    return f"${v:,.0f}"


def plan(p: P, c: P, g: P, cases: list[dict], qn: P, e: P) -> str:
    d, rows = cases[0], cases[0]["rows"]
    worst = {grp: max((q for q in rows if q["group"] == grp), key=lambda q: q["ratio"]) for grp in dict.fromkeys(q["group"] for q in rows)}
    over = [q for q in rows if q["ratio"] > 1]
    top, i = d["info"]["top"], d["info"]
    groups: dict[str, float] = {}
    for q in qn["items"]:
        groups[q["category"]] = groups.get(q["category"], 0) + q["cost_usd"]
    fi = feet_inches
    low = g.pt(0, -g.beam_d / 2)[1]
    soft = next(q for q in cases if q["case"].startswith("piers turn"))["info"]["top"]["sway"]
    loose = [q for q in cases if "footing holds nothing" in q["case"]]
    return f"""<!-- Generated by python -m canopy.steel. Do not edit: change design/steel_canopy.toml or canopy/steel_doc.py. -->
# The plan: two canopies on steel posts

> **Not for construction yet.** Do not order, dig or build from this. It is not a stamped design and the author is not a licensed engineer. It waits for the family's civil engineers.
> It replaces the all-timber canopies of the earlier documents (owner, 2026-12-31).

![One canopy from two sides](overview.png)

Two identical canopies, 20 panels each. Each stands on **six galvanized steel posts set in concrete**. Three short sloped beams join the posts in pairs, and four long crossbeams lie across them, right under
the panel rails. **There are no diagonals**, so the space below is open on all sides.

| | |
|---|---|
| Panels | {p.layout.modules * p.layout.rows * p.layout.cols} x {p.panel.pmax_w:g} W, facing south at {c.layout.tilt_deg:g} degrees |
| Energy | about {e.annual_kwh:,.0f} kWh a year (simulated) |
| Clear height | {fi(low)} under the lowest timber (south end of the sloped beams), {fi(g.pt(g.length, -g.beam_d / 2)[1])} at their north end |
| Highest point | {fi(g.panel_high)} (north edge of the panels) |
| Roof of one canopy | {fi(g.array_w)} by {fi(g.plan_depth)} |
| Between posts | {fi(g.post_x[1] - g.post_x[0])} east-west, {fi(g.seat['N'][0] - g.seat['S'][0])} north-south, middle to middle |
| Materials | about {usd(round(qn.total, -2))} for both canopies, wiring and rentals included, labor not (estimate, see [bom.csv](bom.csv)) |

The gaps between the panels let rain through. It is shade and storage, not a dry shed.

## What it is made of

{table(["For both canopies", "Number", "What"], [
    ["Steel posts", qn.posts, f"{c.post.name}, {fi(g.post_len['S'])} (south) and {fi(g.post_len['N'])} (north), with a welded [saddle](drawings/P3_saddle.png) on top, hot-dip galvanized"],
    ["Holes and concrete", qn.posts, f"{c.pier.dia_in:g} in wide, {fi(c.pier.depth_in)} deep, {qn.concrete_yd3:.0f} cubic yards in all"],
    ["Sloped beams", qn.beams, f"three 2x12 planks each, {fi(g.length)}, no joints"],
    ["Crossbeams", f"{qn.crossbeams} pieces", f"4x8, {fi(g.cross_half - 0.125)}, from 20 ft stock; two pieces meet over the middle beam"],
    ["Steel angles", 2 * qn.joints, f"{c.clip.name}, {fi(c.clip.length_in)}, three holes: [how they sit](drawings/P4_crossing.png)"],
])}

Lists to work from: [materials](bom.csv), [cutting list](cut_list.csv). Drawings: [hole layout](drawings/P1_layout.png), [section](drawings/P2_section.png), [saddle](drawings/P3_saddle.png), [crossbeam joint](drawings/P4_crossing.png), [posts](drawings/P5_posts.png), [pair of angles](drawings/P6_angle_pair.png); the same as DXF
beside them, and the 3D model as [STEP](canopy.step). The step-by-step pictures are in [How it goes up](build.md).

## Why it is built this way

- **Steel in the ground, no wood.** Wooden posts had to stand on special bases that are weak in bending, so they needed diagonals in every direction. A steel post in concrete resists the wind by itself.
- **Beams along the slope, not along the canopy.** The first sketch had two long beams with rafters on top. Checked properly, wind from the north or south pushes those long beams sideways, and a beam of planks is weak that way: it failed.
  Turned by 90 degrees, the wind pushes along the sloped beams into the posts. That also did away with rafters, notches, blocking, beam splices and hurricane ties.
- **A welded saddle, not the stock cap.** Simpson's CCOQ cap sits level, and its published ratings say nothing of a push sideways or along a sloping beam. The saddle is a simple shop part. The fabricator may offer the stock cap; the engineers would have to agree.

## Is it strong enough?

Checked for {p.design_criteria.wind_speed_mph:g} mph wind over open farmland and {p.design_criteria.ground_snow_psf:g} psf ground snow, counting the wind on posts, crossbeams, rails and panel edges as well as on the panels (E-18), and half of it on parts that stand behind others (E-9; the table below shows none sheltered). A share of 1.00 is the limit; {"**" + str(len(over)) + " rows are above it**" if over else "every row is below it"}.

{table(["Part", "Hardest-worked check", "Share of its limit"], [[k, f"{q['item']}: {q['check']}", f"{q['ratio']:.2f}"] for k, q in worst.items()])}

All {len(rows)} rows are in [checks.csv](checks.csv). At the top of the concrete a post feels up to {top['moment']:,.0f} lb-ft of bending, {top['shear']:,.0f} lb sideways, {top['uplift']:,.0f} lb up and {top['down']:,.0f} lb down ([reactions.csv](reactions.csv)).
The posts lean at most {top['sway']:.1f} in at the beam in the design wind, {soft:.1f} in if the piers turn in soft soil.

What if something is worse than assumed?

{table(["Case", "Highest share", "Where"], [[q["case"], f"{q['highest']:.2f}", q["highest_row"]] for q in cases])}

"A footing holds nothing against turning" means that its pier turns freely in the ground but still carries weight and does not slide. {f"The canopy stands, but the other piers of that canopy are then over their soil limit, and it leans up to {max(q['info']['top']['sway'] for q in loose):.1f} in: a loose footing has to be repaired." if max(q["highest"] for q in loose) > 1 else "The canopy still passes."}
The design counts on the beams rocking a little in their saddles, which the play in the bolt holes allows; the row "beams stuck" is the opposite case.

## What is not settled

1. **Soil and hole depth.** {fi(c.pier.depth_in)} is enough only with the code's doubled soil pressure for posts that may lean a little ({i.get('depth_single', 0):.1f} ft without it), and the soil is assumed to be ordinary clay. A soil test pays here (E-7). The auger has to reach that depth.
2. **Rust where the post enters the concrete.** This decides how long it lasts. Concrete {c.pier.projection_in:g} in above the ground and sloped away, coating from 10 in below to 4 in above that line, a sealant collar, and a yearly look. The seat plate closes the tube at the top; the vent hole of the galvanizing is plugged, so that no water stands in the post.
3. **No steel cage in the concrete.** The post runs nearly to the bottom and is counted to carry all the bending. The engineers have to agree, also on frost.
4. **Wind speed for the site** (E-23): {p.design_criteria.wind_speed_mph:g} mph is used; the current map probably says less.
5. **Prices** of posts, saddles and angles are estimates. One quote from a local fabricator settles them.
6. **Not worked out here:** the frame while it is being built, a vehicle hitting a post, loosening of bolts over the years, and the electrical details at the new posts (earthing, conduit, switches).
   The [electrical design](../calcs/electrical.md) stays valid for strings and wire sizes.
7. **Permits, zoning and the utility:** see [open questions](../open_questions.md).

## Cost

{table(["", "Estimate"], [[k, usd(v)] for k, v in groups.items()] + [["**Total, both canopies**", f"**{usd(qn.total)}**"]])}

The last group is the wiring, shutdown, site and rental budget of the earlier design, without the auger that the farm owns.
"""


def build_doc(p: P, c: P, g: P, qn: P) -> str:
    fi, sd, cl = feet_inches, c.saddle, c.clip
    diag = math.hypot(g.post_x[1] - g.post_x[0], g.seat["N"][0] - g.seat["S"][0])
    return f"""<!-- Generated by python -m canopy.steel. Do not edit: change design/steel_canopy.toml or canopy/steel_doc.py. -->
# How it goes up

> **Not for construction yet:** this waits for the engineers. Read it to see what the job is. The plan itself is [here](plan.md).

Build one canopy completely, then the second. All numbers are for one canopy. The fabricated steel is ordered first: it takes longest, and the posts cannot be shortened on site without spoiling the saddle or the zinc.

**Before digging:** call 811, and have the hole depth confirmed. Agree on the place of the first post and on south: by the sun or a map, not by an uncorrected compass.\n\n**Lifting:** everything goes up with the skid steer or backhoe and slings rated for it. People work from a lift or scaffold. Not in wind.

## Step 1: holes, posts, concrete

![Step 1](step1.png)

1. Mark the six posts: {fi(g.post_x[1] - g.post_x[0])} apart east-west, {fi(g.seat['N'][0] - g.seat['S'][0])} north-south ([layout](drawings/P1_layout.png)). The diagonal of each half is {fi(diag)}; when all diagonals agree, it is square.
2. Drill {c.pier.dia_in:g} in wide and {fi(c.pier.depth_in)} deep, and clean the bottom with the auger. **Nobody goes into a hole**, not even to fetch a tool: a wall can fall in. Cover every open hole and keep machines back from its edge.
3. Push the 18 in bar through the hole near the post's foot and tie it. Before lifting, wrap or coat each post over the stretch that will be from 10 in below to 4 in above the top of the concrete. The concrete ends {c.pier.projection_in:g} in above the ground; use a short round form there.
4. Lift each post in with the backhoe, the sling through the saddle's bolt holes (north posts weigh about {round(qn.post_lb['N'], -1):.0f} lb). Tag line on the post, nobody under it, no power line within reach.
5. Hang the post at its height: clamp two timbers to it that rest on the ground on both sides of the hole. Its foot then hangs {c.post.bottom_cover_in:g} in above the bottom. **All saddles must face the same way**, high side north.
6. Set the middle of the seat {fi(g.seat['S'][1])} above the ground at the south posts and {fi(g.seat['N'][1])} at the north ones, all from one laser mark. Brace every post in two directions.
7. Check before pouring: heights within 1/4 in; the two saddles of a pair within 1/2 in of their distance; a post not twisted by more than 1/8 in across its width (string along both saddles). More than that and the beam does not fit.
8. Pour {qn.concrete_yd3 / qn.posts:.1f} cubic yards into each hole; order {qn.concrete_yd3 / 2 * c.cost.concrete_over:.1f} for a canopy. Hold the posts down while pouring: they want to float. Slope the top away from the post. Check heights, plumb and twist again at once.
9. Wait seven days before loading the posts. Then seal the joint between post and concrete.

## Step 2: sloped beams

![Step 2](step2.png)

1. Lay three 2x12 x {fi(g.length)} together, each with its bulging edge (the crown) up. Screw them from both sides, two rows of 4 in screws every 16 in, the screws of one side 8 in further along than those of the other.
   No screws within 6 in of the middle of a saddle ({fi(g.post_u['S'])} and {fi(g.post_u['N'])} from the low end), nor where the angles go (step 3).
2. Cut the two lower edges off at 45 degrees, {frac(sd.beam_chamfer_in)} in, for 12 in at each saddle: otherwise the beam sits on the welds and not on the plate. Brush cuts with preservative and tape the top edge.
3. Lift the beam (about {round(qn.beam_lb, -1):.0f} lb) with two slings into its two saddles. Its low end sits {fi(g.post_u['S'])} down the slope from the middle of the south saddle.
4. Hold an angle in place beside the north saddle: it must clear it. The gap is only {fi(g.cross_u[3] - g.cross_w / 2 - cl.leg_in - g.post_u['N'] - sd.seat_along_in / 2)}. Then close the 1/4 in of play with galvanized shims. Shim under the beam if heights differ, 1/2 in at most.
5. Drill 13/16 in through the holes in the side plates, half from each side, and fit two {frac(sd.bolt_dia_in)} x 7-1/2 in bolts at each saddle. Only then take the slings off.

## Step 3: crossbeams

![Step 3](step3.png)

1. Mark the middle of each crossbeam on the sloped beams, from the low end: {", ".join(fi(u) for u in g.cross_u)}.
2. Bolt an angle to each side of the beam on the **downhill** side of each mark, its corner {fi(g.cross_w / 2)} from the mark, reaching {fi(cl.above_beam_in)} above the beam. The end with one hole is up, and that leg points away from the beam. There are left-hand and right-hand angles, one of each at every crossing.
   Two {frac(cl.bolt_dia_in)} x 7 in bolts go through beam and both angles. Drill 11/16 in.
3. Lift the 4x8 pieces (about {round(qn.cross_lb, -1):.0f} lb each) with two slings and lay them against the angles, standing on edge. The two pieces of a line meet exactly over the middle of the middle beam; trim their outer ends to a string, not this joint.
4. One {frac(cl.bolt_dia_in)} x 5 in bolt through each angle and the crossbeam, its head on the angle, a 2 in washer on the timber. Fit the bolts before the slings come off.

## Step 4: rails and panels

![Step 4](step4.png)

1. Stretch a string along each crossbeam and screw the rail feet on, {fi(g.foot_x[1] - g.foot_x[0])} apart, the first {fi(g.foot_x[0] + g.rail_len / 2)} from the end of the rail, with sealant under each. Pre-drill for the lag screws as the maker says.
2. Rails, splices and grounding as the maker's manual says.
3. Upper row of panels first, then the lower row, so that nobody reaches over glass. Work from a lift, not from the timber.
4. An electrician's part: grounding, wiring and shutdown, by the [electrical design](../calcs/electrical.md).

## Afterwards

Tighten all bolts again after the first summer: the timber shrinks. Once a year look at the concrete line of every post, the zinc, the sealant and the bolts.
"""


def write(cases: list[dict]) -> None:
    p, c = steel.inputs()
    g = steel.geometry(p, c)
    qn = steel.quantities(p, c, g)
    e = solar.simulate(p, g=g)
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "checks.csv", cases[0]["rows"])
    write_csv(OUT / "cases.csv", [{k: q[k] for k in ("case", "highest", "highest_row")} | {k: q["info"]["top"][k] for k in ("moment", "shear", "uplift", "down", "sway")} for q in cases])
    write_csv(OUT / "bom.csv", qn["items"])
    write_csv(OUT / "cut_list.csv", qn.cut)
    write_csv(OUT / "reactions.csv", [{"combination": cb, "post": b[1] + str(int(b[2]) + 1), "east_lb": v[0], "north_lb": -v[2], "up_lb": v[1], "moment_about_east_lb_in": v[3], "moment_about_north_lb_in": -v[4]} for cb, r in cases[0]["reactions"].items() for b, v in r.items()])
    (OUT / "plan.md").write_text(plan(p, c, g, cases, qn, e))
    (OUT / "build.md").write_text(build_doc(p, c, g, qn))
    pictures(p, c, g, qn)
    drawings(p, c, g)
    step_file(p, c, g)
    print(f"{len(cases[0]['rows'])} checks, highest {cases[0]['highest']:.2f} ({cases[0]['highest_row']}); {e.annual_kwh:,.0f} kWh; {usd(qn.total)}")
