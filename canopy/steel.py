"""The current plan: two canopies on steel posts that stand in concrete, timber roof, no diagonals.

    python -m canopy.steel        # about a minute; writes docs/plan/

Inputs: design/steel_canopy.toml, with loads, soil, panel, rail and lumber values from params.toml and materials.toml.
This module: geometry, frame model, checks, quantities. Pictures and documents: steel_doc.py. Not a stamped design.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import csv
import itertools
import math
import tomllib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from Pynite import FEModel3D

from . import foundation, loads, params, timber
from .geometry import SECTIONS
from .params import MM_PER_IN, ROOT, P, _wrap

OUT = ROOT / "docs" / "plan"
E_ST, G_ST = 29e6, 11.2e6
RIGID = 1e9
# name, then what differs from the design
CASES = [
    ("design", {}),
    ("no part shelters another from the wind", {"shelter": 1.0}),
    ("wind from two sides at once, three quarters of each", {"both_ways": True}),
    ("wind 107 mph", {"mph": 107}),
    ("frame as if the beams could not rock in their saddles", {"stuck": True}),
    ("piers turn in soft soil", {"soft": True}),
    ("one middle north footing holds nothing against turning", {"hinge": "PN1"}),
    ("one end south footing holds nothing against turning", {"hinge": "PS0"}),
]


def inputs(**over) -> tuple[P, P]:
    with (ROOT / "design" / "steel_canopy.toml").open("rb") as f:
        c = _wrap(tomllib.load(f))
    p = params.load(**{"layout.tilt_deg": c.layout.tilt_deg, "foundation.pier_dia_in": c.pier.dia_in, "foundation.pier_depth_in": c.pier.depth_in,
                       "foundation.form_tube_length_in": 0.0, "frame.bays": len(c.layout.posts_x) - 1, **over})
    return p, c


def geometry(p: P, c: P) -> P:
    """One canopy. `u` runs up the slope along the sloped beams from their low end; a point is given by u and by `h`, its height square to the slope above the beams' centreline."""
    q, th = c.layout, math.radians(c.layout.tilt_deg)
    cs, sn = math.cos(th), math.sin(th)
    (bt, bd), (ct, cd) = SECTIONS[q.beam], SECTIONS[q.crossbeam]
    pw, ph, pt = (v / MM_PER_IN for v in (p.panel.width_mm, p.panel.length_mm, p.panel.thickness_mm))
    g = P(theta=th, cs=cs, sn=sn, beam_w=q.beam_plies * bt, beam_d=bd, cross_w=ct, cross_d=cd, length=q.beam_length_in, post_x=list(q.posts_x), panel_t=pt, panel_w=pw, panel_h=ph)
    g.array_w = p.layout.cols * pw + (p.layout.cols - 1) * p.layout.col_gap_in
    g.slope_len = p.layout.rows * ph + (p.layout.rows - 1) * p.layout.row_gap_in
    g.overhang = (g.slope_len - g.length) / 2
    g.area_ft2 = g.array_w * g.slope_len / 144
    z0 = q.clear_height_in + bd / 2 * cs  # the lowest corner of the timber is the low end of the beams
    g.pt = lambda u, h: (u * cs - h * sn, z0 + u * sn + h * cs)  # (y, z)
    g.post_u = {"S": q.post_from_beam_end_in, "N": g.length - q.post_from_beam_end_in}
    g.seat = {k: g.pt(u, -bd / 2) for k, u in g.post_u.items()}
    e = p.layout.rail_from_panel_end_in
    g.cross_u = [-g.overhang + r * (ph + p.layout.row_gap_in) + v for r in range(p.layout.rows) for v in (e, ph - e)]  # under the rails
    g.cross_h = (bd + cd) / 2
    g.cross_half = g.array_w / 2
    g.panel_h0 = bd / 2 + cd + p.frame.stack_rafter_to_panel_in
    g.z_pier_top = c.pier.projection_in
    g.post_top = {k: v[1] - c.saddle.seat_plate_in / cs for k, v in g.seat.items()}
    g.foot = -c.pier.depth_in + c.post.bottom_cover_in
    g.post_len = {k: v + c.post.side_in / 2 * sn / cs - g.foot for k, v in g.post_top.items()}  # to the long side of the sloping cut
    g.plan_depth = g.slope_len * cs
    g.panel_low, g.panel_high = (g.pt(u, g.panel_h0 + pt)[1] for u in (-g.overhang, g.length + g.overhang))
    g.mean_roof_height = (g.panel_low + g.panel_high) / 2
    g.rail_len = g.array_w + 2 * q.rail_past_panels_in
    g.foot_x = [-g.cross_half + 9 + i * (g.array_w - 18) / (q.feet_per_rail - 1) for i in range(q.feet_per_rail)]
    return g


def model(p: P, c: P, g: P, spring: float = RIGID, hinge: str = "") -> tuple[FEModel3D, P]:
    m = FEModel3D()
    rho = timber.materials().general.density_pcf / 1728
    for sec in (c.layout.beam, c.layout.crossbeam):
        v = timber.adjusted(sec, 1.0)
        m.add_material(sec, v.e, v.e / 16, 0.3, rho)
    m.add_material("steel", E_ST, G_ST, 0.3, 490 / 1728)
    m.add_material("none", E_ST, G_ST, 0.3, 0.0)
    po, s3, s1 = c.post, timber.section(c.layout.beam, c.layout.beam_plies), timber.section(c.layout.crossbeam, 1)
    m.add_section("post", po.area_in2, po.i_in4, po.i_in4, po.j_in4)
    m.add_section("beam", s3.a, s3.iy, s3.ix, s3.j)
    m.add_section("cross", s1.a, s1.iy, s1.ix, s1.j)
    m.add_section("stiff", 20.0, 100.0, 100.0, 100.0)

    def node(n, x, yz):
        if n not in m.nodes:
            m.add_node(n, x, yz[1], -yz[0])
        return n

    meta = P(posts=[], beams=[], cross=[], joints=[], bases=[])
    n = len(g.post_x)
    for i, x in enumerate(g.post_x):
        for ln in "SN":
            y, z = g.seat[ln]
            a, t = node(f"F{ln}{i}", x, (y, g.z_pier_top)), node(f"T{ln}{i}", x, (y, z))
            b = node(f"G{i}{ln}", x, g.pt(g.post_u[ln], 0))
            m.add_member(f"P{ln}{i}", a, t, "steel", "post")
            m.add_member(f"K{ln}{i}", t, b, "none", "stiff")
            m.def_support(a, True, True, True, False, True, False)
            k = 1.0 if hinge == f"P{ln}{i}" else spring
            m.def_support_spring(a, "RX", k)
            m.def_support_spring(a, "RZ", k)
            meta.posts.append(P(name=f"P{ln}{i}", line=ln, i=i, base=a, top=t, link=f"K{ln}{i}"))
            meta.bases.append(a)
        for j, u in enumerate(g.cross_u):
            node(f"G{i}c{j}", x, g.pt(u, 0))
            node(f"C{i}c{j}", x, g.pt(u, g.cross_h))
        m.add_member(f"BM{i}", node(f"G{i}a", x, g.pt(0, 0)), node(f"G{i}b", x, g.pt(g.length, 0)), c.layout.beam, "beam")
        meta.beams.append(P(name=f"BM{i}", i=i, x=x))
        for j in range(len(g.cross_u)):
            m.add_member(f"J{i}_{j}", f"G{i}c{j}", f"C{i}c{j}", "none", "stiff")
            meta.joints.append(P(name=f"J{i}_{j}", i=i, j=j, middle=0 < i < n - 1))
    for j, u in enumerate(g.cross_u):  # two pieces a line, butted on the middle beam
        w, e = node(f"C{j}w", -g.cross_half, g.pt(u, g.cross_h)), node(f"C{j}e", g.cross_half, g.pt(u, g.cross_h))
        for side, a, b in (("W", w, f"C1c{j}"), ("E", f"C1c{j}", e)):
            m.add_member(f"X{j}{side}", a, b, c.layout.crossbeam, "cross", rotation=0)
            meta.cross.append(P(name=f"X{j}{side}", j=j, side=side))
    return m, meta


def set_axes(m: FEModel3D, meta: P, g: P, stuck: bool = False) -> None:
    """Turn the crossbeams to the slope, and release: the beams rock on their saddles (about the east-west axis: the play in the bolt holes is far more than they turn),
    the crossbeams bend freely over the beams and are hinged where they butt. Axes are read from the members, so a change in the library cannot swap them unseen."""
    ew, normal, slope = np.array([1.0, 0, 0]), np.array([0, g.cs, g.sn]), np.array([0, g.sn, -g.cs])  # model axes: east, up, south

    def axis(name, want):
        t = np.asarray(m.members[name].T(), float)[:3, :3]
        ay, az = abs(t[1] @ want), abs(t[2] @ want)
        assert max(ay, az) > 0.999, (name, ay, az)
        return 4 if ay > az else 5

    for q in meta.cross:
        mem = m.members[q.name]
        for rot in (math.degrees(g.theta), -math.degrees(g.theta)):
            mem.rotation = rot
            if abs(np.asarray(mem.T(), float)[1, :3] @ normal) > 0.999:
                break
        axis(q.name, normal)
        end = 6 if q.side == "W" else 0
        for want in (normal, slope):
            mem.Releases[axis(q.name, want) + end] = True
    for q in meta.beams:
        assert abs(np.asarray(m.members[q.name].T(), float)[1, :3] @ normal) > 0.999
    for q in meta.posts:
        m.members[q.link].Releases[axis(q.link, ew)] = not stuck
    for q in meta.joints:
        if not q.middle:
            m.members[q.name].Releases[axis(q.name, slope) + 6] = True
            m.members[q.name].Releases[9] = True  # no twisting about the line square to the roof: the bolts have play, and no row counts on it (review round 18)


def apply_loads(m: FEModel3D, meta: P, p: P, c: P, g: P, both_ways: bool | tuple = False) -> None:
    dc, sad = p.design_criteria, c.saddle
    zero = P(S=P(length=0.0), N=P(length=0.0))
    gw = P(mean_roof_height=g.mean_roof_height, plan_depth=g.plan_depth, array_w=g.array_w, rafter_d=g.beam_d, panel_t=g.panel_t, z_post_s_top=g.post_top["S"],
           z_post_n_top=g.post_top["N"], post_w=c.post.side_in, slope_len=g.slope_len, rafter_x=g.post_x, brace_ns=zero)
    w, sn_ = loads.wind(p, gw), loads.snow(p, gw)
    gen = timber.materials().general
    dmin = gen.density_min_pcf / gen.density_pcf
    dpsf = (p.layout.rows * p.layout.cols * (p.panel.weight_lb + p.frame.hardware_lb_per_panel) + 4 * g.array_w / 12 * p.rail.weight_plf) / g.area_ft2
    for name, mem in m.members.items():
        pl = mem.section.A * mem.material.rho
        if pl:
            m.add_member_dist_load(name, "FY", -pl, -pl, case="D")
            k = 1.0 if mem.material.name == "steel" else dmin
            m.add_member_dist_load(name, "FY", -pl * k, -pl * k, case="Dmin")
    for q in meta.posts:
        for cs_ in ("D", "Dmin"):
            m.add_node_load(q.top, "FY", -saddle_lb(sad), case=cs_)
    lines = len(g.cross_u)
    trib = g.slope_len / lines / 144  # ft2 of roof on an inch of crossbeam: every rail carries half a row of panels

    skin = p.rail.height_in + g.panel_t
    panel_arm = g.panel_h0 + g.panel_t / 2 - g.cross_h  # the panels lie this far above the middle of the crossbeam: weight and snow tip it downhill

    def twist(q, case, per_inch, k=4):  # lumped at four points a piece
        ln = m.members[q.name].L()
        for t in range(k):
            m.add_member_pt_load(q.name, "MX", per_inch * ln / k, (t + 0.5) * ln / k, case=case)

    def roof(q, case, psf, vertical=False, x1=None, x2=None):
        v = psf * trib
        m.add_member_dist_load(q.name, "FY", *(-v * (1.0 if vertical else g.cs),) * 2, x1, x2, case=case)
        if vertical:
            twist(q, case, v * panel_arm * g.sn)
        else:
            m.add_member_dist_load(q.name, "FZ", *(-v * g.sn,) * 2, x1, x2, case=case)

    for q in meta.cross:
        low = q.j < lines / 2
        roof(q, "D", dpsf, True)
        roof(q, "Dmin", dpsf, True)
        roof(q, "S", sn_.ps_psf * g.cs, True)
        roof(q, "Lr", dc.roof_live_psf * g.cs, True)
        for pat in w.patterns:
            windward = low == (pat.gamma == 180)
            roof(q, pat.name, pat.pw_psf if windward else pat.pl_psf)
        roof(q, "Wcc+", w.cc.zone1.p_pos_psf)
        roof(q, "Wcc-", w.cc.zone1.p_neg_psf)
        ln, k = m.members[q.name].L(), 16
        for t in range(k):
            x = (-g.cross_half if q.side == "W" else 0.0) + (t + 0.5) * ln / k
            for n in w.ew_patterns:
                roof(q, n, loads.ew_roof_pressure(w, gw, n, x), x1=t * ln / k, x2=(t + 1) * ln / k)
    qd = w.qh_psf * w.g * dc.ew_cf_member / 144  # psi on a flat face
    sh, side = c.wind.shelter, c.post.side_in
    ns = ew = 0.0
    sign = {n: (1 if n[1] == "E" else -1) for n in w.ew_patterns}

    def push(name, axis, case, v, s):
        m.add_member_dist_load(name, axis, s * v, s * v, case=case)
        return v * m.members[name].L()

    for pat in w.patterns:
        s, tot = (1 if pat.gamma == 0 else -1), 0.0
        for q in meta.posts:
            tot += push(q.name, "FZ", pat.name, qd * side, s)
        for q in meta.cross:  # the crossbeams face a north-south wind: the first one in full with rail and panel edge, the others partly sheltered
            first = q.j == (lines - 1 if pat.gamma == 0 else 0)
            tot += push(q.name, "FZ", pat.name, qd * ((g.cross_d + skin) if first else sh * (g.cross_d + p.rail.height_in)), s)
            high, up = (skin, 1.0) if first else (p.rail.height_in, sh)
            twist(q, pat.name, s * qd * up * high * (g.cross_d + high) / 2 * g.cs)  # rail and panel edge catch it above the crossbeam
        ns = max(ns, tot)
    for n in w.ew_patterns:
        tot = 0.0
        for q in meta.posts:
            tot += push(q.name, "FX", n, qd * side, sign[n])
        for q in meta.beams:
            first = q.i == (0 if sign[n] > 0 else len(meta.beams) - 1)
            tot += push(q.name, "FX", n, qd * ((g.beam_d + g.cross_d + skin) * g.slope_len / g.length if first else sh * g.beam_d), sign[n])
        ew = max(ew, tot)
    least = dc.min_wind_psf * ((g.beam_d + g.cross_d + skin) * g.slope_len + sum(m.members[q.name].L() * side for q in meta.posts)) / 144
    assert ew >= least, "the least wind force of ASCE 7-16 27.1.5 would govern: add it"
    meta.update(wind=w, snow=sn_, dead_psf=dpsf, ns_drag_lb=ns, ew_drag_lb=ew, combos=loads.combinations(w), trib=trib)
    if both_ways:  # ASCE 7-16 Fig. 27.3-8, case 3; without snow
        meta.combos = [P({**cb, "name": f"{cb.name}+{n}", "factors": {a: (0.75 * v if a in patterns else v) for a, v in cb.factors.items()} | {n: 0.75 * next(v for a, v in cb.factors.items() if a in patterns)}})
                       for patterns in [{q.name for q in w.patterns}] for cb in meta.combos if patterns & set(cb.factors) and "S" not in cb.factors for n in w.ew_patterns]
        k, parts = both_ways if isinstance(both_ways, tuple) else (0, 1)
        meta.combos = meta.combos[k::parts]
    for cb in meta.combos:
        m.add_load_combo(cb.name, cb.factors)


def saddle_lb(s: P) -> float:
    return (s.seat_along_in * s.seat_across_in * s.seat_plate_in + 2 * s.seat_along_in * s.side_height_in * s.side_plate_in) * 0.284


def solve(p: P, c: P, g: P, spring: float = RIGID, hinge: str = "", stuck: bool = False, both_ways: bool | tuple = False) -> P:
    m, meta = model(p, c, g, spring, hinge)
    set_axes(m, meta, g, stuck)
    apply_loads(m, meta, p, c, g, both_ways)
    m.analyze_linear(check_statics=False)
    r = P(model=m, meta=meta, combos=meta.combos, react={}, stuck=stuck)
    for cb in meta.combos:
        r.react[cb.name] = {b: tuple(float(getattr(m.nodes[b], a)[cb.name]) for a in ("RxnFX", "RxnFY", "RxnFZ", "RxnMX", "RxnMZ")) for b in meta.bases}
    return r


def along(mem, combo: str, inner: int = 3):
    """(axial +compression, Mz, My, shear Fy, shear Fz, torsion, x) through a member, both sides of every node on it."""
    x0 = 0.0
    for sm in mem.sub_members.values():
        ln = sm.L()
        for t in (1e-6, *((i + 1) / (inner + 1) for i in range(inner)), 1 - 1e-6):
            x = t * ln
            yield (float(sm.axial(x, combo)), float(sm.moment("Mz", x, combo)), float(sm.moment("My", x, combo)), float(sm.shear("Fy", x, combo)), float(sm.shear("Fz", x, combo)),
                   float(sm.torque(x, combo)), x0 + x)
        x0 += ln


def joint_force(r: P, g: P, member: str, combo: str) -> P:
    """What the part above puts on the lower end of a short link standing square to the slope: forces east, up the slope and outward (+ lifts), and moments about those axes."""
    sm = next(iter(r.model.members[member].sub_members.values()))
    f = np.asarray(sm.f(combo), float).ravel()
    t = np.asarray(sm.T(), float)[:3, :3].T
    fo, mo = -(t @ f[:3]), -(t @ f[3:6])
    ax = P(east=np.array([1.0, 0, 0]), up=np.array([0, g.sn, -g.cs]), out=np.array([0, g.cs, g.sn]))
    return P(east=float(fo @ ax.east), up=float(fo @ ax.up), out=float(fo @ ax.out), m_east=float(mo @ ax.east), m_up=float(mo @ ax.up))


def tipping(r: P, g: P, q: P, combo: str) -> float:
    """Moment about the crossbeam's own axis where it rests on the beam, + tipping downhill. The link starts at the beam's middle: moved up by half its depth."""
    f = joint_force(r, g, q.name, combo)
    return f.m_east + f.up * g.beam_d / 2


class Rows:
    def __init__(self):
        self.best: dict[tuple, P] = {}

    def put(self, group, item, check, demand, capacity, unit, combo, ref, note=""):
        ratio = demand / capacity if capacity > 0 else math.inf
        k = (group, item, check)
        if k not in self.best or ratio > self.best[k].ratio:
            self.best[k] = P(group=group, item=item, check=check, demand=demand, capacity=capacity, unit=unit, ratio=ratio, combo=combo, ref=ref, note=note)


def soil_cases(c: P, soil: float, frost_in: float, v: float, h_ft: float) -> dict[str, float]:
    """Depth needed (ft) by IBC 1807.3.2.1 when the soil helps less than the design row counts on. `soil`: lb/ft2 per foot of depth; h from the ground."""
    b, f, e = c.pier.dia_in / 12, c.pier.pair_factor, frost_in / 12

    def need(s: float, skip: float) -> float:
        d = 5.0
        for _ in range(200):
            a = 2.34 * v / (s * (skip + d / 3) * b)
            d = a / 2 * (1 + math.sqrt(1 + 4.36 * (h_ft + skip) / a))
        return skip + d

    return {"without the code's doubled soil pressure": need(soil, 0), "doubled, but the two piers of a pair weaken each other's soil": need(2 * soil * f, 0),
            f"doubled, but the soil over the frost depth ({frost_in:g} in) gives no support": need(2 * soil, e), "doubled, with both of these together": need(2 * soil * f, e)}


def checks(p: P, c: P, g: P, r: P) -> tuple[list[P], P]:
    rows, info = Rows(), P(depth_single=0.0, soil={})
    po, sd, pr, cl, mt = c.post, c.saddle, c.pier, c.clip, timber.materials()
    wet, fd, cn, sec_b, sec_c, k = mt.wet_service, p.foundation, p.connectors, c.layout.beam, c.layout.crossbeam, c.layout.beam_plies
    top = dict.fromkeys(("moment", "shear", "uplift", "down", "sway"), 0.0)
    mcap = po.z_in3 * po.fy_psi / 1.67
    dia = pr.dia_in / 12
    area = math.pi * dia**2 / 4
    weight = area * (pr.depth_in + pr.projection_in) / 12 * fd.concrete_pcf
    soil_out = area * pr.depth_in / 12 * fd.soil_pcf
    embed = pr.depth_in + pr.projection_in - po.bottom_cover_in
    nb, d = len(sd.bolts_along), sd.bolt_dia_in
    z_perp, z_par = (timber.bolt_z_steel(d, g.beam_w, sd.side_plate_in, a, "both sides").z * wet.bolt * nb for a in (90, 0))
    plate = sd.seat_along_in * sd.side_plate_in**2 / 4 * sd.fy_psi / 1.67
    weld = 0.707 * sd.weld_in * 0.3 * 70000  # lb per inch of fillet
    perp_b, perp_c = timber.adjusted(sec_b, 1.0).fc_perp, timber.adjusted(sec_c, 1.0).fc_perp
    for cb in r.combos:
        cd = cb.cd
        if cb.kind == "frame":
            for q in r.meta.posts:
                rx, ry, rz, mx, mz = r.react[cb.name][q.base]
                v, mo = math.hypot(rx, rz), math.hypot(mx, mz)
                h = g.seat[q.line][1] - g.z_pier_top
                fe = math.pi**2 * E_ST / (2.1 * h / po.r_in) ** 2
                fcr = 0.658 ** (po.fy_psi / fe) * po.fy_psi if fe > po.fy_psi / 2.25 else 0.877 * fe
                pc = (fcr if ry > 0 else po.fy_psi) * po.area_in2 / 1.67
                amp = 1 / (1 - 1.6 * max(ry, 0.0) / (fe * po.area_in2))
                it, a = f"Post {po.name}", abs(ry) / pc
                for label, mm, note in (("bending and axial at the top of the concrete", mo * amp, "K = 2.1, second-order effect included"),
                                        ("the same a third of the way down the pier", mo * amp + v * 0.34 * pr.depth_in, "all of it on the tube, none on the concrete")):
                    rows.put("Steel posts", it, label, a / 2 + mm / mcap if a < 0.2 else a + 8 / 9 * mm / mcap, 1.0, "ratio", cb.name, "AISC 360 E3, F7, H1", note)
                rows.put("Steel posts", it, "shear", v, 0.6 * po.fy_psi * 2 * (po.side_in - 3 * po.wall_design_in) * po.wall_design_in / 1.67, "lb", cb.name, "AISC 360 G4")
                nd = r.model.nodes[q.top]
                sw = math.hypot(float(nd.DX[cb.name]), float(nd.DZ[cb.name]))
                rows.put("Steel posts", it, "sway at the top, height / 60", sw, h / p.design_criteria.sway_limit_with_slip, "in", cb.name, "project limit; no code limit")
                rows.put("Foundations", "Concrete around the post", "bearing", 6 * (mo + v * embed / 2) / (po.side_in * embed**2) + v / (po.side_in * embed), 0.85 * fd.concrete_fc_psi / 2.31, "psi", cb.name, "AISC 360 J8, straight-line pressure")
                if v > 1:
                    need = [foundation.embedment_required_ft(v, g.z_pier_top / 12 + mo / v / 12, dia, fd.soil_lateral_psf_per_ft, doubled=b) for b in (True, False)]
                    rows.put("Foundations", f"Pier {pr.dia_in:g} in", "depth, soil pressure doubled", need[0], pr.depth_in / 12, "ft", cb.name, "IBC 1807.3.2.1, 1806.3.4", "clay values, no soil report")
                    info.depth_single = max(info.depth_single, need[1])
                    for k_, val in soil_cases(c, fd.soil_lateral_psf_per_ft, fd.ignore_top_soil_in, v, g.z_pier_top / 12 + mo / v / 12).items():
                        info.soil[k_] = max(info.soil.get(k_, 0.0), val)
                rows.put("Foundations", f"Pier {pr.dia_in:g} in", "bearing, net of the soil it replaces", max(ry, 0.0) + weight - soil_out, fd.soil_bearing_psf * area, "lb", cb.name, "IBC 1806.2")
                rows.put("Foundations", f"Pier {pr.dia_in:g} in", "uplift against 0.6 of its weight", max(-ry, 0.0), 0.6 * weight, "lb", cb.name, "ASCE 7-16 2.4.1", "no soil friction counted; the post's own dead load is already in the uplift")
                for k_, val in (("moment", mo / 12), ("shear", v), ("uplift", -ry), ("down", ry), ("sway", sw)):
                    top[k_] = max(top[k_], val)
                # saddle
                f = joint_force(r, g, q.link, cb.name)
                ms, lift = abs(f.m_up), max(f.out, 0.0)
                info.saddle_moment = max(info.get("saddle_moment", 0.0), ms)
                if not r.stuck:
                    turn = abs(float(nd.RX[cb.name]) - float(r.model.nodes[f"G{q.i}{q.line}"].RX[cb.name]))
                    rows.put("Saddles", "Beam rocking in its saddle", "turn needed against the play in the bolt holes", 1000 * turn, 1000 * 2 * (1 / 16) / (sd.bolts_along[-1] - sd.bolts_along[0]), "1/1000 rad", cb.name, "geometry", "1/32 in each way in the steel and in the wood, at both bolts")
                push = abs(f.up) * sd.bolt_above_seat_in  # the push along the beam acts at the bolts
                rows.put("Saddles", "Side plates", "bending as the beam leans east or west, both plates", ms, 2 * plate, "lb-in", cb.name, "AISC 360 F11", "the bolts tie the two plates together")
                rows.put("Saddles", "Side plates", "the same on one plate alone", ms, plate, "lb-in", cb.name, "AISC 360 F11", "if a bolt works loose")
                rows.put("Saddles", "Weld, side plate to seat", "one plate's bending, uplift and push along the beam, added", ms / (sd.side_plate_in + 0.707 * sd.weld_in) + lift + abs(f.up) + 6 * push / 2 / sd.seat_along_in, weld * sd.seat_along_in, "lb", cb.name, "AISC 360 J2", "E70 fillet on both sides; one side counted")
                rows.put("Saddles", "Weld, seat to post", "bending, uplift and push, added", (ms + push) / po.side_in + lift + math.hypot(f.up, f.east), weld * po.side_in, "lb", cb.name, "AISC 360 J2", "one side of the tube counted")
                rows.put("Saddles", f"{nb} bolts {frac(d)} in", "uplift and push along the beam, added", (lift / z_perp + abs(f.up) / z_par) / cd, 1.0, "ratio", cb.name, "NDS 12.3 with steel side plates, wet 0.7")
                rows.put("Saddles", "Beam at the bolts", "splitting under uplift", lift, timber.connection_shear_allow(sec_b, cd, sd.bolt_above_seat_in, True, k), "lb", cb.name, "NDS 3.4.3.3", "all of the uplift on one side of the bolts; near the beam's end")
                rows.put("Saddles", "Beam on the seat", "bearing across the grain", max(-f.out, 0.0) / ((g.beam_w - 2 * sd.beam_chamfer_in) * sd.seat_along_in), perp_b, "psi", cb.name, "NDS 3.10")
        gap = max(b - a for a, b in itertools.pairwise(g.cross_u))
        span = g.post_u["N"] - g.post_u["S"]
        for q in r.meta.beams:
            for n, mz, my, vy, vz, tq, _x in along(r.model.members[q.name], cb.name):
                ck = timber.member_check(sec_b, k, cd, axial=n, mx=mz, my=my, v=math.hypot(vy, vz), lu_x=gap, le_x=span, le_y=gap, cr=1.15, stability_b=1.5)
                it = f"Sloped beam {k}-{sec_b}"
                rows.put("Timber", it, "bending and axial", ck.ratio, 1.0, "ratio", cb.name, "NDS 3.9", "no joints in the planks; Cr 1.15 for three planks side by side")
                s = timber.section(sec_b, 1)
                rows.put("Timber", it, "shear and twist, added", ck.fv + abs(tq) / k / (0.312 * s.d * s.b**2), ck.fv_allow, "psi", cb.name, "NDS 3.4")
        bay = g.post_x[1] - g.post_x[0]
        for q in r.meta.cross:
            for n, mz, my, vy, vz, tq, _x in along(r.model.members[q.name], cb.name, 7):
                ck = timber.member_check(sec_c, 1, cd, axial=n, mx=mz, my=my, v=math.hypot(vy, vz), lu_x=bay, le_x=bay, le_y=bay)
                it = f"Crossbeam {sec_c}"
                rows.put("Timber", it, "bending both ways and axial", ck.ratio, 1.0, "ratio", cb.name, "NDS 3.9", "no help from rails or panels counted")
                s = timber.section(sec_c, 1)
                rows.put("Timber", it, "shear and twist, added", ck.fv + abs(tq) / (0.24 * s.d * s.b**2), ck.fv_allow, "psi", cb.name, "NDS 3.4")
        # crossbeam on beam: an upright angle on each side of the beam, both on the crossbeam's downhill face
        b1, b2 = cl.beam_bolts_below_top_in
        d5, wood = cl.bolt_dia_in, wet.bolt * cd
        for q in r.meta.joints:
            f = joint_force(r, g, q.name, cb.name)
            lift, lean, down = max(f.out, 0.0), tipping(r, g, q, cb.name), -f.up
            tip = abs(lean)
            where = "middle beam" if q.middle else "end beam"
            info.joint_lift, info.joint_slide = max(info.get("joint_lift", 0.0), lift), max(info.get("joint_slide", 0.0), abs(f.up))
            it = f"Two bolts {frac(d5)} in through the beam"
            turn = tip + abs(f.up) * (b1 + b2) / 2 + lift * (cl.gauge_in + g.cross_w / 2)  # about the middle of the two bolts, the three added whatever their signs
            par, per = turn / (b2 - b1) + abs(f.up) / 2, math.hypot(lift, f.east) / 2
            ang = math.degrees(math.atan2(per, par))
            rows.put("Crossbeam joints", f"{it}, {where}", "slide, tipping and uplift on the worse bolt", math.hypot(par, per), timber.bolt_z_steel(d5, g.beam_w, cl.thickness_in, ang, "both sides").z * wood, "lb", cb.name, "NDS 12.3 with steel side plates, wet 0.7")
            rows.put("Crossbeam joints", f"Sloped beam at the bolts, {where}", "splitting under uplift", lift, timber.connection_shear_allow(sec_b, cd, b2, True, k), "lb", cb.name, "NDS 3.4.3.3", "near the beam's end")
            per, par = lift / 2, abs(f.east) if q.middle else abs(f.east) / 2
            ang = math.degrees(math.atan2(per, par)) if per + par > 0 else 0.0
            rows.put("Crossbeam joints", f"Bolt {frac(d5)} in through the crossbeam, {where}", "uplift and pull along the timber", math.hypot(par, per), timber.bolt_z_steel(d5, g.cross_w, cl.thickness_in, ang, "one side").z * wood, "lb", cb.name, "NDS 12.3 with a steel side plate, wet 0.7")
            # leaning downhill the crossbeam presses on the angles, half an inch below their top; only what that cannot balance pulls on the bolts
            hb, ht = cl.cross_bolt_above_in, cl.above_beam_in - 0.5
            over = lean + lift * g.cross_w / 2  # uplift acts in the middle of the timber and is held at its downhill face
            bolts = max(0.0, (over - ht * down) / (ht - hb), -lean / hb, -down)
            pull = bolts / 2
            rows.put("Crossbeam joints", f"Crossbeam against the angles, {where}", "pressed across the grain as it leans", max(down + bolts, 0.0) / 2 / (cl.leg_in * 1.0), perp_c, "psi", cb.name, "NDS 3.10", "on the top inch of each angle")
            washer = math.pi / 4 * (2.0**2 - (d5 + 1 / 16) ** 2)  # 2 in washer
            rows.put("Crossbeam joints", f"Bolt {frac(d5)} in through the crossbeam, {where}", "washer pressed into the timber as the crossbeam tips", pull / washer, perp_c, "psi", cb.name, "NDS 3.10")
            rows.put("Crossbeam joints", f"Angle {cl.name}", "bending at the top of the beam", tip / 2 + abs(f.up) / 2 * b1, cl.s_in3 * cl.fy_psi / 1.67, "lb-in", cb.name, "AISC 360 F10")
            share = 0.5 if q.middle else 1.0
            wide = g.beam_w / 2 - 0.125 if q.middle else g.beam_w  # the butt joint stands 1/4 in open
            rows.put("Crossbeam joints", f"Crossbeam on the {where}", "bearing across the grain", min(2.0, 1 + 6 * tip / (max(-f.out, 1.0) * g.cross_w)) * max(-f.out, 0.0) * share / (wide * g.cross_w), min(perp_b, perp_c), "psi", cb.name, "NDS 3.10", ("half a beam's width for each piece at the butt joint; " if q.middle else "") + "pressure up to twice the average at the edge; the angles are checked for all of the tipping")
            rows.put("Crossbeam joints", f"Crossbeam at the bolts, {where}", "splitting under uplift", share * lift, timber.connection_shear_allow(sec_c, cd, cl.cross_bolt_above_in, q.middle), "lb", cb.name, "NDS 3.4.3.3")
    # rails, feet, one person
    w = r.meta.wind
    bay_f = g.foot_x[1] - g.foot_x[0]
    foot = g.slope_len / len(g.cross_u) * bay_f * 1.1 / 144
    dn, snow = r.meta.dead_psf * g.cs, r.meta.snow.ps_psf * g.cs
    rows.put("Rails", "Rail foot and its lag", "uplift", max(0.6 * abs(w.cc.zone2.p_neg_psf) - 0.6 * dn, 0.0) * foot, cn.lfoot_uplift_lb * wet.lag_withdrawal, "lb", "0.6D+0.6Wcc-", "IronRidge GF-1 letter, wet", "edge pressure (zone 2) everywhere")
    rows.put("Rails", "Rail foot and its lag", "slide down the slope", (r.meta.dead_psf + snow) * g.sn * foot, cn.lfoot_lateral_lb * wet.bolt, "lb", "D+S", "IronRidge GF-1 letter, wet")
    zone = max(abs(w.cc.zone2.p_neg_psf), abs(w.cc.zone2.p_pos_psf))
    line = max(0.6 * zone + dn, dn + 0.45 * w.cc.zone2.p_pos_psf + 0.75 * snow * g.cs) * g.slope_len / len(g.cross_u) / 144
    rows.put("Rails", "XR100 rail", "bending between feet", line * bay_f**2 / 10, p.rail.sx_in3 * p.rail.fy_psi / 1.65, "lb-in", "wind and snow", "yield / 1.65")
    f125, s1, arm = timber.adjusted(sec_c, 1.25), timber.section(sec_c, 1), g.cross_half - g.post_x[-1]
    pl = (r.meta.dead_psf * r.meta.trib + s1.a * mt.general.density_pcf / 1728)
    m1 = pl * arm**2 / 2 + p.design_criteria.roof_live_point_lb * arm
    rows.put("Timber", f"Crossbeam {sec_c}", "one person of 300 lb at its very end", m1 * g.cs / s1.sx / f125.fb + m1 * g.sn / s1.sy / (f125.fb * f125.cfu), 1.0, "ratio", "D+300 lb", "IBC Table 1607.1")
    info.update(top=top, concrete_yd3=area * (pr.depth_in + pr.projection_in) / 12 / 27, pier_weight_lb=weight,
                deflection_in=max(abs(float(n.DY[cb.name])) for cb in r.combos for n in r.model.nodes.values()))
    order = ["Steel posts", "Foundations", "Saddles", "Timber", "Crossbeam joints", "Rails"]
    return sorted(rows.best.values(), key=lambda q: (order.index(q.group), -q.ratio)), info


def frac(v: float) -> str:
    n = round(v * 16)
    k = math.gcd(n, 16)
    return f"{n // k}/{16 // k}"


def case(args: tuple) -> dict:
    """One run, in a process of its own: plain data only."""
    label, o = args
    over = {"design_criteria.wind_speed_mph": o["mph"]} if "mph" in o else {}
    p, c = inputs(**over)
    c.wind.shelter = o.get("shelter", c.wind.shelter)
    g = geometry(p, c)
    r = solve(p, c, g, c.pier.soft_spring_lbin_per_rad if o.get("soft") else RIGID, o.get("hinge", ""), o.get("stuck", False), o.get("both_ways", False))
    rows, info = checks(p, c, g, r)
    worst = max((q for q in rows if q.group != "Rails" and "person" not in q.check), key=lambda q: q.ratio)  # those rows are the same in every case and would hide the others
    return {"case": label, "rows": [dict(q) for q in rows], "info": {k: (dict(v) if isinstance(v, dict) else v) for k, v in info.items()}, "highest": worst.ratio, "highest_row": f"{worst.item}: {worst.check}",
            "ns_drag_lb": r.meta.ns_drag_lb, "ew_drag_lb": r.meta.ew_drag_lb, "qh_psf": r.meta.wind.qh_psf, "dead_psf": r.meta.dead_psf, "snow_psf": r.meta.snow.ps_psf, 
            "reactions": r.react}


def run_all() -> list[dict]:
    parts = 4  # the case with wind from two sides has many combinations: shared among processes, the worst kept
    jobs = [(n, {**o, "both_ways": (k, parts)}) if o.get("both_ways") else (n, o) for n, o in CASES for k in range(parts if o.get("both_ways") else 1)]
    out: dict[str, dict] = {}
    with ProcessPoolExecutor(min(len(jobs), os.cpu_count() or 2)) as ex:
        for q in ex.map(case, jobs):
            a = out.setdefault(q["case"], q)
            if a is not q:
                top = {k: max(v, q["info"]["top"][k]) for k, v in a["info"]["top"].items()}
                out[q["case"]] = a = max(a, q, key=lambda v: v["highest"])
                a["info"]["top"] = top
    return [out[n] for n, _ in CASES]


# ---- quantities -----------------------------------------------------------------------------------------------------------
def quantities(p: P, c: P, g: P) -> P:
    from . import bom, steel_guide
    from .parking_report import filed_bill

    n, co, k, sad, cl = p.layout.modules, c.cost, c.layout, c.saddle, c.clip
    npost, nbeam, joints = 2 * len(g.post_x) * n, len(g.post_x) * n, len(g.post_x) * len(g.cross_u) * n
    plies, cross = nbeam * k.beam_plies, 2 * len(g.cross_u) * n
    clip_lb = cl.length_in * (2 * cl.leg_in - cl.thickness_in) * cl.thickness_in * 0.284
    yd = math.pi * (c.pier.dia_in / 24) ** 2 * (c.pier.depth_in + c.pier.projection_in) / 12 / 27 * npost
    bill = filed_bill()
    items = []

    def add(cat, item, spec, qty, unit, price, note=""):
        items.append({"category": cat, "item": item, "specification": spec, "quantity": round(qty, 1) if isinstance(qty, float) else qty, "unit": unit, "unit_cost_usd": price, "cost_usd": round(qty * price), "note": note})

    post_lb = {}
    for ln, word in (("S", "South"), ("N", "North")):
        ft = g.post_len[ln] / 12
        post_lb[ln] = ft * c.post.weight_plf + saddle_lb(sad)
        add("Steel", f"{word} post with its saddle", f"{c.post.name}, ASTM A500 Grade C, {feet_inches(g.post_len[ln])} on its long side, top cut at {k.tilt_deg:g} degrees; hot-dip galvanized after welding (ASTM A123)", npost // 2, "ea",
            round(ft * co.tube_per_ft + co.saddle_each + post_lb[ln] * co.galvanizing_per_lb), "estimate: get a quote")
    add("Steel", "Angle for the crossbeams", f"{cl.name}, {cl.length_in:g} in long, three holes, half of them mirror-image, hot-dip galvanized after drilling", 2 * joints, "ea", co.angle_each, "estimate")
    add("Steel", "Delivery", "to the farm", 1, "lot", co.steel_delivery)
    spare = lambda v: v + math.ceil(v / 20)
    add("Lumber", f"{k.beam} x 12 ft", "Southern Pine No.2, treated for ground contact (UC4A), dried after treatment", spare(plies), "ea", round(12 * bom.PRICE_PER_FT[k.beam], 2), f"{plies} needed, the rest spare")
    add("Lumber", f"{k.crossbeam} x 20 ft", "the same", spare(cross), "ea", round(20 * co.crossbeam_per_ft, 2), f"{cross} needed, the rest spare")
    add("Hardware", f"Bolt {frac(sad.bolt_dia_in)} x 7-1/2 in, nut, 2 washers", "hex, hot-dip galvanized, ASTM A307 or better; saddles", spare(len(sad.bolts_along) * npost), "ea", co.bolt_set)
    add("Hardware", f"Bolt {frac(cl.bolt_dia_in)} x 7 in, nut, 2 washers", "the same; through the sloped beam and both angles", spare(2 * joints), "ea", co.small_bolt_set)
    add("Hardware", f"Bolt {frac(cl.bolt_dia_in)} x 5 in, nut, 2 washers (2 in washer on the timber)", "the same; crossbeam to angle", spare(2 * joints), "ea", co.small_bolt_set)
    add("Hardware", "Structural screw 0.22 x 4 in", "beam planks together, places in the build guide, step 6", spare(nbeam * steel_guide.screws_per_beam(c)), "ea", co.ply_screw)
    add("Hardware", "Shims, flashing tape, preservative", "galvanized shims 1/8 in and thinner for the saddles, butyl tape on the beam tops, copper naphthenate for cuts and holes", n, "canopy", 150.0)
    add("Concrete", "Ready-mix concrete", f"{p.foundation.concrete_fc_psi} psi or better, air-entrained, 12 % over", yd * co.concrete_over, "yd3", co.concrete_per_yd3)
    add("Concrete", "Bar #5 x 18 in", "through the foot of each post, holds it in the concrete", npost, "ea", 3.0)
    add("Concrete", "Coating and sealant at the concrete line", f"epoxy or petrolatum tape, {c.build.coat_below_in:g} in below to {c.build.coat_above_in:g} in above the top of the concrete, and a sealant collar", npost, "post", co.coating_per_post)
    add("Concrete", "Plastic sheet", "polyethylene 6 mil, two layers round the top of each hole against frost, and tape", n, "canopy", co.liner)
    add("Concrete", "Form ring", f"{c.pier.dia_in:g} in round, {c.build.ring_height_in:g} in high, cut from form tube", npost, "ea", co.form_ring)
    add("Concrete", "Timbers to hang and brace the posts", "twelve 4x4 x 8 ft with blocks, twelve 2x4 x 8 ft with stakes and collars, twelve 1/2 in threaded rods x 16 in with nuts and washers, a 4-1/2 in wide gauge of 2x4", 1, "lot", co.hanging_kit, "used for one canopy, then the other")
    add("Hardware", "Small parts", "galvanized packing plates, vent plugs, zinc-rich paint, roofing sealant, stainless band clamps, 11/16 in long bit", 1, "lot", co.small_parts)
    add("Rails", "Rail XR100, 14 ft", "IronRidge", 12 * n, "ea", 68.0)
    add("Rails", "Bonded splice", "IronRidge", 8 * n, "ea", 12.0)
    add("Rails", "L-foot with lag and pad", "slotted, 5/16 x 4 in lag", len(g.cross_u) * k.feet_per_rail * n, "ea", 8.4)
    add("Rails", "Mid clamp", "UFO", 4 * (p.layout.cols - 1) * n, "ea", 4.2)
    add("Rails", "End clamp", "for 35 mm frames", 8 * n, "ea", 5.8)
    add("Rails", "Ground lug and end caps", "a set for each rail line", 4 * n, "set", 12.0)
    for a, v in bill["categories"].items():
        if a not in ("Lumber", "Structural hardware", "Foundations", "Racking"):
            rent = a.startswith("Equipment")
            add("Electrical, site, rentals", a, "from the electrical design, unchanged (bom/bom.csv)", 1, "lot", round(v - (bill["auger"] if rent else 0.0)), "the auger is on the farm" if rent else "")
    cut = [{"part": "Sloped beam plank", "section": k.beam, "length_in": g.length, "count": plies}, {"part": "Crossbeam piece", "section": k.crossbeam, "length_in": round(g.cross_half - 0.125, 2), "count": cross}]
    total = sum(q["cost_usd"] for q in items)
    return P(items=[q for q in items if q["cost_usd"]], cut=cut, total=total, concrete_yd3=yd, posts=npost, beams=nbeam, joints=joints, post_lb=post_lb, crossbeams=cross, plies=plies, clip_lb=clip_lb,
             cross_lb=(g.cross_half / 12) * timber.section(k.crossbeam).a / 144 * timber.materials().general.density_pcf, beam_lb=g.length / 12 * timber.section(k.beam, k.beam_plies).a / 144 * timber.materials().general.density_pcf,
             steel_lb=(post_lb["S"] + post_lb["N"]) * npost / 2 + 2 * joints * clip_lb)


def feet_inches(v: float, den: int = 8) -> str:
    t = round(v * den)
    f, rest = divmod(t, 12 * den)
    i, num = divmod(rest, den)
    s = f"{i}"
    if num:
        k = math.gcd(num, den)
        s = (f"{s}-" if f or i else "") + f"{num // k}/{den // k}"
    return f"{f} ft {s} in" if f else f"{s} in"


def write_csv(path, rows: list[dict]) -> None:
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows([{k: (float(f"{v:.5g}") if isinstance(v, float) else v) for k, v in q.items()} for q in rows])


def main() -> None:
    from . import steel_doc

    steel_doc.write(run_all())


if __name__ == "__main__":
    main()
