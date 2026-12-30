"""What can drive under one canopy, and between the two.

Every solid of the canopy (the same list the 3D model is made from), the exposed pier tops, the bolt heads and nuts, the
bollards and the conduit guard is an obstruction: a convex set of points in canopy coordinates (x east, y north, z up,
inches). A vehicle is a list of steps, each a height range with a width, on one common centreline (design/equipment.toml).

For a straight path the whole path is seen end-on. Each obstruction is projected along the path and cut to the height range
of each step; what is left of it on the left or right keeps the centreline at least half the step's width away. The
permissible centreline interval is what satisfies every obstruction, every step and every station at once. Its width is
the total side room: zero means touching on both sides, negative means the vehicle is that much too wide.

Straight travel on level ground only. Turning, a ramp or a crowned approach is not modelled.
"""

from __future__ import annotations

import itertools
import math
import shutil
import tempfile
import tomllib
from pathlib import Path

import numpy as np

from . import cad, geometry, guide_model
from .params import ROOT, P, _wrap

EQUIPMENT_FILE = ROOT / "design" / "equipment.toml"
EPS = 1e-6
LEAN_SLICE_IN = 6.0  # height slices in which the lean from a cross slope is evaluated
NAMES = {"pier": "pier", "post": "post", "beam": "beam", "rafter": "rafter", "blocking": "blocking", "block": "packing block", "rail": "rail", "panel": "panel"}


def load_equipment(path: Path | str = EQUIPMENT_FILE) -> P:
    """Vehicle profiles and allowances. Checks that each profile runs from the ground up without gaps."""
    with open(path, "rb") as f:
        eq = _wrap(tomllib.load(f))
    eq.vehicles = [_wrap(v) for v in eq.vehicles]
    for v in eq.vehicles:
        v.steps = [_wrap(s) for s in v.steps]
        assert v.steps[0].z_in[0] == 0, f"{v.key}: the lowest step starts at the ground"
        for a, b in itertools.pairwise(v.steps):
            assert a.z_in[1] == b.z_in[0], f"{v.key}: gap or overlap between steps"
        assert all(s.z_in[1] > s.z_in[0] and s.full_width_in >= 0 for s in v.steps), v.key
    return eq


def vehicle_steps(vehicle: P) -> list[tuple[float, float, float]]:
    """(bottom, top, half width) of each step."""
    return [(s.z_in[0], s.z_in[1], s.full_width_in / 2) for s in vehicle.steps]


def with_allowances(steps, allow: P) -> list[tuple[float, float, float]]:
    """The same profile grown by the steering, tolerance, lean and headroom allowances."""
    out = []
    for k, (z0, z1, hw) in enumerate(steps):
        top = z1 + (allow.vertical_in if k == len(steps) - 1 or steps[k + 1][2] < hw else 0.0)
        bot = z0 + (allow.vertical_in if k and steps[k - 1][2] > hw else 0.0)
        n = math.ceil((top - bot) / LEAN_SLICE_IN)
        for i in range(n):
            a, b = bot + (top - bot) * i / n, bot + (top - bot) * (i + 1) / n
            out.append((a, b, hw + allow.steering_each_side_in + allow.tolerance_each_side_in + allow.cross_slope_pct / 100 * b))
    return out


# ---- obstructions -----------------------------------------------------------------------------------------------------
def solid(oid: str, kind: str, pts, label: str | None = None, **meta) -> P:
    """An obstruction: the convex hull of `pts`."""
    return P(id=oid, kind=kind, label=label or f"{NAMES.get(kind, kind)} {oid}", pts=np.asarray(pts, float), **meta)


def box(oid: str, kind: str, lo, hi, label: str | None = None, **meta) -> P:
    """An obstruction with its faces square to the axes."""
    return solid(oid, kind, list(itertools.product(*zip(lo, hi, strict=True))), label, **meta)


def pier(oid: str, x: float, y: float, dia: float, top: float) -> P:
    """Exposed round pier top. Seen along either axis it is a rectangle one diameter wide, so its bounding box is exact here."""
    r = dia / 2
    return box(oid, "pier", (x - r, y - r, 0.0), (x + r, y + r, top), f"pier {oid}", circle=(x, y, r))


def _corners(b: P) -> list:
    y_dir = cad._cross(b.z_dir, b.x_dir)
    return [tuple(b.center[i] + sx * b.size[0] / 2 * b.x_dir[i] + sy * b.size[1] / 2 * y_dir[i] + sz * b.size[2] / 2 * b.z_dir[i] for i in range(3))
            for sx, sy, sz in itertools.product((-1, 1), repeat=3)]


def obstructions(p: P, g: P, equipment: P | None = None, hardware: bool = True) -> list[P]:
    """Everything above grade in one canopy. hardware=False leaves only timber, rails, panels and concrete.
    Knee braces that a study variant leaves out (`model.knee_*_idle`), and their bolts, are not in the way."""
    mo = p.get("model", {})
    gone = {role for role, key in (("brace_ew", "knee_ew_idle"), ("brace_ns", "knee_ns_idle")) if mo.get(key)}
    out = []
    for b in cad.boxes(p, g):
        if b.role in gone:
            continue
        if b.get("cylinder"):
            if g.z_pier_top > 0:
                out.append(pier(b.id, b.center[0], b.center[1], b.size[0], g.z_pier_top))
            continue
        label = {"brace_ns": f"north-south brace {b.id}", "brace_ew": f"east-west brace {b.id}"}.get(b.role)
        out.append(solid(b.id, b.kind, _corners(b), label, role=b.role))
    if not hardware:
        return out

    eq = equipment or load_equipment()
    half = g.post_w / 2 + eq.hardware.post_base_each_face_in
    for q in g.piers:
        out.append(box(f"BASE-{q.id}", "base", (q.x - half, q.y - half, g.z_pier_top), (q.x + half, q.y + half, g.z_post_bot + p.connectors.mpb_sleeve_height_in),
                       f"post base {q.id}"))
    if p.frame.get("beam_on_post_line", False):  # the study's open frame: the steel that hangs below the beams or stands proud of the posts
        st = geometry.open_steel()
        eb, nb = st.ew_brace, st.ns_brace
        for ln, y, zt in (("S", g.y_post_s, g.z_beam_s_top), ("N", g.y_post_n, g.z_beam_n_top)):
            bot, wide = zt - g.beam_d, g.beam_w / 2 + 0.25
            z_ns = g.brace_ns[ln].z_post + g.post_w / 2 * math.tan(math.radians(g.brace_ns[ln].angle_deg))
            z_ew = g.brace_ew[ln].z_post + g.post_w / 2
            for i, x in enumerate(g.post_x):
                h2, t = nb.back_plate_in[1] / 2, nb.back_plate_t_in + 1.0  # plate, bolt head and nut
                out.append(box(f"PLATE-NS-{ln}{i + 1}", "steel", (x - nb.back_plate_in[0] / 2, y - g.post_w / 2 - t, z_ns - h2), (x + nb.back_plate_in[0] / 2, y + g.post_w / 2 + t, z_ns + h2), f"bracket on P{ln}{i + 1}"))
                h2, t = eb.back_plate_in[1] / 2, eb.back_plate_t_in + 1.0
                out.append(box(f"PLATE-EW-{ln}{i + 1}", "steel", (x - g.post_w / 2 - t, y - eb.back_plate_in[0] / 2, z_ew - h2), (x + g.post_w / 2 + t, y + eb.back_plate_in[0] / 2, z_ew + h2), f"bracket on P{ln}{i + 1}"))
                for d in (-1, 1):
                    if 0 <= i + d < len(g.post_x):
                        reach = g.brace_ew[ln].drop - g.beam_d / 2 + eb.saddle_len_in  # the hanger and the saddle, taken as one strip under the beam
                        out.append(box(f"SADDLE-{ln}{i + 1}{d:+d}", "steel", (min(x, x + d * reach), y - wide, bot - 0.375), (max(x, x + d * reach), y + wide, bot), f"hanger and saddle at P{ln}{i + 1}"))
    for i, b in enumerate(g.bolts):
        if ("brace_ew" in gone and "E-W brace" in b.use) or ("brace_ns" in gone and "N-S brace" in b.use):
            continue
        where = f" at {b.post}" if b.post else ""
        for k, faces in enumerate(guide_model.bolt_shapes(b, g)):
            out.append(solid(f"BOLT{i + 1}-{k + 1}", "bolt", np.vstack(faces), f"bolt head or nut, {b.use}{where}"))
    if p.layout.modules > 1:
        # The lane is east of one canopy and west of the other: both ends are fitted here, so the result holds for either.
        bo, cg = eq.bollards, eq.conduit_guard
        n = len(g.post_x)
        for end, i, sx in (("W", 0, -1), ("E", n - 1, 1)):
            r = bo.diameter_in / 2
            xb = g.post_x[i] + sx * (p.foundation.pier_dia_in / 2 + bo.gap_from_pier_in + r)
            for line, y in (("S", g.y_post_s), ("N", g.y_post_n)):
                out.append(box(f"BOLLARD-{line}{end}", "bollard", (xb - r, y - r, 0.0), (xb + r, y + r, bo.height_in), f"bollard {line}{end}", circle=(xb, y, r)))
            xs = sorted((g.post_x[i] - sx * g.post_w / 2, g.post_x[i] - sx * (g.post_w / 2 + cg.depth_in)))
            out.append(box(f"GUARD-N{end}", "guard", (xs[0], g.y_post_n - cg.width_in / 2, 0.0), (xs[1], g.y_post_n + cg.width_in / 2, cg.top_in),
                           f"isolator and conduit guard on PN{i + 1}"))
    return out


def shifted(ob: P, dx: float, suffix: str) -> P:
    q = P(ob)
    q.id, q.label, q.pts = ob.id + suffix, ob.label + suffix, ob.pts + np.array([dx, 0.0, 0.0])
    if "circle" in ob:
        q.circle = (ob.circle[0] + dx, *ob.circle[1:])
    return q


# ---- paths --------------------------------------------------------------------------------------------------------------
def path(name: str, lateral: int, centre: float, obs: list[P], stretch=(-math.inf, math.inf), **meta) -> P:
    """A straight path. lateral: 0 if the path runs north-south (x is across it), 1 if it runs east-west.
    centre: any line inside the opening; obstructions wholly to one side of it are side obstructions.
    stretch: the part of the path that is travelled; obstructions outside it are left out."""
    travel = 1 - lateral
    on = [P(o, proj=None, lo=(o.pts[:, lateral].min(), o.pts[:, 2].min()), hi=(o.pts[:, lateral].max(), o.pts[:, 2].max())) for o in obs
          if o.pts[:, travel].min() < stretch[1] - EPS and o.pts[:, travel].max() > stretch[0] + EPS]
    return P(name=name, lateral=lateral, centre=centre, obs=on, stretch=stretch, **meta)


def paths(p: P, g: P, equipment: P | None = None, hardware: bool = True) -> list[P]:
    """East-west passage, south and north entry of every bay, and the lane between the canopies (canopy coordinates of the west one)."""
    obs = obstructions(p, g, equipment, hardware)
    hp = g.post_w / 2
    out = [path("east-west passage", 1, (g.y_post_s + g.y_post_n) / 2, obs, kind="passage")]
    bays = list(itertools.pairwise(g.post_x))
    names = {1: ["only"], 2: ["west", "east"], 3: ["west", "middle", "east"]}.get(len(bays), [str(i + 1) for i in range(len(bays))])
    for line, stretch in (("south", (-math.inf, g.y_post_n - hp)), ("north", (g.y_post_s + hp, math.inf))):  # as far as the face of the far posts
        for name, (a, b) in zip(names, bays, strict=True):
            out.append(path(f"{line} entry, {name} bay", 0, (a + b) / 2, obs, stretch, kind=f"{line} entry", bay=(a, b)))
    if p.layout.modules > 1:
        pitch = g.module_x[1] - g.module_x[0]
        both = [shifted(o, 0.0, " (west canopy)") for o in obs] + [shifted(o, pitch, " (east canopy)") for o in obs]
        out.append(path("lane between the canopies", 0, pitch / 2, both, kind="lane"))
    return out


# ---- the permissible interval ---------------------------------------------------------------------------------------------
def _segments(pts2: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """End points of the segments between every pair of (distinct) projected points: all edges of the hull are among them."""
    q = np.unique(np.round(pts2, 9), axis=0)
    i, j = np.triu_indices(len(q), 1)
    return q[i], q[j]


def _proj(pt: P, o: P):
    if o.proj is None:  # worked out once, and only for the obstructions that matter
        o.proj = _segments(o.pts[:, [pt.lateral, 2]])
    return o.proj


def _extent(seg, axis: int, lo: float, hi: float):
    """Range of the other coordinate over the part of the convex shape with lo < coordinate[axis] < hi.
    Returns ((min, at), (max, at)) with the position along `axis`, or None if the shape is outside the band or only touches it."""
    a, b = seg
    if max(a[:, axis].max(), b[:, axis].max()) <= lo + EPS or min(a[:, axis].min(), b[:, axis].min()) >= hi - EPS:
        return None
    pts = [q[(q[:, axis] >= lo) & (q[:, axis] <= hi)] for q in (a, b)]
    for v in (lo, hi):
        if math.isfinite(v):
            m = (a[:, axis] - v) * (b[:, axis] - v) < 0
            t = (v - a[m, axis]) / (b[m, axis] - a[m, axis])
            pts.append(a[m] + t[:, None] * (b[m] - a[m]))
    q = np.vstack(pts)
    o = 1 - axis
    k0 = np.lexsort((-q[:, axis], np.round(q[:, o], 6)))[0]  # ties: the highest point
    k1 = np.lexsort((-q[:, axis], -np.round(q[:, o], 6)))[0]
    return (float(q[k0, o]), float(q[k0, axis])), (float(q[k1, o]), float(q[k1, axis]))


def corridor(pt: P, steps) -> P:
    """Permissible centreline interval of a vehicle on a path.

    Returns lo, hi, room (hi - lo, negative if too wide), low_side and high_side (label, z of contact, step index), overhead (how
    far the vehicle could rise on the middle of the interval; negative if something across the path is too low) and over (label, z).
    While room is negative only obstructions that cover the whole width of a step count for overhead."""
    lo, hi = (-math.inf, None), (math.inf, None)
    c0 = pt.centre
    for k, (z0, z1, hw) in enumerate(steps):
        for o in pt.obs:
            if o.lo[1] >= z1 - EPS or o.hi[1] <= z0 + EPS or (o.hi[0] + hw <= lo[0] + EPS and o.hi[0] <= c0) or (o.lo[0] - hw >= hi[0] - EPS and o.lo[0] >= c0):
                continue  # outside the height range, or cannot tighten the interval
            e = _extent(_proj(pt, o), 1, z0, z1)
            if e is None:
                continue
            (a, za), (b, zb) = e
            if b <= c0 and b + hw > lo[0] + EPS:
                lo = (b + hw, P(label=o.label, id=o.id, z=zb, step=k, face=b))
            elif a >= c0 and a - hw < hi[0] - EPS:
                hi = (a - hw, P(label=o.label, id=o.id, z=za, step=k, face=a))
    room = hi[0] - lo[0]
    c = (lo[0] + hi[0]) / 2 if room >= 0 and math.isfinite(room) else c0
    over = (math.inf, None)
    for z0, z1, hw in steps:
        for o in pt.obs:
            across = o.lo[0] <= c - hw + EPS and o.hi[0] >= c + hw - EPS
            if o.lo[1] - z1 >= over[0] - EPS or (o.hi[1] <= z0 + EPS and not across):
                continue  # cannot be the lowest, or is beside or under this step (a pier under an overhang)
            if not across and room < 0:
                continue  # the vehicle is too wide: only what lies right across it (beam, rafter) says anything about headroom
            e = _extent(_proj(pt, o), 0, c - hw - EPS * 2, c + hw + EPS * 2)
            if e is not None and (across or e[1][0] > z0 + EPS) and e[0][0] - z1 < over[0] - EPS:
                over = (e[0][0] - z1, P(label=o.label, id=o.id, z=e[0][0]))
    return P(lo=lo[0], hi=hi[0], room=room, centre=c, low_side=lo[1], high_side=hi[1], overhead=over[0], over=over[1],
             fits=bool(room >= -EPS and over[0] >= -EPS))


def widest_rectangle(p: P, g: P, height_in: float, path_name: str = "east-west passage", equipment: P | None = None, hardware: bool = False) -> P:
    """Widest rectangular load of this height that goes straight along a path. width is 0 where a beam is in the way.
    hardware=False counts timber and concrete only, as the table of review round 10 does."""
    pt = next(q for q in paths(p, g, equipment, hardware) if q.name == path_name)
    r = corridor(pt, [(0.0, height_in, 0.0)])
    return P(r, width=max(r.room, 0.0) if r.overhead >= -EPS else 0.0)


# ---- tables -----------------------------------------------------------------------------------------------------------------
SIDES = {0: ("west", "east"), 1: ("south", "north")}


def _num(v):
    return round(float(v), 2) if v is not None and math.isfinite(v) else None


def _at(side) -> str:
    return f"{side.label} at {side.z:.1f} in" if side else ""


def rows(p: P, g: P, equipment: P | None = None) -> list[dict]:
    """One plain row per path and vehicle, for CSV or JSON. `fits` is bare geometry; `fits_with_allowances` leaves the driving room.
    side_room_in and side_room_after_allowances_in are the TOTAL range the vehicle's centreline may lie in, not room on each side.
    Where the vehicle is too wide the headroom says nothing (it cannot stand there), so it is left empty."""
    eq = equipment or load_equipment()
    out = []
    for pt in paths(p, g, eq):
        for v in eq.vehicles:
            steps = vehicle_steps(v)
            r, a = corridor(pt, steps), corridor(pt, with_allowances(steps, eq.allowances))
            out.append({
                "path": pt.name, "vehicle": v.key, "vehicle_name": v.name,
                "fits": r.fits, "fits_with_allowances": a.fits,
                "side_room_in": _num(r.room), "side_room_after_allowances_in": _num(a.room),
                "overhead_room_in": _num(r.overhead) if r.room >= 0 else None, "overhead_room_after_allowances_in": _num(a.overhead) if a.room >= 0 else None,
                "centreline_from_in": _num(r.lo), "centreline_to_in": _num(r.hi),  # where the bare vehicle clears
                "drive_from_in": _num(a.lo) if a.room >= 0 else None, "drive_to_in": _num(a.hi) if a.room >= 0 else None,  # with the allowances left
                "low_side": SIDES[pt.lateral][0], "governs_low_side": _at(r.low_side),
                "high_side": SIDES[pt.lateral][1], "governs_high_side": _at(r.high_side),
                "governs_overhead": "too wide to stand here" if r.room < 0 else f"{r.over.label}, underside {r.over.z:.1f} in" if r.over else "open sky",
            })
    return out


# ---- drawing ------------------------------------------------------------------------------------------------------------------
def _hull(pts2) -> list[tuple[float, float]]:
    from .drawings import _hull as hull
    return [(float(a), float(b)) for a, b in hull([tuple(q) for q in pts2])]


def drawn_vehicle(eq: P) -> P:
    return next(v for v in eq.vehicles if v.get("drawing"))


def _outline(steps, c: float, sign: int = 1) -> list[tuple[float, float]]:
    right = [q for z0, z1, hw in steps for q in ((hw, z0), (hw, z1))]
    return [(sign * (c + x), z) for x, z in right] + [(sign * (c - x), z) for x, z in reversed(right)]


def drawing_shapes(p: P, g: P, equipment: P | None = None) -> dict:
    """Outlines for a plan and two sections, in inches.

    plan: drawing (x, y) = (east, north), the west canopy with the first bent of the east one. section_east: looking east,
    (x, y) = (-north, height), so north is on the left. section_north: looking north, (east, height), the south beam line.
    Each has shapes: {type: polyline | circle, kind, label, points | center + radius}. `corridors` lists, per path, two
    centreline intervals of the drawn vehicle: `centreline`, where the bare vehicle clears, and `drive`, where the driving
    allowances are left as well. A green path is drawn from `drive`: the ground swept with the centreline anywhere in it
    (plan) and the vehicle at its middle (sections). An orange one is drawn from `centreline`; a red one on the middle line."""
    eq = equipment or load_equipment()
    v = drawn_vehicle(eq)
    steps = vehicle_steps(v)
    obs = [o for o in obstructions(p, g, eq) if o.kind != "bolt"]
    pitch = g.module_x[1] - g.module_x[0] if p.layout.modules > 1 else None
    x_end = g.post_x[-1] + g.beam_end_ext

    def outline(o, i, j, flip=1):
        if "circle" in o and (i, j) == (0, 1):
            return {"type": "circle", "kind": o.kind, "label": o.id, "center": (float(o.circle[0]), float(o.circle[1])), "radius": float(o.circle[2])}
        return {"type": "polyline", "kind": o.kind, "label": o.id, "points": _hull(np.column_stack([flip * o.pts[:, i], o.pts[:, j]]))}

    low = ("pier", "post", "base", "block", "beam", "brace", "bollard", "guard")
    plan = [outline(o, 0, 1) for o in obs if o.kind in low]
    if pitch:
        near = [shifted(o, pitch, " (east canopy)") for o in obs if o.kind in low and o.pts[:, 0].min() < g.post_x[0] + 30 and o.kind != "beam"]
        plan += [outline(o, 0, 1) for o in near]
    x_bent = g.post_x[1]
    bent = [o for o in obs if o.kind in ("beam", "rafter", "panel", "rail") or abs(o.pts[:, 0].mean() - x_bent) < 12]
    seen, east = set(), []
    for o in bent:
        s = outline(o, 1, 2, -1)
        key = (o.kind, tuple(s["points"]))
        if key not in seen:  # beams, rafters and panels repeat behind each other
            seen.add(key)
            east.append(s)
    north = [outline(o, 0, 2) for o in obs if o.kind in low and o.pts[:, 1].mean() < pt_mid(g)]

    corridors = []
    ys, yn = g.y_post_s, g.y_post_n
    for q in paths(p, g, eq):
        r, grown = corridor(q, steps), corridor(q, with_allowances(steps, eq.allowances))
        hw = max(s[2] for s in steps)
        c = {"path": q.name, "vehicle": v.key, "fits": r.fits, "fits_with_allowances": grown.fits, "side_room_after_allowances_in": _num(grown.room),
             "overhead_after_allowances_in": _num(grown.overhead) if grown.room >= 0 else None,
             "state": "fits" if grown.fits else "tight" if r.fits else "no", "centreline": (_num(r.lo), _num(r.hi)),
             "drive": (_num(grown.lo), _num(grown.hi)) if grown.room >= 0 else None, "side_room_in": _num(r.room), "overhead_room_in": _num(r.overhead)}
        use = grown if grown.fits else r
        a, b = (use.lo - hw, use.hi + hw) if r.fits else (r.centre - hw, r.centre + hw)
        c["drawn_centre"] = float(use.centre)
        if q.lateral == 1:
            c["plan"] = [(-x_end - 40, a), (x_end + 40, a), (x_end + 40, b), (-x_end - 40, b)]
            c["section"], c["view"] = _outline(steps, use.centre, -1), "section_east"
        else:
            y0, y1 = {"south entry": (ys - 70, yn - 20), "north entry": (ys + 20, yn + 70), "lane": (ys - 70, yn + 70)}[q.kind]
            c["plan"] = [(a, y0), (b, y0), (b, y1), (a, y1)]
            c["section"], c["view"] = _outline(steps, use.centre), "section_north" if q.kind == "south entry" else None
        c["plan"] = [(float(m), float(n)) for m, n in c["plan"]]
        c["section"] = [(float(m), float(n)) for m, n in c["section"]]
        corridors.append(c)
    return {"vehicle": v.key, "vehicle_name": v.name, "plan": plan, "section_east": east, "section_north": north, "corridors": corridors}


def pt_mid(g: P) -> float:
    return (g.y_post_s + g.y_post_n) / 2


def access_sheet(p: P, g: P, equipment: P | None = None, name: str = "A1_access"):
    """The access drawing as a drawings.Sheet: .save(folder) writes it as DXF, PNG and SVG like the other sheets."""
    from . import drawings as dr

    eq = equipment or load_equipment()
    d = drawing_shapes(p, g, eq)
    v = drawn_vehicle(eq)
    steps = vehicle_steps(v)
    top, hw = steps[-1][1], max(s[2] for s in steps)
    s = dr.Sheet(f"A-1  Vehicle access: {v.name} ({2 * hw:.4g} in wide, {top:.4g} in high)", name)
    color = {"fits": "#2f7d32", "tight": "#c77700", "no": "#b3261e"}

    def room(c) -> str:
        def one(side, over):
            return f"side {side:+.1f}\", " + ("over: n/a" if over is None or side < 0 else f"over {over:+.1f}\"")
        return (f"bare room: {one(c['side_room_in'], c['overhead_room_in'])}\n"
                f"with driving room: {one(c['side_room_after_allowances_in'], c['overhead_after_allowances_in'])}")

    word = {"fits": "PASSES with driving room", "tight": "TOO TIGHT to drive", "no": "DOES NOT FIT"}
    order = {"pier": 0, "base": 1, "block": 2, "brace": 3, "beam": 4, "post": 5}

    def put(shapes, ox=0.0, oy=0.0):
        for q in shapes:
            if q["type"] == "circle":
                c = (q["center"][0] + ox, q["center"][1] + oy)
                s.circle(c, q["radius"], q["kind"].upper(), dr.FILL.get(q["kind"], "#e3b23c"))
            else:
                s.poly([(a + ox, b + oy) for a, b in q["points"]], q["kind"], order.get(q["kind"], 3), fill=q["kind"] in dr.FILL)

    def loop(points, color, layer, style="-", ox=0.0, oy=0.0):
        pts = [(a + ox, b + oy) for a, b in points]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            s.line(a, b, layer, style, 1.3, color)

    # ---- plan -----------------------------------------------------------------------------------------------------------
    r = p.foundation.pier_dia_in / 2
    ys, yn = g.y_post_s, g.y_post_n
    put(d["plan"])
    by_name = {c["path"]: c for c in d["corridors"]}
    for c in d["corridors"]:
        loop(c["plan"], color[c["state"]], "CORRIDOR", "-" if "passage" in c["path"] or "lane" in c["path"] else "--")
    x0, x1 = g.post_x[0], g.post_x[-1]
    s.dim((x0, ys), (x0, yn), 75, f"{g.post_spacing_ns:.2f}\" post lines")
    s.dim((x0, ys + r), (x0, yn - r), 50, f"{g.post_spacing_ns - 2 * r:.2f}\" between concrete")
    for a, b in itertools.pairwise(g.post_x):
        s.dim((a + r, ys), (b - r, ys), -95, f"{b - a - 2 * r:.2f}\" between concrete")
        s.dim((a, ys), (b, ys), -112, f"{b - a:.4g}\" posts")
    if p.layout.modules > 1:
        lane = next(q for q in paths(p, g, eq) if q.kind == "lane")
        w = corridor(lane, [(0.0, eq.bollards.height_in, 0.0)])
        s.dim((w.lo, ys), (w.hi, ys), -95, f"{w.room:.2f}\" between bollards")
        s.text((lane.centre, (ys + yn) / 2), "lane", 9)
    y_text = ys - 165
    s.text(((x0 + x1) / 2, ys - 145), "PLAN, west canopy and the lane. North is up. Solid outline: ground the bare vehicle may sweep, straight east-west and in the lane. Dashed: entries from "
           "south and north, to the far posts.\nGreen: passes with driving room left, and drawn only where that room is left. Orange: clears on paper only, no driving room. Red: does not fit (vehicle drawn on the middle line).\n"
           f"Driving room: {eq.allowances.steering_each_side_in + eq.allowances.tolerance_each_side_in:g} in each side, {eq.allowances.vertical_in:g} in overhead and a lean of {eq.allowances.cross_slope_pct:g} % (assumed). "
           "The tractor is at its narrowest wheel setting with no loader or implement: wider tires need more. Heights are from level ground.\n"
           "Bollards and the conduit guard are at the lane end only; both ends are drawn so that either canopy is covered. Their positions are assumed.", 8)

    # ---- section looking east -----------------------------------------------------------------------------------------------
    base = y_text - g.z_high_edge - 40
    ox = x0 + yn - 40
    put(d["section_east"], ox, base)
    s.line((ox - g.y_high_edge - 20, base), (ox - g.y_low_edge + 20, base), "GRADE", "-", 1.4, "#4a6b2a")
    c = by_name["east-west passage"]
    loop(c["section"], color[c["state"]], "VEHICLE", "-", ox, base)
    wide = widest_rectangle(p, g, top, equipment=eq, hardware=True)
    s.dim((ox - wide.hi, base), (ox - wide.lo, base), -22, f"{wide.width:.2f}\" widest straight load {top:.4g}\" high")
    s.dim((ox - yn, base), (ox - ys, base), -40, f"{g.post_spacing_ns:.2f}\" post lines")
    s.dim((ox - g.y_beam_s + 14, base), (ox - g.y_beam_s + 14, base + g.z_beam_s_bot), 0, f"{g.z_beam_s_bot:.2f}\" under beam")
    s.dim((ox - g.y_beam_n - 14, base), (ox - g.y_beam_n - 14, base + g.z_beam_n_bot), 0, f"{g.z_beam_n_bot:.2f}\" under beam")
    s.text((ox - pt_mid(g), base - 72), f"SECTION LOOKING EAST at bent 2: east-west passage (north is on the left)\n{word[c['state']]}\n{room(c)}", 8)

    # ---- section looking north ----------------------------------------------------------------------------------------------
    ox = x1 + 60 - x0 - 40
    put(d["section_north"], ox, base)
    s.line((ox + x0 - 50, base), (ox + x1 + 50, base), "GRADE", "-", 1.4, "#4a6b2a")
    for c in d["corridors"]:
        if c["view"] != "section_north":
            continue
        loop(c["section"], color[c["state"]], "VEHICLE", "-", ox, base)
        mid = sum(q[0] for q in c["section"]) / len(c["section"])
        s.text((ox + mid, base + 30), f"{word[c['state']]}".replace(" with", "\nwith").replace(" to drive", "\nto drive") + "\n" + room(c).replace(": ", ":\n").replace("over:\n", "over: ").replace(", over", "\nover"), 6)
    for a, b in itertools.pairwise(g.post_x):
        s.dim((ox + a + r, base), (ox + b - r, base), -22, f"{b - a - 2 * r:.2f}\"")
    s.dim((ox + x0 - 34, base), (ox + x0 - 34, base + g.z_beam_s_bot), 0, f"{g.z_beam_s_bot:.2f}\" under beam")
    s.text((ox, base - 60), "SECTION LOOKING NORTH at the south post line: south entry of each bay.\nSide room is the total range of the centreline, not the room on each side", 8)
    return s


def access_dxf(p: P, g: P, equipment: P | None, path: Path | str) -> Path:
    """Write the access drawing as one DXF file. The bytes are the same for the same inputs (drawings.Sheet fixes the header)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        access_sheet(p, g, equipment, "access").save(Path(tmp), size=(17, 11))
        shutil.copyfile(Path(tmp) / "access.dxf", path)
    return path
