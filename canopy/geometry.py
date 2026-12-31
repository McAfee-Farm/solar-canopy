"""Canopy geometry derived from the parameter file.

Module-local coordinates, inches: x east, y north, z up. x = 0 is the module
centreline, y = 0 is the south (low) end of the rafters, z = 0 is finished grade.
`u` is distance up the slope from the south end of the rafter, measured along the
rafter centreline; `t` is distance perpendicular to the roof plane (up).

One list of members feeds the CAD model, the cut list and the bill of materials,
so they cannot disagree.
"""

from __future__ import annotations

import itertools
import math
import tomllib
from dataclasses import asdict, dataclass, field

from .params import MM_PER_IN, ROOT, P, _wrap

# actual (dressed) sizes, inches: (thickness, depth)
SECTIONS = {
    "2x4": (1.5, 3.5),
    "4x4": (3.5, 3.5),
    "4x6": (3.5, 5.5),
    "4x8": (3.5, 7.25),
    "2x6": (1.5, 5.5),
    "2x8": (1.5, 7.25),
    "2x10": (1.5, 9.25),
    "2x12": (1.5, 11.25),
    "6x6": (5.5, 5.5),
    "8x8": (7.5, 7.5),
    "8x8 No.1": (7.5, 7.5),  # study only: the better grade of the same post
    "10x10": (9.5, 9.5),
    "steel pair of 2x1.5x3/16 tubes": (4.75, 2.0),  # study only: outline of the two tubes and the slot between them
}
STOCK_LENGTHS_FT = (8, 10, 12, 14, 16, 20)


@dataclass
class Member:
    """A straight piece of lumber. p0/p1 are centreline end points (module-local)."""

    id: str
    role: str
    section: str
    p0: tuple[float, float, float]
    p1: tuple[float, float, float]
    depth_dir: tuple[float, float, float]  # unit vector along the section depth
    note: str = ""
    b_in: float = field(init=False)
    d_in: float = field(init=False)
    length_in: float = field(init=False)

    def __post_init__(self):
        self.b_in, self.d_in = SECTIONS[self.section]
        self.length_in = math.dist(self.p0, self.p1)

    @property
    def stock_ft(self) -> int:
        for s in STOCK_LENGTHS_FT:
            if s * 12 >= self.length_in - 1e-6:
                return s
        raise ValueError(f"{self.id}: {self.length_in:.1f} in exceeds stock lengths")

    def as_dict(self):
        d = asdict(self)
        d["stock_ft"] = self.stock_ft
        return d


def build(p: P) -> P:
    """Return all derived geometry for one canopy module plus site placement."""
    g = P()
    th = math.radians(p.layout.tilt_deg)
    c, s, tn = math.cos(th), math.sin(th), math.tan(th)
    g.theta = th

    # ---- panel field -------------------------------------------------------
    g.panel_l = p.panel.length_mm / MM_PER_IN  # up the slope (portrait)
    g.panel_w = p.panel.width_mm / MM_PER_IN  # east-west
    g.panel_t = p.panel.thickness_mm / MM_PER_IN
    g.array_w = p.layout.cols * g.panel_w + (p.layout.cols - 1) * p.layout.col_gap_in
    g.slope_len = p.layout.rows * g.panel_l + (p.layout.rows - 1) * p.layout.row_gap_in
    g.area_ft2 = g.array_w * g.slope_len / 144
    g.plan_depth = g.slope_len * c

    f = p.frame
    pw = SECTIONS[f.post][0]
    rb, rd = SECTIONS[f.rafter]
    bb, bd = SECTIONS[f.beam]
    beam_w = bb * f.beam_plies
    kn, knd = SECTIONS[f.brace_ns]
    ke, ked = SECTIONS[f.brace_ew]
    sb, sbd = SECTIONS[f.seat_block]
    blk_w = sb * f.seat_block_plies
    assert abs(blk_w - beam_w) < 1e-6, "seat block must be as thick as the beam (the east-west brace laps both)"
    lr = f.rafter_length_in
    g.overhang_panel = (g.slope_len - lr) / 2  # panel edge beyond rafter end, along slope
    g.post_w, g.rafter_d, g.beam_d, g.beam_w = pw, rd, bd, beam_w
    D = f.brace_bolt_dia_in

    # ---- rafter line -------------------------------------------------------
    g.u_beam_s = f.beam_from_rafter_end_in
    g.u_beam_n = lr - f.beam_from_rafter_end_in
    g.y_beam_s, g.y_beam_n = g.u_beam_s * c, g.u_beam_n * c
    half_v = rd / 2 / c  # vertical half depth of the rafter
    seat = f.rafter_seat_in
    assert seat <= beam_w
    # Birdsmouth: a level seat on the south part of each beam top, with the plumb (heel) cut against the
    # south face of the beam. The rafter bottom line passes through the north end of the seat.
    g.z_beam_s_bot = f.clear_height_in
    g.z_beam_s_top = g.z_beam_s_bot + bd
    g.y_seat_s = (g.y_beam_s - beam_w / 2, g.y_beam_s - beam_w / 2 + seat)
    g.y_seat_n = (g.y_beam_n - beam_w / 2, g.y_beam_n - beam_w / 2 + seat)
    zc0 = g.z_beam_s_top + half_v - g.y_seat_s[1] * tn
    g.zc0 = zc0

    def zc(y):  # rafter centreline height
        return zc0 + y * tn

    g.z_beam_n_top = zc(g.y_seat_n[1]) - half_v
    g.z_beam_n_bot = g.z_beam_n_top - bd
    g.birdsmouth_plumb = seat * tn  # plumb depth of the heel cut
    g.birdsmouth_depth = seat * s  # notch depth measured square to the rafter
    g.span_rafter = g.u_beam_n - g.u_beam_s  # along slope, beam to beam

    def pt(x, u, t=0.0):
        """Point at slope distance u, perpendicular offset t from the rafter centreline."""
        return (x, u * c - t * s, zc0 + u * s + t * c)

    g.t_panel_bottom = rd / 2 + f.stack_rafter_to_panel_in
    g.t_rail_center = g.t_panel_bottom - p.rail.height_in / 2
    u_low, u_high = -g.overhang_panel, lr + g.overhang_panel
    g.z_low_edge = pt(0, u_low, g.t_panel_bottom)[2]
    g.z_high_edge = pt(0, u_high, g.t_panel_bottom + g.panel_t)[2]
    g.mean_roof_height = (g.z_low_edge + g.z_high_edge) / 2
    g.y_low_edge = pt(0, u_low, g.t_panel_bottom)[1]
    g.y_high_edge = pt(0, u_high, g.t_panel_bottom)[1]

    # ---- posts: un-notched, inside the beam lines ---------------------------
    nb = f.bays
    npost = nb + 1
    g.post_x = [(i - nb / 2) * f.bay_in for i in range(npost)]
    g.beam_ecc = 0.0 if f.get("beam_on_post_line", False) else beam_w / 2 + pw / 2  # beam centreline to post centreline
    g.y_post_s = g.y_beam_s + g.beam_ecc
    g.y_post_n = g.y_beam_n - g.beam_ecc
    g.post_spacing_ns = g.y_post_n - g.y_post_s
    g.z_pier_top = f.pier_projection_in
    g.z_post_bot = g.z_pier_top + f.post_base_standoff_in
    # post tops are cut on the slope, flush with the rafter top; length is to the long (north) point
    g.z_post_s_top = zc(g.y_post_s + pw / 2) + half_v
    g.z_post_n_top = zc(g.y_post_n + pw / 2) + half_v
    g.z_post_s_top_low = zc(g.y_post_s - pw / 2) + half_v
    g.z_post_n_top_low = zc(g.y_post_n - pw / 2) + half_v
    g.z_lane_clear = zc(g.y_post_s) - half_v  # rafter underside at the south posts

    # ---- rafters -----------------------------------------------------------
    off = pw / 2 + rb / 2  # bent rafters are screwed to the east and west faces of each post
    g.bent_rafter_offset = off
    bent_x = sorted(x + sgn * off for x in g.post_x for sgn in (-1, 1))
    field_x = []
    for a, b in zip(bent_x[1::2], bent_x[2::2]):  # gaps between neighbouring bents
        n = math.ceil((b - a) / 48.0)
        field_x += [a + (b - a) * k / n for k in range(1, n)]
    g.bent_rafter_x, g.field_rafter_x = bent_x, sorted(field_x)
    g.rafter_x = sorted(bent_x + field_x)
    spac = [b - a for a, b in zip(g.rafter_x, g.rafter_x[1:])]
    g.rafter_spacing_max = max(spac)
    g.rail_len = g.array_w + 3.0  # 1.5 in beyond the end clamps each side
    g.rail_cantilever = g.rail_len / 2 - g.rafter_x[-1]
    # tributary width of each rafter (rails are continuous, simple tributary split)
    edges = [-g.array_w / 2] + [(a + b) / 2 for a, b in zip(g.rafter_x, g.rafter_x[1:])] + [g.array_w / 2]
    g.rafter_trib = [b - a for a, b in itertools.pairwise(edges)]

    # ---- rails and panels ----------------------------------------------------
    e = p.layout.rail_from_panel_end_in
    g.rail_u, g.panels = [], []
    for r in range(p.layout.rows):
        u0 = u_low + r * (g.panel_l + p.layout.row_gap_in)
        g.rail_u += [u0 + e, u0 + g.panel_l - e]
        for col in range(p.layout.cols):
            x = -g.array_w / 2 + g.panel_w / 2 + col * (g.panel_w + p.layout.col_gap_in)
            g.panels.append(P(row=r, col=col, center=pt(x, u0 + g.panel_l / 2, g.t_panel_bottom + g.panel_t / 2)))
    g.rail_spacing_in_panel = g.panel_l - 2 * e
    g.rails = [P(u=u, p0=pt(-g.rail_len / 2, u, g.t_rail_center), p1=pt(g.rail_len / 2, u, g.t_rail_center)) for u in g.rail_u]
    g.lfoot_count = len(g.rail_u) * len(g.rafter_x)

    # ---- members and bolts ---------------------------------------------------
    n_roof = (0.0, -s, c)
    up = (0.0, 0.0, 1.0)
    m: list[Member] = []
    bolts: list[P] = []

    def bolt(use, axis, pos, plies, post=None, dia=D):
        """One through-bolt. axis: 'x' runs east-west, 'y' runs north-south. pos is on the bolt axis.
        plies: thickness of each piece it passes through, in order."""
        bolts.append(P(use=use, axis=axis, pos=tuple(pos), grip=sum(plies), plies=tuple(plies), post=post, dia=dia))

    lines = (("S", g.y_post_s, g.y_beam_s, g.z_beam_s_top, -1), ("N", g.y_post_n, g.y_beam_n, g.z_beam_n_top, 1))
    for i, x in enumerate(g.post_x):
        m.append(Member(f"PS{i + 1}", "post_south", f.post, (x, g.y_post_s, g.z_post_bot), (x, g.y_post_s, g.z_post_s_top), (0, 1, 0)))
        m.append(Member(f"PN{i + 1}", "post_north", f.post, (x, g.y_post_n, g.z_post_bot), (x, g.y_post_n, g.z_post_n_top), (0, 1, 0)))

    # beams: simple spans butted over the interior posts, each ply a separate piece, on the outer post face
    ext = pw  # beam runs one post width beyond the end post centreline
    g.beam_end_ext = ext
    breaks = [g.post_x[0] - ext] + g.post_x[1:-1] + [g.post_x[-1] + ext]
    g.beam_breaks = breaks
    g.seat_block = P(width=sbd, thick=blk_w)
    for line, yp, yb, zt, sgn in lines:
        for j, (xa, xb) in enumerate(itertools.pairwise(breaks)):
            for ply in range(f.beam_plies):
                y = yb - beam_w / 2 + bb * (ply + 0.5)
                m.append(Member(f"B{line}{j + 1}{'abc'[ply]}", "beam", f.beam, (xa, y, zt - bd / 2), (xb, y, zt - bd / 2), up))
        zbot = zt - bd
        # packing blocks on the post face: a seat block under the beam and a foot block behind the east-west
        # brace foot; one piece where they would touch
        drop_ew = f.brace_ew_drop_south_in if line == "S" else f.brace_ew_drop_north_in
        zwp = zt - bd / 2 - drop_ew
        blocks = [("seat", zbot - f.seat_block_length_in, zbot), ("foot", zwp - f.foot_block_half_in, zwp + f.foot_block_half_in)]
        if blocks[1][2] > blocks[0][1] - 6.0:
            blocks = [("seat", blocks[1][1], zbot)]
        g.seat_block[line] = P(blocks=blocks, bolts_z=[zbot - dz for dz in f.seat_block_bolts_in])
        for i, x in enumerate(g.post_x):
            for kind, z0, z1 in blocks:
                for ply in range(f.seat_block_plies):
                    y = yb - beam_w / 2 + sb * (ply + 0.5)
                    m.append(Member(f"{'SB' if kind == 'seat' else 'FB'}{line}{i + 1}{'abc'[ply]}", "seat_block" if kind == "seat" else "foot_block",
                                    f.seat_block, (x, y, z0), (x, y, z1), (1, 0, 0)))
            for dz in f.seat_block_bolts_in:
                bolt("Seat block to post", "y", (x, yp, zbot - dz), (blk_w, pw), post=f"P{line}{i + 1}")
            # beam ends to the post: one vertical row per beam end
            interior = 0 < i < nb
            for dx in ((-pw / 4, pw / 4) if interior else (0.0,)):
                for k in range(f.beam_bolts_per_end):
                    dz = (k - (f.beam_bolts_per_end - 1) / 2) * f.beam_bolt_spacing_in
                    bolt("Beam to post", "y", (x + dx, yp, zt - bd / 2 + dz), (beam_w, pw), post=f"P{line}{i + 1}", dia=f.beam_bolt_dia_in)
    g.beam_bolt_end_dist_interior = pw / 4
    g.beam_splices = 2 * (npost - 2)  # butt joints over interior posts, both beam lines: one strap each
    # screws that tie the three plies together at each beam end of a butt joint (strap on the outer ply, bolts at the inner ply)
    ply_screws: list[P] = []
    for line, _yp, yb, zt, sgn in lines:
        for x in g.post_x[1:-1]:
            for side in (-1, 1):
                for face, xs in (("outer", f.beam_end_ply_screws_outer_x_in), ("inner", f.beam_end_ply_screws_inner_x_in)):
                    yf = yb + sgn * beam_w / 2 * (1 if face == "outer" else -1)
                    for dx in xs:
                        for dz in (-f.beam_end_ply_screw_z_in, f.beam_end_ply_screw_z_in):
                            ply_screws.append(P(use="Beam plies at a butt joint", line=line, joint_x=x, side="W" if side < 0 else "E", face=face,
                                                dx=dx, dz=dz, pos=(x + side * dx, yf, zt - bd / 2 + dz), length=f.rafter_post_screw_length_in))
    g.ply_screws = ply_screws
    g.ply_screws_per_interface = 2 * len(f.beam_end_ply_screws_outer_x_in)
    assert len(f.beam_end_ply_screws_inner_x_in) == len(f.beam_end_ply_screws_outer_x_in)

    for i, x in enumerate(g.rafter_x):
        role = "rafter_bent" if x in bent_x else "rafter_field"
        m.append(Member(f"R{i + 1:02d}", role, f.rafter, pt(x, 0), pt(x, lr), n_roof))

    # bent rafters to the post: structural screws driven through each rafter into the post face, in plumb lines.
    # Each line starts the same distance below the rafter top edge (which is also the sloping post top), so the
    # pattern follows the roof slope. Every screw is at least one full spacing from every other, in any direction:
    # that satisfies the code report's spacing in the post (grain plumb) and in the rafter (grain on the slope) alike.
    cols, ncols, ssp = f.rafter_post_screw_columns_in, f.rafter_post_screws_per_column, f.rafter_post_screw_spacing_in
    rp_lines = []
    for dy_, n_ in zip(cols, ncols, strict=True):
        depths = [f.rafter_post_screw_top_in + k * ssp for k in range(n_)]  # plumb below the rafter top edge on that line
        rp_lines.append(P(y=dy_, depths=depths, z=[half_v + dy_ * tn - q for q in depths]))
    rp_offs = [(ln_.y, z_) for ln_ in rp_lines for z_ in ln_.z]  # (north, up) from the working point
    perp = [-s * dy_ + c * dz_ for dy_, dz_ in rp_offs]  # square to the rafter, from its centreline (+ toward the top edge)
    cy_, cz_ = sum(q[0] for q in rp_offs) / len(rp_offs), sum(q[1] for q in rp_offs) / len(rp_offs)
    g.rafter_post = P(n=len(rp_offs), columns=list(cols), lines=rp_lines, spacing=ssp, offsets=rp_offs, top=f.rafter_post_screw_top_in,
                      end_dist_post=min(q for ln_ in rp_lines for q in ln_.depths), edge_dist_post=pw / 2 - max(abs(q) for q in cols),
                      # end distance of the top screw measured square to the sloping cut, and at the low edge of the post
                      end_dist_post_square=f.rafter_post_screw_top_in * c,
                      end_dist_post_low_edge=f.rafter_post_screw_top_in - (pw / 2 + min(cols)) * tn,
                      de_post=pw / 2 + max(abs(q) for q in cols),
                      min_pair=min(math.dist(a_, b_) for a_, b_ in itertools.combinations(rp_offs, 2)),
                      edge_dist_rafter=rd / 2 - max(abs(q) for q in perp),
                      # NDS 3.4.3.3 in the rafter: loaded edge to the farthest screw, for a force toward the top edge and toward the bottom edge
                      de_rafter_up=rd / 2 - min(perp), de_rafter_down=rd / 2 + max(perp),
                      polar=sum((a_ - cy_) ** 2 + (b_ - cz_) ** 2 for a_, b_ in rp_offs),  # in2, about the centroid of the group
                      r_max=max(math.hypot(a_ - cy_, b_ - cz_) for a_, b_ in rp_offs), centroid=(cy_, cz_),
                      # nearest screw to the inside corner of the birdsmouth (plumb cut meets level seat), each post line
                      birdsmouth_dist={ln_: min(math.hypot(yp_ + a_ - ys_[0], zc(yp_) + b_ - zt_) for a_, b_ in rp_offs)
                                       for ln_, yp_, ys_, zt_ in (("S", g.y_post_s, g.y_seat_s, g.z_beam_s_top), ("N", g.y_post_n, g.y_seat_n, g.z_beam_n_top))},
                      penetration=f.rafter_post_screw_length_in - rb)
    screws: list[P] = []
    for line, yp, _yb, _zt, _sgn in lines:
        for i, x in enumerate(g.post_x):
            for sx in (-1, 1):  # the rafter on the west face and the one on the east face
                for dy_, dz_ in rp_offs:
                    screws.append(P(use="Bent rafter to post", post=f"P{line}{i + 1}", side="W" if sx < 0 else "E",
                                    pos=(x + sx * (pw / 2 + rb), yp + dy_, zc(yp) + dz_), length=f.rafter_post_screw_length_in))
    g.screws = screws

    # north-south knee braces: a pair at every post, on the east and west post faces. The top end is
    # dapped (half-lapped) by the rafter thickness to pass outside the bent rafter, and trimmed flush
    # with the rafter top edge.
    g.brace_ns = P()
    sp = f.bolt_spacing_in
    for line, yp, drop, run, sgn, n_top in (("S", g.y_post_s, f.brace_ns_drop_south_in, f.brace_ns_run_south_in, 1, f.brace_top_bolts_south),
                                            ("N", g.y_post_n, f.brace_ns_drop_north_in, f.brace_ns_run_north_in, -1, f.brace_top_bolts_north)):
        a = (yp, zc(yp) - drop)
        b = (yp + sgn * run, zc(yp + sgn * run))
        ln = math.dist(a, b)
        dy, dz = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
        ang = math.degrees(math.atan2(abs(dz), abs(dy)))  # from horizontal
        ang_r = abs(ang - sgn * p.layout.tilt_deg)  # brace axis to rafter axis
        sr = math.sin(math.radians(ang_r))
        lap_top = rd / 2 / sr  # brace centreline, working point to the rafter top edge
        # top bolts: south brace crosses the rafter at a flat angle, row along the brace; north brace
        # crosses steeply, row along the rafter
        along_brace = line == "S"
        offs = [(k - (n_top - 1) / 2) * sp for k in range(n_top)]
        if along_brace:
            top_pts = [(b[0] + dy * o, b[1] + dz * o) for o in offs]
            end_top = lap_top - max(offs)
            edge_top = knd / 2
            edge_rafter = rd / 2 - max(offs) * sr
        else:
            top_pts = [(b[0] + c * o, b[1] + s * o) for o in offs]
            cr = math.cos(math.radians(ang_r))
            end_top = lap_top - max(offs) * cr - max(offs) * sr / math.tan(math.radians(ang_r))
            edge_top = knd / 2 - max(offs) * sr
            edge_rafter = rd / 2
        foot = f.brace_ns_foot_lap_in
        nbp = f.brace_bolts_per_end
        post_offs = [(k - (nbp - 1) / 2) * sp for k in range(nbp)]  # vertical row on the post centreline
        # Cutting pattern in the brace's own axes: sigma along the brace from the foot end, w across it
        # (+w is the edge that faces up). The rafter's bottom edge gives the dap shoulder, its top edge the trim.
        t_ax, n_r, r_ax = (dy, dz), (-s, c), (c, s)
        d_ax = (-dz, dy) if dy > 0 else (dz, -dy)  # across the brace, toward the edge that faces up
        tn_, dn_ = t_ax[0] * n_r[0] + t_ax[1] * n_r[1], d_ax[0] * n_r[0] + d_ax[1] * n_r[1]

        def cut(off, w_, origin=foot + ln, dn_=dn_, tn_=tn_):
            # where the line at perpendicular offset `off` from the rafter centreline crosses the brace at w_
            return origin + (off - w_ * dn_) / tn_

        hw = knd / 2
        shoulder = (cut(-rd / 2, -hw), cut(-rd / 2, hw))
        trim = (cut(rd / 2, -hw), cut(rd / 2, hw))
        overall = max(trim)
        top_local = [(foot + ln + o, 0.0) for o in offs] if along_brace else \
            [(foot + ln + o * (r_ax[0] * t_ax[0] + r_ax[1] * t_ax[1]), o * (r_ax[0] * d_ax[0] + r_ax[1] * d_ax[1])) for o in offs]
        foot_local = [(foot + o * dz, o * d_ax[1]) for o in post_offs]
        lap_pts = [(b[0] + dy * (q - foot - ln) + d_ax[0] * w_, b[1] + dz * (q - foot - ln) + d_ax[1] * w_)
                   for q, w_ in ((shoulder[0], -hw), (shoulder[1], hw), (trim[0], -hw), (trim[1], hw))]

        def u_of(q):  # distance along the rafter from its low end to the point (y, z), measured parallel to the slope
            return q[0] * c + (q[1] - zc(0.0)) * s
        g.brace_ns[line] = P(a=a, b=b, length=ln, angle_deg=ang, z_post=a[1], lap_bot=foot, lap_top=lap_top, run=run, drop=drop,
                             u_top=b[0] / c, angle_to_post=90 - ang, angle_to_rafter=ang_r, n_top=n_top, top_along_brace=along_brace,
                             end_dist_top=end_top, edge_dist_top=edge_top, edge_dist_rafter=edge_rafter,
                             end_dist_foot=foot - max(post_offs) * abs(dz), edge_dist_foot=knd / 2 - max(post_offs) * abs(dy),
                             de_rafter=rd - edge_rafter,  # NDS 3.4.3.3: loaded edge of the rafter to the farthest bolt
                             rafter_end_dist=min(min(u_of(q) for q in top_pts), lr - max(u_of(q) for q in top_pts)),
                             post_top_dist=zc(yp) + half_v - (a[1] + max(post_offs)),
                             top_bolt_u=[u_of(q) for q in top_pts], lap_u=(min(u_of(q) for q in lap_pts), max(u_of(q) for q in lap_pts)),
                             pattern=P(overall=overall, shoulder=shoulder, trim=trim, top_bolts=top_local, foot_bolts=foot_local, width=knd,
                                       dap=rb, leaf=kn - rb, thick=kn))
        for i, x in enumerate(g.post_x):
            for o in post_offs:
                bolt(f"N-S brace pair to {'south' if line == 'S' else 'north'} post", "x", (x, a[0], a[1] + o), (kn, pw, kn), post=f"P{line}{i + 1}")
            for side, sx in (("W", -1), ("E", 1)):
                xb = x + sx * (pw / 2 + kn / 2)
                p0 = (xb, a[0] - dy * foot, a[1] - dz * foot)
                p1 = (xb, b[0] + dy * (overall - foot - ln), b[1] + dz * (overall - foot - ln))
                m.append(Member(f"KN{line}{i + 1}{side}", "brace_ns", f.brace_ns, p0, p1, (0, -dz, dy)))
                for q in top_pts:
                    bolt(f"N-S brace to rafter, {'south' if line == 'S' else 'north'}", "x", (x + sx * (pw / 2 + kn / 2), q[0], q[1]), (rb, kn - rb), post=None)  # head on the rafter, nut on the brace leaf

    # east-west knee braces: one per post, leaning toward the middle of the canopy, on the outer face
    # of the seat block (bottom) and of the beam (top)
    lap = f.brace_ew_lap_in
    g.brace_ew = P(angle_deg=45.0, lap=lap, dirs=[1 if i < npost / 2 else -1 for i in range(npost)])
    r2 = math.sqrt(0.5)
    ew_offs = [(k - (f.brace_bolts_per_end - 1) / 2) * sp for k in range(f.brace_bolts_per_end)]
    g.brace_ew.end_dist = lap - max(ew_offs) * r2  # foot: vertical row on the post
    g.brace_ew.end_dist_top = lap - max(ew_offs) / r2  # top: row along the brace
    g.brace_ew.top_spacing = sp / r2
    g.brace_ew.beam_edge_dist = bd / 2 - max(ew_offs)
    g.brace_ew.de_beam = bd / 2 + max(ew_offs)  # NDS 3.4.3.3: loaded edge of the beam to the farther bolt
    g.brace_ew.foot_block_end_dist = f.foot_block_half_in - max(abs(o) for o in f.foot_block_bolts_in)
    g.brace_ew.face_offset = pw / 2 + blk_w  # post centreline to the face the brace bears on
    g.brace_ew.edge_dist = ked / 2 - max(ew_offs) * r2
    for line, yp, yb, zt, sgn in lines:
        drop = f.brace_ew_drop_south_in if line == "S" else f.brace_ew_drop_north_in
        ybr = yb + sgn * (beam_w / 2 + ke / 2)
        zb = zt - bd / 2
        zwp = zb - drop
        g.brace_ew[line] = P(z_post=zwp, z_beam=zb, y=ybr, drop=drop, length=drop * math.sqrt(2))
        for i, x in enumerate(g.post_x):
            sx = g.brace_ew.dirs[i]
            p0 = (x - sx * lap * r2, ybr, zwp - lap * r2)
            p1 = (x + sx * (drop + lap * r2), ybr, zb + lap * r2)
            m.append(Member(f"KE{line}{i + 1}", "brace_ew", f.brace_ew, p0, p1, (-sx * r2, 0, r2)))
            for o in ew_offs:  # vertical row on the post centreline, through brace, packing block and post
                bolt("E-W brace and block to post", "y", (x, yp, zwp + o), (ke, blk_w, pw), post=f"P{line}{i + 1}")
            for o in f.foot_block_bolts_in:  # the block's own bolts, in the same row, above and below the brace
                bolt("Foot block to post", "y", (x, yp, zwp + o), (blk_w, pw), post=f"P{line}{i + 1}")
            for o in ew_offs:  # row along the brace, centred on the beam mid-depth: one bolt above it and one below
                bolt("E-W brace to beam", "y", (x + sx * (drop + o), yb, zb + o), (ke, beam_w))
    assert 2 * max(f.brace_ew_drop_south_in, f.brace_ew_drop_north_in) + 2 * lap <= f.bay_in, "east-west braces meet in the middle bay"

    # blocking between rafters: plumb blocks standing on each beam (rafter thrust and end restraint), and
    # mid-span lines square to the roof (brace the rafter bottom edge against buckling in uplift)
    k = 0
    sk = SECTIONS[f.seat_blocking]
    g.seat_blocking_y = {}
    for line, _yp, yb, zt, _sgn in lines:
        yblk = yb - beam_w / 2 + seat + sk[0] / 2 if seat + sk[0] <= beam_w else yb
        g.seat_blocking_y[line] = yblk
        for a, b in zip(g.rafter_x, g.rafter_x[1:]):
            if b - a < 12:  # the pair at a post
                continue
            k += 1
            zmid = zt + sk[1] / 2
            m.append(Member(f"BS{k:02d}", "blocking_seat", f.seat_blocking, (a + rb / 2, yblk, zmid), (b - rb / 2, yblk, zmid), up))
    g.blocking_u = list(f.rafter_blocking_u_in)
    stops = [g.u_beam_s, *g.blocking_u, g.u_beam_n]
    g.rafter_lu = max(b - a for a, b in itertools.pairwise(stops))
    k = 0
    for ub in g.blocking_u:
        for a, b in zip(g.rafter_x, g.rafter_x[1:]):
            if b - a < 12:
                continue
            k += 1
            m.append(Member(f"BK{k:02d}", "blocking", f.rafter, pt(a + rb / 2, ub), pt(b - rb / 2, ub), n_roof))
    g.members = m
    g.bolts = bolts

    # ---- piers ---------------------------------------------------------------
    fd = p.foundation
    g.piers = [P(id=f"P{ln}{i + 1}", x=x, y=y, z_top=g.z_pier_top, z_bot=-fd.pier_depth_in, dia=fd.pier_dia_in)
               for i, x in enumerate(g.post_x) for ln, y in (("S", g.y_post_s), ("N", g.y_post_n))]
    g.pier_volume_ft3 = math.pi * (fd.pier_dia_in / 2) ** 2 * (fd.pier_depth_in + g.z_pier_top) / 1728

    # ---- site placement: module origins in site coordinates (x east) -----------
    pitch = g.array_w + p.layout.module_gap_ft * 12
    n = p.layout.modules
    g.module_x = [(k - (n - 1) / 2) * pitch for k in range(n)]
    g.site_length = n * g.array_w + (n - 1) * p.layout.module_gap_ft * 12
    g.pt = pt
    g.zc = zc
    if f.get("beam_on_post_line", False):
        _centred(p, g)
    return g


def open_steel() -> P:
    """Steel parts of the study's open frame (design/open_frame.toml)."""
    with open(ROOT / "design" / "open_frame.toml", "rb") as fh:
        doc = _wrap(tomllib.load(fh))
    doc.part = [_wrap(q) for q in doc.part]
    return doc


def _ns_cut(p: P, g: P, ln: str, st: P) -> P:
    """Where the timber of a north-south brace starts and stops, and where its bolts go (in, along the brace).

    Foot distances run from the point where the brace's centreline meets the post's face, head distances from the point
    where it meets the rafter's centreline. The timber is cut square. At the foot its nearest corner clears the bolt heads
    on the bracket; at the head the bolts are far enough down the brace for their nuts to miss the rafter's lower edge."""
    q, b = st.ns_brace, SECTIONS[p.frame.brace_ns][1]
    d, bg = st.steel.bolt_dia_in, g.brace_ns[ln]
    a, ar = math.radians(bg.angle_deg), math.radians(bg.angle_to_rafter)
    end = 7 * d  # NDS 12.5.1: full value of softwood pulling along the grain
    start = (q.back_plate_t_in + q.head_room_in + b / 2 * math.sin(a)) / math.cos(a)
    foot = [start + end + k * q.brace_bolt_spacing_in for k in range(q.bolts_in_brace)]
    first = (g.rafter_d / 2 + q.nut_room_in) / math.sin(ar)
    head = [first + k * q.brace_bolt_spacing_in for k in range(q.bolts_in_brace)]
    stop = first - end
    face_to_rafter = bg.length - g.post_w / 2 / math.cos(a)
    return P(start=start, foot_bolts=foot, stop=stop, head_bolts=head, end_dist=end, timber=face_to_rafter - start - stop, face_to_rafter=face_to_rafter,
             between=face_to_rafter - foot[-1] - head[-1], corner_to_rafter_line=stop * math.sin(ar) - b / 2 * math.cos(ar))


def _centred(p: P, g: P) -> None:
    """Study only: beams, braces and posts in one plane per line, in place of the filed members beside the posts.

    Beams hang between the faces of the posts, the bent rafters stand on both sides of the post head's sleeve (more plies if
    asked for), one north-south brace as wide as the post runs between them in line with the post, and pairs of steel tubes rise from
    the posts to the underside of the beams in the same plane, one at an end post and two at an interior one. The other steel
    parts of design/open_frame.toml are not solids here. The filed bolts, blocks and straps go."""
    f, st = p.frame, open_steel()
    pw, rb, bd = g.post_w, SECTIONS[f.rafter][0], g.beam_d
    assert SECTIONS[f.brace_ns][0] == pw, "the north-south brace has to be as wide as the post: the plates on it are flush with the sleeve"
    keep = [q for q in g.members if q.role not in ("beam", "seat_block", "foot_block", "brace_ns", "brace_ew", "rafter_bent")]
    out = []
    slope_n = (0.0, -math.sin(g.theta), math.cos(g.theta))
    plies = p.get("model", {}).get("bent_rafter_plies", 2)
    assert plies % 2 == 0
    g.rafter_standoff = st.head.plate_t_in  # the sleeve is between the post and the rafters
    for i, x in enumerate(g.post_x):
        for sx, side in ((-1, "W"), (1, "E")):
            for k in range(plies // 2):
                xr = x + sx * (pw / 2 + g.rafter_standoff + rb * (k + 0.5))
                out.append(Member(f"RB{i + 1}{side}{k + 1}", "rafter_bent", f.rafter, g.pt(xr, 0), g.pt(xr, f.rafter_length_in), slope_n))
    gap = st.hanger.beam_set_back_in  # room for the hanger's bolt heads between beam end and post
    g.beam_breaks = list(g.post_x)
    g.beam_end_ext = pw / 2
    g.ns_cut = P()
    for ln, yp, zt, sgn in (("S", g.y_post_s, g.z_beam_s_top, 1), ("N", g.y_post_n, g.z_beam_n_top, -1)):
        zm = zt - bd / 2
        for j, (xa, xb) in enumerate(itertools.pairwise(g.post_x)):
            for ply in range(f.beam_plies):
                y = yp - g.beam_w / 2 + SECTIONS[f.beam][0] * (ply + 0.5)
                out.append(Member(f"B{ln}{j + 1}{'abc'[ply]}", "beam", f.beam, (xa + pw / 2 + gap, y, zm), (xb - pw / 2 - gap, y, zm), (0, 0, 1)))
        kn, ke = g.brace_ns[ln], g.brace_ew[ln]
        cut = g.ns_cut[ln] = _ns_cut(p, g, ln, st)
        for i, x in enumerate(g.post_x):
            (ya, za), (yb, zb) = kn.a, kn.b  # working points on the centrelines of post and rafter
            uy, uz = (yb - ya) / kn.length, (zb - za) / kn.length
            s0, s1 = kn.length - cut.face_to_rafter + cut.start, kn.length - cut.stop
            out.append(Member(f"KN{ln}{i + 1}", "brace_ns", f.brace_ns, (x, ya + s0 * uy, za + s0 * uz), (x, ya + s1 * uy, za + s1 * uz), (0, -sgn * uz, abs(uy))))
            for d in (-1, 1):
                if 0 <= i + d < len(g.post_x):
                    r2 = math.sqrt(0.5)
                    out.append(Member(f"KE{ln}{i + 1}{'W' if d < 0 else 'E'}", "brace_ew", f.brace_ew, (x + d * pw / 2, yp, ke.z_post + pw / 2),
                                      (x + d * (ke.drop - bd / 2), yp, ke.z_beam - bd / 2), (-d * r2, 0, r2)))
    g.members = keep + out
    g.bolts, g.screws, g.ply_screws, g.beam_splices = [], [], [], 0


def summary(p: P, g: P) -> dict:
    """Headline dimensions, in feet, for reports and tests."""
    ft = lambda v: round(v / 12, 2)
    return {
        "panels_per_module": p.layout.rows * p.layout.cols,
        "array_width_ft": ft(g.array_w),
        "array_slope_length_ft": ft(g.slope_len),
        "array_plan_depth_ft": ft(g.plan_depth),
        "array_area_ft2": round(g.area_ft2, 1),
        "low_edge_height_ft": ft(g.z_low_edge),
        "high_edge_height_ft": ft(g.z_high_edge),
        "mean_roof_height_ft": ft(g.mean_roof_height),
        "clear_under_south_beam_ft": ft(g.z_beam_s_bot),
        "clear_under_north_beam_ft": ft(g.z_beam_n_bot),
        "clear_in_lane_at_south_posts_ft": ft(g.z_lane_clear),
        "post_spacing_ew_ft": ft(p.frame.bay_in),
        "post_spacing_ns_ft": ft(g.post_spacing_ns),
        "lane_clear_width_ft": ft(g.post_spacing_ns - g.post_w),
        "post_south_length_ft": ft(g.z_post_s_top - g.z_post_bot),
        "post_north_length_ft": ft(g.z_post_n_top - g.z_post_bot),
        "rafter_count": len(g.rafter_x),
        "rafter_spacing_max_in": round(g.rafter_spacing_max, 2),
        "rail_cantilever_in": round(g.rail_cantilever, 2),
        "site_length_ft": ft(g.site_length),
    }
