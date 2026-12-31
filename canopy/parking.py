"""Parking study: a braced timber shed under the panels, open on the high north side.

The owner has given up driving through (2026-12-30). That lets full-height diagonals stand between the stalls and along the
low rear line, on the posts' own centrelines, so nothing asks the post bases to resist twist or bending:

- north-south: in every bent a pair of planks, one on each side of the posts, from low on the north post to high on the south post;
- east-west: the same pairs on the rear post line, and either on the front line of one bay, or flat diagonals under the
  rafters that carry the front line's share back to the rear line;
- posts, outside beams on seat blocks, birdsmouthed rafters and MPB88Z bases as in the design as filed.

Geometry, parking room and the frame model are here; checks in parking_checks.py; the document, tables and drawings in
parking_report.py. Inputs: design/parking.toml. Coordinates: x east, y north, z up, inches. The frame model has Y up, Z south.
Concept study: not a stamped design, and the construction hold stays.
"""

from __future__ import annotations

import itertools
import math
import tomllib

import numpy as np
from Pynite import FEModel3D

from . import access, frame, loads, params, timber
from .geometry import SECTIONS
from .params import ROOT, P, _wrap

INPUTS = ROOT / "design" / "parking.toml"
MM = 1 / 25.4

# How the parts not known exactly are taken. Every row is the worst of the runs. All have hinged bases free to twist but the last.
RUNS = {
    "bent rafters grip": {"weak": 1.0, "j": 1.0},
    "bent rafters give": {"weak": 0.1, "j": "sway"},
    "bases hold": {"weak": 1.0, "j": 1.0, "base": True},
    "bases hold, bent rafters give": {"weak": 0.1, "j": "sway", "base": True},
    "post tops hold": {"weak": 1.0, "j": 1.0, "tops": True},
    "post tops hold, bent rafters give": {"weak": 0.1, "j": "sway", "tops": True},
}


def inputs() -> P:
    with open(INPUTS, "rb") as f:
        c = _wrap(tomllib.load(f))
    raw = {q["id"]: q for q in c.concept}

    def full(q):
        return {**full(raw[q["like"]]), **q} if "like" in q else dict(q)

    c.concepts = [P(full(q)) for q in c.concept]
    c.cars = [_wrap(q) for q in c.car]
    c.sensitivity = [_wrap(q) for q in c.sensitivity]
    return c


def concept(cid: str) -> P:
    return next(q for q in inputs().concepts if q.id == cid)


def parameters(c: P, con: P, extra: dict | None = None) -> P:
    """params.toml with the concept's tilt and pier; everything else (loads, ratings, soil) is that of the project."""
    k = c.common
    return params.load(**{"layout.tilt_deg": con.tilt_deg, "foundation.pier_dia_in": k.pier_dia_in, "foundation.pier_depth_in": con.pier_depth_in,
                          "foundation.form_tube_length_in": k.form_tube_length_in, "frame.rafter_length_in": con.rafter_length_in, **(extra or {})})


def build(p: P, c: P, con: P) -> P:
    """Geometry of one canopy: working points, and every timber as a box (members) for the fit test, the drawings and the take-off."""
    k = c.common
    th = math.radians(con.tilt_deg)
    cs, tn = math.cos(th), math.tan(th)
    g = P(theta=th, con=con)
    pw = SECTIONS["8x8"][0]
    bd, bt = SECTIONS["2x12"][1], SECTIONS["2x12"][0]
    bw, rd, rb = 3 * bt, bd, bt
    lr = con.rafter_length_in
    g.post_w, g.beam_d, g.beam_w, g.rafter_d, g.rafter_b, g.lr = pw, bd, bw, rd, rb, lr
    # ---- panels
    long, wide = p.panel.length_mm * MM, p.panel.width_mm * MM
    clamp = p.layout.col_gap_in
    if con.layout == "portrait":
        g.rows, g.cols, up, across, gap_up, gap_ac = 2, 10, long, wide, p.layout.row_gap_in, clamp
    else:
        g.rows, g.cols, up, across, gap_up, gap_ac = 4, 5, wide, long, clamp, p.layout.row_gap_in
    assert g.rows * g.cols == p.layout.rows * p.layout.cols
    g.slope_len = g.rows * up + (g.rows - 1) * gap_up
    g.array_w = g.cols * across + (g.cols - 1) * gap_ac
    g.area_ft2 = g.slope_len * g.array_w / 144
    g.overhang = (g.slope_len - lr) / 2  # panels beyond the rafter's ends (negative: the rafters stand proud)
    g.panel_t = p.panel.thickness_mm * MM
    u0 = -g.overhang
    g.panels = [(-g.array_w / 2 + i * (across + gap_ac), u0 + j * (up + gap_up), across, up) for j in range(g.rows) for i in range(g.cols)]
    centres = [x + across / 2 for x, _, _, _ in g.panels[: g.cols]]
    # ---- rafters
    g.post_x = list(con.posts_x)
    half = pw / 2 + rb / 2  # bent rafter to post centre
    bent = [x + s * half for x in g.post_x for s in (-1, 1)]
    if con.layout == "portrait":
        field = [a + (b - a) * j / 3 for a, b in itertools.pairwise(g.post_x) for j in (1, 2)]
        g.rail_x = None
        g.rail_u = [u0 + j * (up + gap_up) + q for j in range(2) for q in (long / 4, 3 * long / 4)]
        xs = sorted([*g.post_x, *field])
        aux = P(array_w=g.array_w, rafter_x=xs)
        g.share = dict(zip(xs, frame.rail_reaction_widths(aux)))  # width of roof carried by each rafter line; a bent pair takes its line's
    else:
        g.rail_u = None
        g.rail_x = sorted(x + s * long / 4 for x in centres for s in (-1, 1))
        # a post stands under a rail line or clear of all of them: there the rail runs midway between the two bent rafters, on blocks
        near = {x: min(g.post_x, key=lambda q, x=x: abs(x - q)) for x in g.rail_x}
        on = {x for x in g.rail_x if abs(x - near[x]) < 0.5}
        field = [x for x in g.rail_x if x not in on]
        assert all(abs(x - b) > 2 * rb for x in field for b in bent), "a rail line falls on a bent rafter"
        g.share = {(near[x] if x in on else x): g.array_w / len(g.rail_x) for x in g.rail_x}
        g.rail_on_post = sorted(near[x] for x in on)
        for x in g.post_x:
            g.share.setdefault(x, 0.0)
    g.field_x, g.bent_x = sorted(field), sorted(bent)
    g.rail_on_post = g.get("rail_on_post", [])
    g.rafter_gap = max(b - a for a, b in itertools.pairwise(sorted([*g.post_x, *g.field_x])))
    # ---- heights
    yb_s, yb_n = k.beam_from_rafter_end_in * cs, (lr - k.beam_from_rafter_end_in) * cs
    g.y_beam = {"S": yb_s, "N": yb_n}
    g.y_post = {"S": yb_s + bw / 2 + pw / 2, "N": yb_n - bw / 2 - pw / 2}
    hv = rd / 2 / cs
    g.z_beam_top = {"S": k.clear_height_in + bd}
    zc0 = g.z_beam_top["S"] + hv - (yb_s - bw / 2 + k.rafter_seat_in) * tn
    g.zc = lambda y: zc0 + y * tn
    g.half_v = hv
    g.z_beam_top["N"] = g.zc(yb_n - bw / 2 + k.rafter_seat_in) - hv
    g.z_pier_top = p.frame.pier_projection_in
    g.z_post_bot = g.z_pier_top + p.frame.post_base_standoff_in
    g.mean_roof_height = g.zc(lr * cs / 2) + hv
    g.plan_depth = g.slope_len * cs
    g.rear_drip, g.front_drip = -g.overhang * cs, (lr + g.overhang) * cs
    g.z_post_top = {ln: g.zc(g.y_post[ln]) + hv for ln in "SN"}
    g.block_y = [yb_s + (yb_n - yb_s) * (i + 1) / (con.blocking_lines + 1) for i in range(con.blocking_lines)]
    g.rafter_lu = (yb_n - yb_s) / cs / (con.blocking_lines + 1)
    # ---- diagonals (working points on the posts' centrelines)
    kind = {"diag_ns": P(sec=k.diagonal_ns, rows=k.screw_rows_ns_in, screw_len=k.screw_ns_length_in, screw_lb=k.screw_ns_lb), "diag_ew": P(sec=k.diagonal, rows=k.screw_rows_in, screw_len=k.screw_ew_length_in, screw_lb=k.screw_ew_lb)}
    for q in kind.values():
        q.d, q.reach = SECTIONS[q.sec][1], (max(abs(x) for x in k.screw_columns_in), max(q.rows))
        q.screws = 2 * len(k.screw_columns_in) * len(q.rows)  # at each end, both planks

    def pair(name, role, a, b, pack=0.0):
        """Two planks from post joint a to post joint b (points on the posts' centrelines), one on each opposite face."""
        a, b = np.array(a, float), np.array(b, float)
        ax = (b - a) / np.linalg.norm(b - a)
        run = math.hypot(ax[0], ax[1])
        t = kind[role]
        past = t.reach[0] * run + t.reach[1] * abs(ax[2]) + k.diagonal_end_past_screw_in
        flat = np.array([ax[0], ax[1], 0]) / run
        side = np.array([-flat[1], flat[0], 0])
        return P(name=name, role=role, sec=t.sec, d=t.d, rows=t.rows, screws=t.screws, screw_len=t.screw_len, screw_lb=t.screw_lb, a=a, b=b, ax=ax, past=past, side=side, pack=pack, spacers=[(m + 1) / (k.diagonal_spacers + 1) for m in range(k.diagonal_spacers)], angle=math.degrees(math.asin(abs(ax[2]))), length=float(np.linalg.norm(b - a)),
                 cut_length=float(np.linalg.norm(b - a)) + 2 * past)

    def corner(role, top_limit, run_, up_sign_far):
        """Joint height at which the upper end of a plank pair stays below top_limit."""
        reach, dd = kind[role].reach, kind[role].d
        z = top_limit - 8.0
        for _ in range(40):
            ang = math.atan2(z - run_[1], run_[0])
            past = reach[0] * math.cos(ang) + reach[1] * math.sin(ang) + k.diagonal_end_past_screw_in
            z = top_limit - up_sign_far - past * math.sin(ang) - dd / 2 * math.cos(ang)
        return z

    g.pairs = []
    ys, yn = g.y_post["S"], g.y_post["N"]
    z_ns = corner("diag_ns", k.clear_height_in, (yn - ys, k.foot_ns_in), 0.5)
    g.z_ns_top, g.z_ns_foot = z_ns, k.foot_ns_in
    for i, x in enumerate(g.post_x):
        g.pairs.append(pair(f"DN{i}", "diag_ns", (x, yn, k.foot_ns_in), (x, ys, z_ns)))
        if con.get("crossed"):  # a second pair the other way, outside the first on 2x packing at the posts: it props the north post's upper half
            dn = g.pairs[-1]
            q = pair(f"DM{i}", "diag_ns", (x, ys, k.foot_cross_in), (x, yn, k.top_cross_in), SECTIONS[k.diagonal_ns][0])
            q.screw_len, q.screw_lb = k.screw_cross_length_in, k.screw_cross_lb
            # where the two cross (north-south distance, height): both are screwed there to a spacer of the first pair
            sn_, sq = (dn.b[2] - dn.a[2]) / (dn.b[1] - dn.a[1]), (q.b[2] - q.a[2]) / (q.b[1] - q.a[1])
            y = (q.a[2] - dn.a[2] + sn_ * dn.a[1] - sq * q.a[1]) / (sn_ - sq)
            t = (y - dn.a[1]) / (dn.b[1] - dn.a[1])
            q.spacers, dn.spacers = [(y - q.a[1]) / (q.b[1] - q.a[1])], [t / 2, t, (1 + t) / 2]
            g.pairs.append(q)
    g.z_ew = {}
    for ln, bays, foot in (("S", con.rear, k.foot_ew_in), ("N", con.front, k.foot_ew_front_in)):
        for j in bays:
            x0, x1 = g.post_x[j], g.post_x[j + 1]
            lim = g.z_beam_top[ln] - bd - k.seat_block_length_in
            z = corner("diag_ew", lim, (x1 - x0, foot), 0.5)
            g.z_ew[ln, j] = (foot, z)
            west_foot = j == 0 or j - 1 in bays  # feet at the end posts; in bays side by side all rise east, so that no two meet at one point of a post
            a, b = ((x0, g.y_post[ln], foot), (x1, g.y_post[ln], z)) if west_foot else ((x1, g.y_post[ln], foot), (x0, g.y_post[ln], z))
            g.pairs.append(pair(f"DE{ln}{j}", "diag_ew", a, b))
    # ---- roof diagonals: from the north post of one bent to the south post of the next
    g.roof = []
    off = pw / 2 + k.roof_block_length_in / 2 + 0.1  # the last tenth clears the corner of the north posts
    g.roof_off = off
    for j in con.roof:
        lo, hi = j, j + 1  # all the same way, so that each block between bent rafters holds one end
        g.roof.append(P(name=f"DR{j}", n=lo, s=hi, a=(g.post_x[lo], yn - off), b=(g.post_x[hi], ys + off)))
    g.members = _timbers(p, c, con, g)
    return g


def _timbers(p: P, c: P, con: P, g: P) -> list[P]:
    """Every timber of one canopy as (role, section, ends of the centreline, direction of the depth, plies side by side, piece length)."""
    k = c.common
    pw, bd, bt, rd, rb = g.post_w, g.beam_d, g.beam_w / 3, g.rafter_d, g.rafter_b
    cs, sn = math.cos(g.theta), math.sin(g.theta)
    out = []

    def add(mid, role, sec, a, b, depth_dir, length=None):
        a, b = np.array(a, float), np.array(b, float)
        out.append(P(id=mid, role=role, section=sec, a=a, b=b, depth_dir=np.array(depth_dir, float), length=float(np.linalg.norm(b - a)) if length is None else length))

    for ln in "SN":
        yp, yb = g.y_post[ln], g.y_beam[ln]
        for i, x in enumerate(g.post_x):
            add(f"P{ln}{i}", "post", "8x8", (x, yp, g.z_post_bot), (x, yp, g.zc(yp - pw / 2) + g.half_v), (0, 1, 0), g.zc(yp + pw / 2) + g.half_v - g.z_post_bot)
            for q in (-1, 0, 1):
                zt = g.z_beam_top[ln] - bd
                add(f"SB{ln}{i}{q + 1}", "seat_block", "2x8", (x, yb + q * bt, zt - k.seat_block_length_in), (x, yb + q * bt, zt), (1, 0, 0))
        for i, x in enumerate(g.post_x):
            yc = yb + (1 if ln == "S" else -1) * (g.beam_w / 2 + SECTIONS["2x12"][0] / 2)
            for s in (-1, 1):
                zc = g.z_beam_top[ln] - bd - 0.125 + SECTIONS["2x10"][1] / 2
                add(f"C{ln}{i}{'WE'[s > 0]}", "cleat", "2x10", (x + s * pw / 2, yc, zc), (x + s * (pw / 2 + k.cleat_length_in), yc, zc), (0, 0, 1))
        stops = [-con.beam_end_x, *g.post_x[1:-1], con.beam_end_x]
        for j, (a, b) in enumerate(itertools.pairwise(stops)):
            for q in (-1, 0, 1):
                add(f"B{ln}{j}{q + 1}", "beam", "2x12", (a, yb + q * bt, g.z_beam_top[ln] - bd / 2), (b, yb + q * bt, g.z_beam_top[ln] - bd / 2), (0, 0, 1))
    up = (0, -sn, cs)
    for role, xs in (("rafter_bent", g.bent_x), ("rafter_field", g.field_x)):
        for i, x in enumerate(xs):
            add(f"{'RB' if role == 'rafter_bent' else 'RF'}{i}", role, "2x12", (x, 0, g.zc(0)), (x, g.lr * cs, g.zc(g.lr * cs)), up)
            if role == "rafter_field" and con.edge_plies == 2 and i in (0, len(xs) - 1):  # a second plank on its outer side
                x2 = x + math.copysign(rb, x)
                add(f"RF{i}x", role, "2x12", (x2, 0, g.zc(0)), (x2, g.lr * cs, g.zc(g.lr * cs)), up)
    for q in g.pairs:
        off = pw / 2 + q.pack + SECTIONS[k.diagonal][0] / 2
        d_dir = np.cross(q.side, q.ax)
        for s in (-1, 1):
            add(f"{q.name}{'ab'[s > 0]}", q.role, q.sec, q.a - q.ax * q.past + s * off * q.side, q.b + q.ax * q.past + s * off * q.side, d_dir)
            if q.pack:
                for e, w in ((q.a, "f"), (q.b, "t")):
                    add(f"{q.name}{'ab'[s > 0]}{w}", "packing", q.sec, e - q.ax * q.past + s * (off - q.pack) * q.side, e + q.ax * q.past + s * (off - q.pack) * q.side, d_dir)
        for m, share in enumerate([] if q.pack else q.spacers):
            mid = q.a + (q.b - q.a) * share
            add(f"{q.name}s{m}", "spacer", "8x8", mid - q.ax * 5, mid + q.ax * 5, d_dir)
    low = rd / 2 + SECTIONS[k.roof_diagonal][0] / 2
    for q in g.roof:
        ends = []
        d = np.array([q.b[0] - q.a[0], q.b[1] - q.a[1]])
        d = d / np.linalg.norm(d)
        for e, s in ((q.a, -1), (q.b, 1)):
            x, y = e[0] + s * d[0] * 3.0, e[1] + s * d[1] * 3.0
            ends.append((x, y + low * sn, g.zc(y) - low * cs))
        ax = np.array(ends[1]) - np.array(ends[0])
        add(q.name, "roof_diag", k.roof_diagonal, *ends, np.cross(np.array(up), ax / np.linalg.norm(ax)))
    if g.roof:
        for i, x in enumerate(g.post_x):
            for ln, s in (("S", 1), ("N", -1)):
                y0 = g.y_post[ln] + s * (pw / 2 + 0.25 + rd / 2 * sn)
                a = (x, y0, g.zc(y0) - (rd - pw) / 2 * cs)
                y1 = y0 + s * k.roof_block_length_in * cs
                add(f"RK{ln}{i}", "roof_block", "8x8", a, (x, y1, g.zc(y1) - (rd - pw) / 2 * cs), up)
    # blocking between rafters: over both beams (rolling) and on two lines between them
    xs = sorted([*g.bent_x, *g.field_x])
    for x_ in g.rail_on_post:  # offcuts between the bent rafters, one under each L-foot, tops flush
        u, nb = c.common.lfoot_spacing_in / 2, 0
        while u < g.lr - 6:
            y = u * cs
            clear = all(abs(y - g.y_post[ln]) > pw / 2 + 4 and not (g.roof and 0 < (y - g.y_post[ln]) * s < g.post_w / 2 + k.roof_block_length_in + 4) for ln, s in (("S", 1), ("N", -1)))
            if clear:
                add(f"PB{x_:.0f}_{nb}", "pair_block", "8x8", (x_, y - 3 * cs, g.zc(y - 3 * cs) + (rd - pw) / 2 * cs), (x_, y + 3 * cs, g.zc(y + 3 * cs) + (rd - pw) / 2 * cs), up)
                nb += 1
            u += c.common.lfoot_spacing_in
    for ln, y in (("S", g.y_beam["S"]), ("N", g.y_beam["N"]), *((str(i + 1), y) for i, y in enumerate(g.block_y))):
        for i, (a, b) in enumerate(itertools.pairwise(xs)):
            if any(a < x < b for x in g.post_x) or b - a < 6:  # the post, or nothing, fills the gap between a bent pair
                continue
            add(f"K{ln}{i}", "blocking", "2x10" if ln in "SN" else "2x12", (a + rb / 2, y, g.zc(y)), (b - rb / 2, y, g.zc(y)), up)
    return out


def penetration(a: P, b: P) -> float:
    """Least overlap of two timbers as oriented boxes along any separating axis (0 or less: apart)."""
    def box(q):
        ax = (q.b - q.a) / np.linalg.norm(q.b - q.a)
        dd = q.depth_dir - ax * float(q.depth_dir @ ax)
        dd = dd / np.linalg.norm(dd)
        t, d = SECTIONS[q.section]
        return (q.a + q.b) / 2, [ax, dd, np.cross(ax, dd)], [np.linalg.norm(q.b - q.a) / 2, d / 2, t / 2]

    (ca, aa, ha), (cb, ab, hb) = box(a), box(b)
    least = math.inf
    for v in [*aa, *ab, *[np.cross(u, w) for u in aa for w in ab]]:
        n = np.linalg.norm(v)
        if n < 1e-9:
            continue
        v = v / n
        least = min(least, sum(h * abs(float(v @ u)) for h, u in zip(ha, aa)) + sum(h * abs(float(v @ u)) for h, u in zip(hb, ab)) - abs(float(v @ (cb - ca))))
    return least


MEANT = {frozenset(("rafter_bent", "beam")), frozenset(("rafter_field", "beam"))}  # the birdsmouth


def clashes(g: P, tol: float = 0.05) -> list[tuple]:
    """Pairs of timbers that would occupy the same space."""
    out = []
    for a, b in itertools.combinations(g.members, 2):
        if frozenset((a.role, b.role)) in MEANT or np.linalg.norm((a.a + a.b - b.a - b.b) / 2) > (np.linalg.norm(a.b - a.a) + np.linalg.norm(b.b - b.a)) / 2 + 12:
            continue
        pen = penetration(a, b)
        if pen > tol:
            out.append((a.id, b.id, round(pen, 2)))
    return out


def con_end(g: P) -> float:
    """Beam past the end post's centreline."""
    return g.con.beam_end_x - max(g.post_x)


def placements(p: P, c: P, g: P) -> list[dict]:
    """Distances the rated values of the joints depend on, and clearances without which the parts do not go together."""
    k, out = c.common, []

    def put(where, what, have, need):
        out.append({"where": where, "what": what, "have_in": round(float(have), 2), "need_in": round(float(need), 2), "ok": bool(have >= need - 1e-6)})

    cols = k.screw_columns_in
    sleeve = g.z_post_bot + p.connectors.mpb_sleeve_height_in + 0.5  # the planks are cut level here
    put("Diagonal screws", "to the post's edge", g.post_w / 2 - max(cols), 1.5)
    for q in g.pairs:
        rows = q.rows
        pts = [(x, z) for x in cols for z in rows]
        put(q.name, "screws apart, any two", min(math.dist(a, b) for a, b in itertools.combinations(pts, 2)), 3.0)
        ca, sa = math.cos(math.radians(q.angle)), math.sin(math.radians(q.angle))
        perp = max(abs(z * ca - x * sa) for x, z in pts)
        put(q.name, "screws to the plank's edge", q.d / 2 - perp, 1.0)
        put(q.name, "screws to the plank's square end, along the grain", q.past - max(x * ca + z * sa for x, z in pts), 3.0)
        lo = min(q.a[2], q.b[2])
        for x, z in pts:  # the level cut above the sleeve takes the lowest corner off
            down = lo + z - sleeve
            put(q.name, "lowest screws to the level cut above the base, square to the cut", down, 1.0) if z == min(rows) else None
            if z == min(rows):
                put(q.name, "the same along the grain", down / sa, 3.0)
    tops = {ln: [q for q in g.pairs if any(abs(e[1] - g.y_post[ln]) < 1 for e in (q.a, q.b))] for ln in "SN"}
    for ln, qs in tops.items():
        for i, x in enumerate(g.post_x):
            zs = sorted((float(e[2]), q.name, max(q.rows)) for q in qs for e in (q.a, q.b) if abs(e[0] - x) < 1 and abs(e[1] - g.y_post[ln]) < 1)
            for (za, a, ra), (zb, b, rb_) in itertools.pairwise(zs):
                put(f"P{ln}{i}", f"screw groups of {a} and {b}, nearest rows", zb - za - ra - rb_, 3.0)
        rafter_low = g.zc(g.y_post[ln]) - 1.5 * math.tan(g.theta) - 3.0
        bolt_top = g.z_beam_top[ln] - g.beam_d / 2 + k.beam_bolt_spacing_in * (k.beam_bolts_per_end - 1) / 2
        put(f"P{ln}", "beam bolts below the lowest rafter screws (they cross)", rafter_low - bolt_top, 1.0)
    if g.con.get("crossed"):
        put("Crossed diagonals", "tips of the outer pair's screws from the two faces apart", g.post_w - 2 * (k.screw_cross_length_in - 2 * SECTIONS[k.diagonal_ns][0]), 1.0)
        put("Crossed diagonals", "free part of an outer plank below 50 thicknesses (NDS 3.7.1.4): room left", 50 * SECTIONS[k.diagonal_ns][0] - max(max(q.spacers[0], 1 - q.spacers[0]) * q.length for q in g.pairs if q.pack), 0.0)
    tip = g.post_w / 2 - (k.screw_ns_length_in - SECTIONS[k.diagonal_ns][0])
    put("Diagonal screws", "north-south: tips to the seat block bolts' holes, which cross on the post's centreline", tip - (p.frame.beam_bolt_dia_in + 1 / 16) / 2, 0.5)
    for ln in "SN":
        tops_ew = [q.b[2] + max(q.rows) for q in g.pairs if q.role == "diag_ew" and abs(q.a[1] - g.y_post[ln]) < 1]
        if tops_ew:
            put(f"P{ln}", "east-west: top screws below the seat block and its bolts", g.z_beam_top[ln] - g.beam_d - k.seat_block_length_in - max(tops_ew), 1.0)
    put("Diagonal screws", "east-west: tips from the two faces apart", g.post_w - 2 * (k.screw_ew_length_in - SECTIONS[k.diagonal][0]), 1.0)
    put("Beam bolts", "to the beam's lower edge, loaded under uplift", g.beam_d / 2 - k.beam_bolt_spacing_in * (k.beam_bolts_per_end - 1) / 2, 4 * p.frame.beam_bolt_dia_in)
    put("Cleat screws", "to the cleat's and the beam's edge", (SECTIONS["2x10"][1] - 3.0 * (k.cleat_screw_rows - 1)) / 2 - 0.125, 1.0)
    put("Cleat screws", "to the cleat's two ends, along the grain", (k.cleat_length_in - 3.0 * (k.cleat_screw_columns - 1)) / 2, 3.0)
    put("Cleat screws", "to the end of the beam", con_end(g) - g.post_w / 2 - (k.cleat_length_in + 3.0 * (k.cleat_screw_columns - 1)) / 2, 3.0)
    put("Beam slots", "room for a green post to shrink and for the other movements, each side", k.beam_slot_half_in, k.post_shrink_ratio * g.post_w / 2 + k.slot_other_in)
    put("Beam slots", "bolt to a butted beam end, less the slot (2 diameters)", g.post_w / 4 - k.beam_slot_half_in, 2 * p.frame.beam_bolt_dia_in)
    put("Roof block", "field rafter clear of the bent rafters", min((abs(f - b) - g.rafter_b for f in g.field_x for b in g.bent_x), default=9.0), 1.0)
    return out


# ---- parking ------------------------------------------------------------------------------------------------------------
def stalls(c: P, g: P) -> list[P]:
    """The bays open to the north, with their clear width at the ground, at bumper height and overhead, and the clear depth."""
    k = c.common
    dt = SECTIONS[k.diagonal][0]
    out = []
    inner = g.post_w / 2 + dt * (2 if g.con.get('crossed') else 1)  # face of the diagonal in the partition, from the post's centre
    for j, (a, b) in enumerate(itertools.pairwise(g.post_x)):
        if j in g.con.front:
            continue
        rear_y = g.y_post["S"] + g.post_w / 2 + (dt if j in g.con.rear else 0.0)
        ped = k.pedestal_square_in / 2
        depth = g.front_drip - rear_y
        open_rear = j not in g.con.rear
        out.append(P(bay=j, x=(a + b) / 2, a=a, b=b, width_above=b - a - 2 * inner, width_ground=b - a - 2 * ped, rear_y=rear_y, depth=depth, open_rear=open_rear,
                     depth_through=g.front_drip - g.rear_drip if open_rear else None))
    return out


def headroom(g: P, y: float) -> float:
    """Height of the lowest thing over a point y (level across the stall): beam or rafter, less the flat roof diagonal if there is one."""
    z = g.zc(y) - g.half_v - (SECTIONS["2x6"][0] / math.cos(g.theta) if g.roof else 0.0)
    for ln in "SN":
        if abs(y - g.y_beam[ln]) <= g.beam_w / 2:
            z = min(z, g.z_beam_top[ln] - g.beam_d)
    return z


def park(c: P, g: P, s: P, length: float, height: float, width: float, allow: P, name: str = "") -> P:
    """One vehicle nosed in against the wheel stop. All figures are after the driving allowances unless the key says bare."""
    k = c.common
    lean = allow.cross_slope_pct / 100 * height
    need = width + 2 * (allow.steering_each_side_in + allow.tolerance_each_side_in + lean)
    need_ground = width + 2 * (allow.steering_each_side_in + allow.tolerance_each_side_in)
    side_bare = min(s.width_above, s.width_ground) - width
    y_rear = s.rear_y + k.wheel_stop_clear_in
    out_front = max(y_rear + length - g.front_drip, 0.0)
    out_through = 0.0
    if s.open_rear and out_front:  # nose under the rear beam as far as the drip line
        y_rear = max(g.front_drip - length, g.rear_drip)
        out_through = max(y_rear + length - g.front_drip, 0.0)
    y1 = min(y_rear + length, g.front_drip)
    n = 200
    tall = min(headroom(g, y_rear + (y1 - y_rear) * i / n) for i in range(n + 1))
    way_in = min(headroom(g, y) for y in np.linspace(y_rear, g.front_drip, 200))
    return P(vehicle=name, bay=s.bay, side_room_after_allowances=min(s.width_above - need, s.width_ground - need_ground), side_bare=side_bare, one_side_bare=s.width_above - max(s.width_above - s.width_ground, 0) / 2 - width - 3.0, one_side_pier=s.width_ground - width - 3.0,
             y_nose=y_rear, y_tail=y_rear + length, outside_drip=out_through if s.open_rear else out_front, spare_depth=g.front_drip - (y_rear + length),
             nose_under_rear_beam=bool(y_rear < s.rear_y), headroom=min(tall, way_in) - height - allow.vertical_in,
             fits=bool(min(s.width_above - need, s.width_ground - need_ground) >= 0 and min(tall, way_in) >= height + allow.vertical_in and g.front_drip - (y_rear + length) >= -1e-6))


def turn(c: P, tractor: P, front_drip: float) -> P:
    """Apron a quarter turn takes: the tractor is straight when its nose reaches the drip line; its outer front corner sweeps the outside radius about
    a point level with the rear axle. Backing out is the same path the other way."""
    q = c.parking
    ax = q.nose_to_rear_axle_in
    mid = math.sqrt(q.turn_radius_in**2 - ax**2) - tractor.width / 2  # radius of the middle of the rear axle
    return P(axle_y=front_drip + ax, mid=mid, outer=q.turn_radius_in, inner=mid - tractor.width / 2, apron_in=ax + q.turn_radius_in, most_radius_in=q.apron_ft * 12 - ax)


def parking(c: P, g: P) -> P:
    """Every stall with the tractor (full-width box to the top of the upright ROPS) and the cars."""
    eq = access.load_equipment()
    tr = next(v for v in eq.vehicles if v.key == "t2410_rops_box")
    top, wide = tr.steps[0].z_in[1], tr.steps[0].full_width_in
    out = P(stalls=[], allow=eq.allowances, tractor=P(length=tr.length_in, width=wide, height=top))
    for s in stalls(c, g):
        t = park(c, g, s, tr.length_in, top, wide, eq.allowances, tr.name)
        t.step_down = t.one_side_bare  # tractor kept 3 in off the piers of one side: what is left to the partition on the other
        s.tractor = t
        s.extra = P(length=max(t.spare_depth, 0.0), width=t.side_room_after_allowances, height=t.headroom)
        s.cars = [park(c, g, s, v.length_in, v.height_in, v.width_in, eq.allowances, v.name) for v in c.cars]
        for v in s.cars:
            v.door = v.one_side_bare >= c.parking.car_door_in
        out.stalls.append(s)
    out.tractor_stalls = sum(bool(s.tractor.fits) for s in out.stalls)
    out.fits = out.tractor_stalls > 0
    return out


# ---- frame model --------------------------------------------------------------------------------------------------------
def model(p: P, c: P, con: P, g: P, weak: float = 1.0, j="sway", base: bool = False, drop: tuple = (), shelter: float | None = None, ribs: bool = False, tops: bool = False, loose: bool = False):
    """The frame of one canopy, all combinations defined. `drop` leaves named diagonals out (lost bracing).
    ribs: north-south wind also on the panel edge and the blocking lines inside the roof's depth (question E-18).
    tops: the tight screws at the post tops hold the rafters against turning, as a spring of their load-slip stiffness; otherwise a hinge there.
    loose: the cleats stand clear of the posts, next to nothing passes east-west between beam and post (one end of the play estimate)."""
    k = c.common
    mat = timber.materials()
    rho = mat.general.density_pcf / 1728
    m = FEModel3D()
    jf = p.design_criteria.post_torsion_sway_factor if j == "sway" else j
    cs, sn = math.cos(g.theta), math.sin(g.theta)
    for sec in {"8x8", "2x12", k.diagonal, k.diagonal_ns, k.roof_diagonal}:
        v = timber.adjusted(sec, 1.0)
        m.add_material(f"M{sec}", v.e, v.e / 16, 0.3, rho)
    s8, s12, s36, s24 = (timber.section(*q) for q in (("8x8", 1), ("2x12", 1), ("2x12", 3), ("2x12", 2)))
    sr = timber.section(k.roof_diagonal, 1)
    group = top_group(p, g)
    ks = group.k / timber.adjusted("8x8", 1.0).e * 2.0  # second moment of area of a 2 in piece that turns like the group
    m.add_section("post", s8.a, s8.iy, s8.ix, s8.j * jf)
    m.add_section("beam", s36.a, s36.iy, s36.ix, s36.j * 0.01)
    m.add_section("rafter", s12.a, s12.iy * 0.01, s12.ix, s12.j)
    m.add_section("rafter_edge", s24.a, s24.iy * 0.01, s24.ix, s24.j)
    m.add_section("rafter2", s24.a, s24.iy * weak, s24.ix, s24.j)
    for sec in {k.diagonal, k.diagonal_ns}:
        sd = timber.section(sec, 2)
        m.add_section(f"pair{sec}", sd.a, sd.iy, sd.ix, sd.j)
    m.add_section("loose", s8.a * 20, 50.0 * (g.beam_w / 2 + g.post_w / 2) ** 3 / 12 / timber.adjusted("8x8", 1.0).e, s8.ix * 20, s8.j * 20)  # 50 lb/in sideways
    m.add_section("top", s8.a * 20, ks, s8.ix * 20, s8.j * 20)
    m.add_section("flat", sr.a, sr.ix, sr.iy, sr.j)  # lying flat: weak in the vertical plane
    m.add_section("link", s8.a * 20, s8.iy * 20, s8.ix * 20, s8.j * 20)

    def node(name, x, y, z):
        if name not in m.nodes:
            m.add_node(name, x, z, -y)
        return name

    meta = P(posts=[], beams=[], rafters=[], diag=[], roof=[], links=[], bases=[], seats=[])
    npost = len(g.post_x)
    lk4 = g.post_w / 4

    def link(name, a, b, sec="link"):
        m.add_member(name, a, b, "M8x8", sec)
        meta.links.append(name)
        return name

    used = {}  # diagonal joints on each post
    for q in g.pairs:
        for tag, pt in (("a", q.a), ("b", q.b)):
            ln = "S" if abs(pt[1] - g.y_post["S"]) < 1 else "N"
            i = min(range(npost), key=lambda t: abs(g.post_x[t] - pt[0]))
            nm = node(f"P{ln}{i}_{q.name}", pt[0], pt[1], pt[2])
            used[q.name, tag] = nm
    for ln in "SN":
        yp, yb = g.y_post[ln], g.y_beam[ln]
        for i, x in enumerate(g.post_x):
            b0 = node(f"P{ln}{i}_0", x, yp, g.z_pier_top)
            node(f"P{ln}{i}_B", x, yp, g.z_beam_top[ln] - g.beam_d / 2)
            top = node(f"P{ln}{i}_T", x, yp, g.zc(yp))
            if tops:
                rafter_node, top = top, node(f"P{ln}{i}_U", x, yp, g.zc(yp) - 2.0)
                m.add_member(f"TP{ln}{i}", top, rafter_node, "M8x8", "top")
                meta.links.append(f"TP{ln}{i}")
            m.add_member(f"P{ln}{i}", b0, top, "M8x8", "post")
            if not tops:
                m.def_releases(f"P{ln}{i}", Ryj=True)  # the bent rafters clasp two faces: they turn on the post about the east-west axis only
            m.def_support(b0, True, True, True, False, False, False)
            if base:
                kb = p.connectors.mpb_rot_stiffness_lbin_per_rad
                m.def_support_spring(b0, "RX", kb)
                m.def_support_spring(b0, "RZ", kb)
            meta.bases.append(b0)
            meta.posts.append(P(name=f"P{ln}{i}", line=ln, i=i, base=b0, top=top, links=[], interior=0 < i < npost - 1))
            zl = g.zc(yb)
            zb = g.z_beam_top[ln] - g.beam_d / 2
            for tag, dx in ((("W", -lk4), ("E", lk4)) if 0 < i < npost - 1 else (("", 0.0),)):
                # from the post's centreline to the beam's at its true height, turning freely about the bolts (slotted holes); then up to the rafters' level
                at = f"P{ln}{i}_B"
                if dx:
                    link(f"LP{ln}{i}{tag}", at, node(f"P{ln}{i}_B{tag}", x + dx, yp, zb))
                    at = f"P{ln}{i}_B{tag}"
                link(f"LK{ln}{i}{tag}", at, node(f"H{ln}{i}{tag}", x + dx, yb, zb), "loose" if loose else "link")
                m.def_releases(f"LK{ln}{i}{tag}", Rxi=True)
                link(f"LU{ln}{i}{tag}", f"H{ln}{i}{tag}", node(f"B{ln}{i}{tag}", x + dx, yb, zl))
                meta.posts[-1].links.append(P(name=f"LK{ln}{i}{tag}", at=at))
    # rafters
    for i, x in enumerate(g.post_x):
        a, b = node(f"RB{i}_a", x, 0, g.zc(0)), node(f"RB{i}_b", x, g.lr * cs, g.zc(g.lr * cs))
        if g.roof:
            node(f"RB{i}_KS", x, g.y_post["S"] + g.roof_off, g.zc(g.y_post["S"] + g.roof_off))
            node(f"RB{i}_KN", x, g.y_post["N"] - g.roof_off, g.zc(g.y_post["N"] - g.roof_off))
        m.add_member(f"RB{i}", a, b, "M2x12", "rafter2")
        meta.rafters.append(P(name=f"RB{i}", x=x, bent=True, width=g.share.get(x, 0.0)))
    for i, x in enumerate(g.field_x):
        a, b = node(f"RF{i}_a", x, 0, g.zc(0)), node(f"RF{i}_b", x, g.lr * cs, g.zc(g.lr * cs))
        for ln in "SN":
            node(f"RF{i}_{ln}", x, g.y_beam[ln], g.zc(g.y_beam[ln]))
        plies = con.edge_plies if i in (0, len(g.field_x) - 1) else 1
        m.add_member(f"RF{i}", a, b, "M2x12", "rafter" if plies == 1 else "rafter_edge")
        meta.rafters.append(P(name=f"RF{i}", x=x, bent=False, width=g.share[x], plies=plies))
    # beams: butt on interior posts, run past the end posts
    for ln in "SN":
        yb = g.y_beam[ln]
        zl = g.zc(yb)
        for jb in range(npost - 1):
            a = node(f"B{ln}w", -con.beam_end_x, yb, zl) if jb == 0 else f"B{ln}{jb}E"
            b = node(f"B{ln}e", con.beam_end_x, yb, zl) if jb == npost - 2 else f"B{ln}{jb + 1}W"
            nm = f"BM{ln}{jb}"
            m.add_member(nm, a, b, "M2x12", "beam")
            rel = {}
            if jb:
                rel |= {"Ryi": True}
            if jb < npost - 2:
                rel |= {"Ryj": True}
            if rel:
                m.def_releases(nm, **rel)
            meta.beams.append(P(name=nm, line=ln, j=jb))
    pin = {"Ryi": True, "Rzi": True, "Ryj": True, "Rzj": True, "Rxi": True}
    for q in g.pairs:
        if q.name in drop:
            continue
        m.add_member(q.name, used[q.name, "a"], used[q.name, "b"], f"M{q.sec}", f"pair{q.sec}")
        m.def_releases(q.name, **pin)
        meta.diag.append(q)
    low = g.rafter_d / 2 + SECTIONS[k.roof_diagonal][0] / 2  # the flat diagonals work under the rafters
    for q in g.roof:
        if q.name in drop:
            continue
        ends = []
        for i, y, tag in ((q.n, q.a[1], "KN"), (q.s, q.b[1], "KS")):
            nm = f"RB{i}_{tag}l"
            if nm not in m.nodes:
                node(nm, g.post_x[i], y + low * sn, g.zc(y) - low * cs)
                link(f"LR{i}{tag}", f"RB{i}_{tag}", nm)
            ends.append(nm)
        m.add_member(q.name, *ends, f"M{k.roof_diagonal}", "flat")
        m.def_releases(q.name, **pin)
        meta.roof.append(q)

    # ---- loads
    f = p.frame
    zero = P(S=P(length=0.0), N=P(length=0.0))
    gw = P(mean_roof_height=g.mean_roof_height, plan_depth=g.plan_depth, array_w=g.array_w, rafter_d=g.rafter_d, panel_t=g.panel_t, z_post_s_top=g.z_post_top["S"],
           z_post_n_top=g.z_post_top["N"], post_w=g.post_w, slope_len=g.slope_len, rafter_x=[*g.bent_x, *g.field_x], brace_ns=zero)
    w = loads.wind(p, gw)
    sn_ = loads.snow(p, gw)
    rails_ft = (4 * g.array_w if g.rail_u else len(g.rail_x) * g.slope_len) / 12
    n_pan = g.rows * g.cols
    dpsf = (n_pan * (p.panel.weight_lb + f.hardware_lb_per_panel) + rails_ft * p.rail.weight_plf) / g.area_ft2
    # blocking, spacers and seat blocks are not members of the model: spread over the roof area
    extra = sum(SECTIONS[q.section][0] * SECTIONS[q.section][1] * q.length for q in g.members if q.role in ("blocking", "spacer", "seat_block", "roof_block", "pair_block")) * rho / g.area_ft2
    dmin = mat.general.density_min_pcf / mat.general.density_pcf
    m.add_member_self_weight("FY", -1.0, "D")
    m.add_member_self_weight("FY", -dmin, "Dmin")
    for lk in meta.links:
        sw = s8.a * 20 * rho
        m.add_member_dist_load(lk, "FY", sw, sw, case="D")
        m.add_member_dist_load(lk, "FY", sw * dmin, sw * dmin, case="Dmin")
    dc = p.design_criteria

    def roof(r, case, south, north, vertical=False):
        """psf of slope area on the south and north halves; pressure positive toward the top surface: force (0, -c, -s) on model axes X, Y, Z."""
        cy, cz = (1.0, 0.0) if vertical else (cs, sn)
        if not r.width:
            return
        if g.rail_u:
            each = r.width * g.slope_len / len(g.rail_u) / 144
            for t, u in enumerate(g.rail_u):
                q = (south if t < len(g.rail_u) / 2 else north) * each
                m.add_member_pt_load(r.name, "FY", -q * cy, u, case=case)
                if cz:
                    m.add_member_pt_load(r.name, "FZ", -q * cz, u, case=case)
        else:  # a rail lies along the rafter
            sc = max(g.slope_len / g.lr, 1.0) * r.width / 144
            lo, hi = max(0.0, -g.overhang), min(g.lr, g.lr + g.overhang)
            for q, x1, x2 in ((south * sc, lo, g.lr / 2), (north * sc, g.lr / 2, hi)):
                m.add_member_dist_load(r.name, "FY", -q * cy, -q * cy, x1, x2, case=case)
                if cz:
                    m.add_member_dist_load(r.name, "FZ", -q * cz, -q * cz, x1, x2, case=case)

    for r in meta.rafters:
        roof(r, "D", dpsf + extra, dpsf + extra, True)
        roof(r, "Dmin", dpsf + extra * dmin, dpsf + extra * dmin, True)
        roof(r, "S", sn_.ps_psf * cs, sn_.ps_psf * cs, True)
        roof(r, "Lr", dc.roof_live_psf * cs, dc.roof_live_psf * cs, True)
        for pat in w.patterns:
            roof(r, pat.name, *((pat.pl_psf, pat.pw_psf) if pat.gamma == 0 else (pat.pw_psf, pat.pl_psf)))
        roof(r, "Wcc+", w.cc.zone1.p_pos_psf, w.cc.zone1.p_pos_psf)
        roof(r, "Wcc-", w.cc.zone1.p_neg_psf, w.cc.zone1.p_neg_psf)
        for n in w.ew_patterns:
            pr = loads.ew_roof_pressure(w, gw, n, r.x)
            roof(r, n, pr, pr)
    qd = w.qh_psf * w.g * dc.ew_cf_member / 144
    shelter = dc.ew_shielding_factor if shelter is None else shelter

    def seen(name, axis):
        """Length of a member as the wind along `axis` (0 east, 2 south) sees it, over its true length."""
        mem = m.members[name]
        d = np.array([mem.j_node.X - mem.i_node.X, mem.j_node.Y - mem.i_node.Y, mem.j_node.Z - mem.i_node.Z])
        ln = np.linalg.norm(d)
        d[axis] = 0
        return float(np.linalg.norm(d) / ln)

    ns_total = ew_total = 0.0
    face = [(q.name, g.post_w, g.post_w) for q in meta.posts]  # breadth to an east-west wind, to a north-south wind
    for q in meta.diag:  # one of each pair, its twin in its lee; edge-on a pair shows two edges
        t2 = 2 * SECTIONS[q.sec][0]
        flat_ew, flat_ns = (q.d, t2) if q.role == "diag_ns" else (t2, q.d)
        face.append((q.name, flat_ew, flat_ns))
    face += [(q.name, 0.0, g.beam_d) for q in meta.beams]
    for name, b_ew, b_ns in face:
        ln = m.members[name].L()
        qe, qn = qd * b_ew * seen(name, 0), qd * b_ns * seen(name, 2)
        ew_total += qe * ln
        ns_total += qn * ln
        for n in w.ew_patterns:
            sg = 1 if n[1] == "E" else -1
            if qe:
                m.add_member_dist_load(name, "FX", sg * qe, sg * qe, case=n)
        for pat in w.patterns:
            sg = 1 if pat.gamma == 0 else -1
            m.add_member_dist_load(name, "FZ", sg * qn, sg * qn, case=pat.name)
    if ribs:
        for r in meta.rafters:
            tr = g.array_w / len(meta.rafters)
            per = qd * tr * ((p.rail.height_in + g.panel_t) + (len(g.block_y) + 2) * g.rafter_d * p.model.ns_shielding_factor) / g.lr
            ns_total += per * g.lr
            for pat in w.patterns:
                sg = 1 if pat.gamma == 0 else -1
                m.add_member_dist_load(r.name, "FZ", sg * per, sg * per, case=pat.name)
    edge = g.rafter_d + f.stack_rafter_to_panel_in + g.panel_t
    order = sorted(meta.rafters, key=lambda q: q.x)
    for n in w.ew_patterns:
        sg = 1 if n[1] == "E" else -1
        first = order[0] if sg > 0 else order[-1]
        for r in order:
            q = qd * g.rafter_d * shelter * (2 if r.bent else 1)  # a bent pair shows two planks
            if r is first:
                q += qd * (edge * g.slope_len / g.lr - g.rafter_d * shelter)
            m.add_member_dist_load(r.name, "FX", sg * q, sg * q, case=n)
            if n == w.ew_patterns[0]:
                ew_total += q * g.lr
    meta.ns_drag_lb, meta.ew_drag_lb = ns_total, ew_total
    # least force of ASCE 7-16 27.1.5 on the outline, east-west: never governs here, kept as a check
    meta.ew_min_lb = dc.min_wind_psf * (edge * g.slope_len + sum(m.members[q.name].L() * g.post_w for q in meta.posts)) / 144
    if meta.ew_min_lb > ew_total:
        for n in w.ew_patterns:
            sg = 1 if n[1] == "E" else -1
            for r in order:
                q = (meta.ew_min_lb - ew_total) / len(order) / g.lr
                m.add_member_dist_load(r.name, "FX", sg * q, sg * q, case=n)
    meta.combos = loads.combinations(w)
    for cb in meta.combos:
        m.add_load_combo(cb.name, cb.factors)
    meta.wind, meta.snow, meta.dead_psf, meta.extra_psf = w, sn_, dpsf, extra
    return m, meta


def top_group(p: P, g: P) -> P:
    """The twelve screws at a post top as a group: positions in the plane of the rafters, stiffness against turning."""
    f = p.frame
    pts = [(x, (i - (n - 1) / 2) * f.rafter_post_screw_spacing_in) for x, n in zip(f.rafter_post_screw_columns_in, f.rafter_post_screws_per_column, strict=True) for i in range(n)]
    r2 = 2 * sum(x * x + z * z for x, z in pts)
    return P(pts=pts, r2=r2, rmax=max(math.hypot(*q) for q in pts), k=180000 * p.connectors.sds_shank_dia_in**1.5 * r2)


def solve(p: P, c: P, con: P, g: P, **kw) -> P:
    m, meta = model(p, c, con, g, **kw)
    m.analyze_linear(check_statics=False)
    for mem in m.members.values():
        for q in (mem, *mem.sub_members.values()):
            fixed = q.T()
            q.T = lambda fixed=fixed: fixed
    r = P(model=m, meta=meta, combos=meta.combos, reactions={})
    for cb in meta.combos:
        r.reactions[cb.name] = {b: tuple(float(getattr(m.nodes[b], a)[cb.name]) for a in ("RxnFX", "RxnFY", "RxnFZ", "RxnMX", "RxnMZ")) for b in meta.bases}
    r.stiff = max(max(abs(float(n.DX[cb.name])), abs(float(n.DY[cb.name])), abs(float(n.DZ[cb.name]))) for n in m.nodes.values() for cb in meta.combos)
    return r


def stations(r: P, name: str, combo: str, inner: int = 3) -> list[tuple]:
    """(axial +compression, Mz, My, shear resultant) either side of every node of a member and at points between."""
    mem = r.model.members[name]
    out, x0 = [], 0.0
    for sm in mem.sub_members.values():
        ln = sm.L()
        for t in [1e-6, *[(i + 1) / (inner + 1) for i in range(inner)], 1 - 1e-6]:
            x = t * ln
            out.append((float(sm.axial(x, combo)), float(sm.moment("Mz", x, combo)), float(sm.moment("My", x, combo)),
                        math.hypot(float(sm.shear("Fy", x, combo)), float(sm.shear("Fz", x, combo))), x0 + x))
        x0 += ln
    return out


def end_force(r: P, name: str, at: str, combo: str) -> np.ndarray:
    """Global force and moment (6 values, canopy axes x east, y north, z up) that member `name` puts on the node `at`."""
    for sm in r.model.members[name].sub_members.values():
        for off, nd in ((0, sm.i_node), (6, sm.j_node)):
            if nd.name == at:
                fo = [-float(sm.F(combo)[off + t, 0]) for t in range(6)]
                return np.array([fo[0], -fo[2], fo[1], fo[3], -fo[5], fo[4]])
    raise KeyError((name, at))
