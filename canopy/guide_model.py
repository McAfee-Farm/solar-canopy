"""Solids for the build-guide pictures.

The timber comes from the same member list as the STEP model, with its cuts (sloped post tops, birdsmouths,
brace daps) made by cutting boxes with planes. The hardware is drawn as simple stand-ins at the positions
the geometry gives for it: enough to show where a part goes and which way round, not its exact shape.

Module-local inches: x east, y north, z up.
"""

from __future__ import annotations

import math

import numpy as np

from . import bom, cad, foundation
from . import render3d as r3
from .params import P


def _part(pid: str, group: str, shapes: list, tone: str, smooth: bool = False, **meta) -> P:
    pts = np.vstack([np.vstack(f) for f in shapes])
    return P(id=pid, group=group, shapes=shapes, tone=tone, smooth=smooth, center=tuple(pts.mean(axis=0)), lo=tuple(pts.min(axis=0)), hi=tuple(pts.max(axis=0)), **meta)


def bolt_ends(b: P, g: P) -> tuple[np.ndarray, np.ndarray]:
    """Where the head bears (a point on the outside face of the first piece) and the unit vector toward the nut."""
    if b.axis == "y":
        line = b.post[1] if b.post else ("S" if abs(b.pos[1] - g.y_beam_s) < abs(b.pos[1] - g.y_beam_n) else "N")
        sgn = -1 if line == "S" else 1  # the outer face of the south line faces south
        inner = b.pos[1] - sgn * b.plies[-1] / 2  # the last piece (post or beam) is centred on the bolt's position
        return np.array([b.pos[0], inner + sgn * b.grip, b.pos[2]]), np.array([0.0, -sgn, 0.0])
    if len(b.plies) == 3:  # brace, post, brace: symmetric
        return np.array([b.pos[0] - b.grip / 2, b.pos[1], b.pos[2]]), np.array([1.0, 0.0, 0.0])
    xp = min(g.post_x, key=lambda x: abs(x - b.pos[0]))
    sx = 1.0 if b.pos[0] > xp else -1.0  # head on the rafter's inner face, nut on the brace leaf
    return np.array([b.pos[0] - sx * b.grip / 2, b.pos[1], b.pos[2]]), np.array([sx, 0.0, 0.0])


def bolt_shapes(b: P, g: P) -> list:
    """Head, washers, nut and the thread that stands out, for one through-bolt."""
    fit = bom.bolt_fit(b)
    head, d = bolt_ends(b, g)
    up = np.array([0.0, 0.0, 1.0])
    shapes = []

    def stack(at, direction, plate, rounds, hex_t):
        q = at
        if plate:
            c = q + direction * bom.PLATE_T / 2
            shapes.append(r3.box(c, direction, up, (bom.PLATE_T, 3.0, 3.0)))
            q = q + direction * bom.PLATE_T
        for _ in range(rounds):
            shapes.append(r3.prism(q, q + direction * bom.WASHER_T, 1.0, 20))
            q = q + direction * bom.WASHER_T
        shapes.append(r3.prism(q, q + direction * hex_t, 0.65, 6))
        return q + direction * hex_t

    plate_head = fit.head_washer.startswith("3 in")
    stack(head, -d, plate_head, 0 if plate_head else 1, 0.5)
    nut_plate = fit.nut_washers.startswith("3 in")
    rounds = fit.round_washers - (0 if plate_head else 1)
    nut_face = head + d * b.grip
    nut_out = stack(nut_face, d, nut_plate, rounds, 0.65)
    under_head = head - d * (bom.PLATE_T if plate_head else bom.WASHER_T)
    end = under_head + d * fit.length
    if (end - nut_out).dot(d) > 0.05:
        shapes.append(r3.prism(nut_out, end, b.dia / 2, 12))
    return shapes


def rafter_shapes(g: P, x: float, box_faces: list) -> list:
    """A rafter with its two birdsmouths, as three convex pieces split at the inside corner of each seat."""
    c, s = math.cos(g.theta), math.sin(g.theta)
    sl = (0.0, c, s)
    cs_ = (x, g.y_seat_s[0], g.z_beam_s_top)  # inside corner of the south birdsmouth: plumb cut meets level seat
    cn_ = (x, g.y_seat_n[0], g.z_beam_n_top)
    south = r3.clip(r3.clip(box_faces, cs_, sl), cs_, (0, 1, 0))
    mid = r3.clip(r3.clip(box_faces, cs_, (0, -c, -s)), cs_, (0, 0, -1))
    mid = r3.clip(r3.clip(mid, cn_, sl), cn_, (0, 1, 0))
    north = r3.clip(r3.clip(box_faces, cn_, (0, -c, -s)), cn_, (0, 0, -1))
    return [south, mid, north]


def build(p: P, g: P) -> dict[str, P]:
    """Every part of one canopy, keyed by id."""
    cn = p.connectors
    th = g.theta
    c, s = math.cos(th), math.sin(th)
    n_roof = (0.0, -s, c)
    rd, rb, pw, bd, bw = g.rafter_d, 1.5, g.post_w, g.beam_d, g.beam_w
    top_pt, bot_pt = g.pt(0, 0, rd / 2), g.pt(0, 0, -rd / 2)
    parts: dict[str, P] = {}

    def add(part):
        assert part.id not in parts, part.id
        parts[part.id] = part

    # ---- timber, rails, panels ------------------------------------------------------------------------
    for b in cad.boxes(p, g):
        if b.get("cylinder"):
            add(_part(f"PIER-{b.id}", "pier", [r3.prism((b.center[0], b.center[1], 0.0), (b.center[0], b.center[1], g.z_pier_top), b.size[0] / 2, 40)], "concrete",
                      smooth=True, post=b.id))
            continue
        faces = r3.box(b.center, b.x_dir, b.z_dir, b.size)
        if b.kind == "post":
            shapes = [r3.clip(faces, top_pt, n_roof)]
        elif b.kind == "rafter":
            shapes = rafter_shapes(g, b.center[0], faces)
        elif b.role == "brace_ns":
            xp = min(g.post_x, key=lambda x: abs(x - b.center[0]))
            sx = 1.0 if b.center[0] > xp else -1.0
            kn = b.size[1]
            leaf_c = (b.center[0] + sx * rb / 2, b.center[1], b.center[2])
            leaf = r3.box(leaf_c, b.x_dir, b.z_dir, (b.size[0], kn - rb, b.size[2]))
            shapes = [r3.clip(faces, bot_pt, n_roof), r3.clip(r3.clip(leaf, bot_pt, (0, s, -c)), top_pt, n_roof)]
        else:
            shapes = [faces]
        tone = {"panel": "panel", "rail": "rail"}.get(b.kind, "built")
        add(_part(b.id, b.role, shapes, tone))

    # ---- ground ---------------------------------------------------------------------------------------
    x_lo, x_hi = g.post_x[0] - 48, g.post_x[-1] + 48
    y_lo, y_hi = g.y_post_s - 48, g.y_post_n + 48
    add(_part("GROUND", "ground", [r3.box(((x_lo + x_hi) / 2, (y_lo + y_hi) / 2, -1.0), (1, 0, 0), (0, 0, 1), (x_hi - x_lo, y_hi - y_lo, 2.0))], "ghost"))

    # ---- post bases, with the screws that hold the post -------------------------------------------------
    hs = cn.mpb_sleeve_height_in
    for pr in g.piers:
        zb = g.z_post_bot
        shapes = [r3.box((pr.x, pr.y, (g.z_pier_top + zb) / 2), (1, 0, 0), (0, 0, 1), (5.0, 5.0, zb - g.z_pier_top))]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            cc = (pr.x + dx * (pw / 2 + 0.1), pr.y + dy * (pw / 2 + 0.1), zb + hs / 2)
            size = (0.2, pw + 0.4, hs) if dx else (pw + 0.4, 0.2, hs)
            shapes.append(r3.box(cc, (1, 0, 0), (0, 0, 1), size))
        add(_part(f"BASE-{pr.id}", "base", shapes, "steel", post=pr.id))
        k = 0
        per_face = cn.mpb_screws // 4
        cols = 3
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for j in range(per_face):
                a = (j % cols - 1) * 2.3
                z = zb + 1.4 + (j // cols) * (hs - 2.8) / max(per_face // cols - 1, 1)
                q = np.array([pr.x + dx * (pw / 2 + 0.2) + (0 if dx else a), pr.y + dy * (pw / 2 + 0.2) + (a if dx else 0), z])
                d = np.array([dx, dy, 0.0])
                k += 1
                add(_part(f"BSCREW-{pr.id}-{k}", "screw:base", [r3.prism(q, q + d * 0.2, 0.32, 8)], "steel", smooth=True, post=pr.id))

    # ---- bolts ----------------------------------------------------------------------------------------
    for i, b in enumerate(g.bolts):
        head, d = bolt_ends(b, g)
        add(_part(f"BOLT-{i + 1:03d}", f"bolt:{b.use}", bolt_shapes(b, g), "steel", use=b.use, post=b.post, head=tuple(head), nut=tuple(head + d * b.grip), pos=b.pos))

    # ---- structural screws ------------------------------------------------------------------------------
    for i, q in enumerate(g.screws):
        sx = -1.0 if q.side == "W" else 1.0
        a = np.array(q.pos)
        add(_part(f"SDS-R{i + 1:03d}", "screw:rafter", [r3.prism(a, a + np.array([sx * 0.22, 0, 0]), 0.34, 8)], "steel", smooth=True, post=q.post, side=q.side, pos=q.pos))
    for i, q in enumerate(g.ply_screws):
        sgn = (-1.0 if q.line == "S" else 1.0) * (1.0 if q.face == "outer" else -1.0)
        a = np.array(q.pos)
        add(_part(f"SDS-P{i + 1:03d}", "screw:ply", [r3.prism(a, a + np.array([0, sgn * 0.22, 0]), 0.34, 8)], "steel", smooth=True, line=q.line, face=q.face,
                  joint_x=q.joint_x, pos=q.pos))

    # ---- straps across the beam butt joints -------------------------------------------------------------
    for line, yb, zt, sgn in (("S", g.y_beam_s, g.z_beam_s_top, -1), ("N", g.y_beam_n, g.z_beam_n_top, 1)):
        for x in g.post_x[1:-1]:
            add(_part(f"STRAP-{line}{g.post_x.index(x) + 1}", "strap", [r3.box((x, yb + sgn * (bw / 2 + 0.06), zt - bd / 2), (1, 0, 0), (0, 0, 1),
                                                                               (cn.strap_length_in, 0.12, cn.strap_width_in))], "steel", line=line, joint_x=x))
        # hurricane ties: one on each face of the beam at every field-rafter seat
        for x in g.field_rafter_x:
            for face in (-1, 1):
                yf = yb + face * bw / 2
                shapes = [r3.box((x, yf + face * 0.06, zt - 1.75), (1, 0, 0), (0, 0, 1), (5.0, 0.12, 3.5))]
                for side in (-1, 1):
                    shapes.append(r3.box((x + side * (rb / 2 + 0.06), yf + face * 0.06 - face * 0.75, zt + 2.25), (0, 1, 0), (0, 0, 1), (1.62, 0.12, 4.5)))
                add(_part(f"TIE-{line}-{g.field_rafter_x.index(x) + 1}-{'S' if face < 0 else 'N'}", "tie", shapes, "steel", line=line, x=x))

    # ---- L-feet under the rails -------------------------------------------------------------------------
    for j, u in enumerate(g.rail_u):
        for i, x in enumerate(g.rafter_x):
            base = r3.box(g.pt(x, u + 1.8, rd / 2 + 0.125), (0, c, s), n_roof, (3.2, 1.5, 0.25))
            leg = r3.box(g.pt(x, u + 0.8 + 0.125, rd / 2 + 1.5), (0, c, s), n_roof, (0.25, 1.5, 3.0))
            add(_part(f"LFOOT-{j + 1}-{i + 1:02d}", "lfoot", [base, leg], "steel", rail=j, x=x))

    # ---- temporary 2x4 braces on the posts ----------------------------------------------------------------
    for pr in g.piers:
        inward = 1.0 if pr.id[1] == "S" else -1.0  # toward the middle of the canopy
        east = 1.0 if pr.x <= 0 else -1.0
        a0, a1 = np.array([pr.x + east * (pw / 2 + 0.75), pr.y, 46.0]), np.array([pr.x + east * (pw / 2 + 0.75), pr.y + inward * 46.0, 1.0])
        b0, b1 = np.array([pr.x, pr.y + inward * (pw / 2 + 0.75), 40.0]), np.array([pr.x + east * 46.0, pr.y + inward * (pw / 2 + 0.75), 1.0])
        shapes = [r3.box((a0 + a1) / 2, a1 - a0, (1, 0, 0), (float(np.linalg.norm(a1 - a0)) + 8, 3.5, 1.5)),
                  r3.box((b0 + b1) / 2, b1 - b0, (0, 1, 0), (float(np.linalg.norm(b1 - b0)) + 8, 3.5, 1.5))]
        add(_part(f"TEMP-{pr.id}", "temp", shapes, "temp", post=pr.id))
    return parts


def pier_parts(p: P, g: P, cut: bool = True) -> dict[str, P]:
    """One pier with everything that goes into it, at the origin, for the foundation pictures. With `cut` the
    ground, the concrete and the form tube are sliced on the plane through the pier's axis so the inside shows."""
    fd, cn = p.foundation, p.connectors
    cg = foundation.cage(p, g)
    r = fd.pier_dia_in / 2
    depth = fd.pier_depth_in  # concrete below grade; the hole is deeper by the stone
    hole = depth + fd.gravel_base_in
    pw = g.post_w
    parts: dict[str, P] = {}

    def add(pid, group, shapes, tone, smooth=False, **meta):
        parts[pid] = _part(pid, group, shapes, tone, smooth, **meta)

    def half(shape):  # keep the north half
        return r3.clip(shape, (0, 0, 0), (0, -1, 0)) if cut else shape

    def ring(z0, z1, r_in, r_out, n=40, a0=0.0, a1=180.0):
        out = []
        for k in range(n):
            t0, t1 = (math.radians(a0 + (a1 - a0) * q / n) for q in (k, k + 1))
            pts = [(rr * math.cos(t), rr * math.sin(t)) for rr, t in ((r_in, t0), (r_out, t0), (r_out, t1), (r_in, t1))]
            lo = np.array([(x, y, z0) for x, y in pts])
            hi = np.array([(x, y, z1) for x, y in pts])
            out.append([lo, hi] + [np.array([lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]]) for i in range(4)])
        return out

    span = (0.0, 180.0) if cut else (0.0, 360.0)
    add("SOIL", "soil", ring(-hole - 8, 0.0, r, r + 26, a0=span[0], a1=span[1]) + [half(r3.prism((0, 0, -hole - 8), (0, 0, -hole), r, 40))], "soil", smooth=True)
    add("STONE", "stone", [half(r3.prism((0, 0, -hole), (0, 0, -depth), r, 40))], "stone", smooth=True)
    add("TUBE", "tube", ring(g.z_pier_top - fd.form_tube_length_in, g.z_pier_top, r, r + 0.5, a0=span[0], a1=span[1]), "temp", smooth=True)
    add("CONCRETE", "concrete", [half(r3.prism((0, 0, -depth), (0, 0, g.z_pier_top), r - 0.02, 40))], "concrete", smooth=True)
    add("PAVER", "paver", [r3.box((0, 0, -depth + fd.rebar_cover_in / 2), (1, 0, 0), (0, 0, 1), (16, 16, fd.rebar_cover_in))], "stone")
    # the cage: verticals inside the ties, one in each corner and the rest between
    hsq = fd.rebar_cage_square_in / 2
    dv, dt = 0.5, 0.375
    off = hsq - dt - dv / 2
    nside = fd.rebar_vertical_count // 4
    corners = [(-off, -off), (off, -off), (off, off), (-off, off)]
    k = 0
    for a, b in zip(corners, corners[1:] + corners[:1]):
        for j in range(nside):
            k += 1
            x, y = a[0] + (b[0] - a[0]) * j / nside, a[1] + (b[1] - a[1]) * j / nside
            add(f"VERT-{k}", "rebar_vertical", [r3.prism((x, y, cg.vertical_bot), (x, y, cg.vertical_top), dv / 2, 12)], "steel", smooth=True)
    ht = hsq - dt / 2
    for k, z in enumerate(cg.tie_z):
        sides = [((-ht, -ht), (ht, -ht)), ((ht, -ht), (ht, ht)), ((ht, ht), (-ht, ht)), ((-ht, ht), (-ht, -ht))]
        add(f"TIE-{k + 1}", "rebar_tie", [r3.prism((*a, z - dt / 2), (*b, z - dt / 2), dt / 2, 8) for a, b in sides], "steel", smooth=True, z=z)
    # post base: standoff, sleeve, and the legs cast into the concrete
    zb = g.z_post_bot
    hs = cn.mpb_sleeve_height_in
    base = [r3.box((0, 0, (g.z_pier_top + zb) / 2), (1, 0, 0), (0, 0, 1), (5.0, 5.0, zb - g.z_pier_top))]
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        size = (0.2, pw + 0.4, hs) if dx else (pw + 0.4, 0.2, hs)
        base.append(r3.box((dx * (pw / 2 + 0.1), dy * (pw / 2 + 0.1), zb + hs / 2), (1, 0, 0), (0, 0, 1), size))
    for dx in (-1, 1):
        base.append(r3.box((dx * 2.6, 0, g.z_pier_top - 5.0), (1, 0, 0), (0, 0, 1), (0.25, 4.0, 10.0)))
    add("BASE", "base", base, "steel")
    # the template frame: 2x4s staked over the hole, clear of the tube, holding the base by its flanges
    zf = zb + 0.75
    frame = [r3.box((0, sy * (pw / 2 + 0.2 + 1.75), zf + 1.0), (1, 0, 0), (0, 0, 1), (2 * r + 44, 3.5, 1.5)) for sy in (-1, 1)]
    frame += [r3.box((sx * (pw / 2 + 0.2 + 1.75), 0, zf + 2.5), (0, 1, 0), (0, 0, 1), (30, 3.5, 1.5)) for sx in (-1, 1)]
    stakes = [r3.box((sx * (r + 19), sy * (pw / 2 + 0.2 + 1.75 + 2.5), 2.0), (0, 0, 1), (1, 0, 0), (22, 1.5, 1.5)) for sx in (-1, 1) for sy in (-1, 1)]
    add("FRAME", "frame", frame + stakes, "temp")
    add("MAST", "mast", [r3.box((0, 0, zb + 24), (0, 0, 1), (0, 1, 0), (48, pw, pw))], "built")
    return parts


def solids(parts: dict[str, P], tones) -> list[r3.Solid]:
    """Pick and colour parts. `tones(part)` returns a palette name, or None to leave the part out."""
    out = []
    for part in parts.values():
        tone = tones(part)
        if tone is None:
            continue
        for sh in part.shapes:
            out.append(r3.Solid(part.id, sh, tone, part.smooth))
    return out
