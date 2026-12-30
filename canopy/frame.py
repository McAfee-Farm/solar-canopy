"""3D frame model of one canopy module (Pynite), all load cases and ASD combinations.

Model axes: X east, Y up, Z south (Pynite treats Y as vertical). Units: inch, pound.

Modelling decisions (all on the safe side or neutral):
- Post bases are pinned (steel post bases give no reliable fixity). Lateral
  stability comes from the knee braces alone. A second run adds the post base's
  published rotational stiffness to find the moment the base and pier would see.
  The base does hold the post against twisting about its own axis. The east-west
  brace sits off the post centreline and twists the post; with the base free to
  twist the model sways about four times as far, so the design depends on this
  restraint. The post base has no published torsion value: the twist is reported
  (base_twist) and checked on the base's screws by mechanics in design.py.
- The bent rafter pair is pinned to the post top. The beams sit beside the posts,
  not on them: each beam line is joined to its posts by a stiff link at the beam
  elevation, so the beam reaction bends the post with its real eccentricity.
  All of the bent rafters' load is sent through their screws (their bearing on the
  beam is ignored).
- Beams are simple spans between posts, modelled at the rafter centreline level
  (the link is longer than the real offset, which adds post bending); knee braces
  are pin-ended. The east-west brace keeps its true 45 degree slope and drop below
  the beam line, so it meets the post higher than as built: more post bending and
  more brace force than the real geometry. Its foot is joined to the post by a
  stiff stub that reaches the face the brace is bolted against (the plane where
  the bolts hand the force over), so the post sees the real twisting arm.
- Rafters have no weak-axis stiffness in the model, so horizontal thrust from the
  field rafters is carried by the beams bending sideways between posts.
- The two bent rafters at each post are one member with twice the section; the
  pair of north-south braces likewise.
- Panels and rails carry no frame forces; their weight and the wind and snow on
  them go to the rafters by tributary width.
- 0.6D combinations use the lighter lumber density ("Dmin").

The `[model]` table of the parameter file switches how the roof load reaches the rafters, which members take direct
wind, whether the bases hold the posts against twist, and which bracing is present. Its defaults are the design as
filed; the other settings are used by the comparison study (`python -m canopy.study`).
"""

from __future__ import annotations

import itertools
import math

from Pynite import FEModel3D

from . import loads, timber
from .params import P

FORCE_KEYS = ("c", "t", "mz", "my", "v")

MODEL_DEFAULTS = {
    "roof_load_path": "full_rafter",   # full_rafter | panel_field | rails
    "ns_member_drag": "none",          # none | posts | framing | all
    "ns_shielding_factor": 0.3,        # ribs inside the roof depth, behind the windward one
    "ns_framing_shelter": 1.0,         # leeward beam line and knee braces
    "rafter_weak_axis_factor": 0.01,   # how much of the rafters' sideways stiffness reaches the posts
    "ew_drag_at": "beam_nodes",        # beam_nodes | members
    "base_twist_free": False,
    "base_ew_spring_lbin_per_rad": 0.0,  # a base that turns freely in the north-south frame but holds the post this much in the east-west one
    "knee_ew_idle": False,
    "knee_ns_idle": False,
    "ew_system": "single",             # single | paired | centred : beams and braces in line with the posts (needs frame.beam_on_post_line)
    "bent_rafter_plies": 2,            # plies of all the bent rafters at one post together
    "beam_end_bolts_in": 0.0,          # centred: post face to the centre of the bolts that hold a beam end in its steel hanger
    "roof_cross_area_factor": 0.0,     # 0 = no roof diagonals
    "wall_x": "none",                  # none | stalls | ends
    "wall_x_area_factor": 1.0,
    "diag_release_rx": False,
    "diag_tension_only": False,
    "wall_brace": "none",              # none | stalls | bents : real timber diagonals (one per braced plane)
    "wall_brace_section": "6x6",
    "wall_brace_foot_in": 18.0,
    "wall_brace_foot_clear_in": 0.0,   # foot on the pier (wall_brace_foot_in = 0): post centreline to the near edge of the timber, so that it lands beside the post base; 0 = on the pier's centre
    "wall_brace_top_in": 12.0,
    "wall_brace_offset_in": 0.0,
}


def model_options(p: P) -> P:
    mo = P({**MODEL_DEFAULTS, **p.get("model", {})})
    assert mo.roof_load_path in ("full_rafter", "panel_field", "rails"), mo.roof_load_path
    assert mo.ns_member_drag in ("none", "posts", "framing", "all"), mo.ns_member_drag
    assert mo.ew_drag_at in ("beam_nodes", "members"), mo.ew_drag_at
    assert mo.ew_system in ("single", "paired", "centred"), mo.ew_system
    assert mo.wall_brace in ("none", "stalls", "bents"), mo.wall_brace
    assert mo.wall_x in ("none", "stalls", "ends"), mo.wall_x
    return mo


def rail_reaction_widths(g: P) -> list[float]:
    """Width of roof (in) that each rafter carries if the rails are continuous beams on rigid supports under a uniform
    load over the array width: the reactions of a continuous beam with overhangs, one value per entry of g.rafter_x.
    They add up to the array width. (The tributary split in g.rafter_trib treats every span as simply supported.)"""
    import numpy as np

    xs = sorted({-g.array_w / 2, g.array_w / 2, *g.rafter_x})
    n = len(xs)
    k = np.zeros((2 * n, 2 * n))
    fvec = np.zeros(2 * n)
    for e, (a, b) in enumerate(itertools.pairwise(xs)):
        ln = b - a
        ke = np.array([[12, 6 * ln, -12, 6 * ln], [6 * ln, 4 * ln**2, -6 * ln, 2 * ln**2],
                       [-12, -6 * ln, 12, -6 * ln], [6 * ln, 2 * ln**2, -6 * ln, 4 * ln**2]]) / ln**3
        idx = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        k[np.ix_(idx, idx)] += ke
        fvec[idx] += np.array([ln / 2, ln**2 / 12, ln / 2, -(ln**2) / 12])  # unit load per inch
    sup = [2 * xs.index(x) for x in g.rafter_x]
    free = [i for i in range(2 * n) if i not in sup]
    d = np.zeros(2 * n)
    d[free] = np.linalg.solve(k[np.ix_(free, free)], fvec[free])
    react = fvec - k @ d
    return [float(react[i]) for i in sup]


def build(p: P, g: P, base_spring: bool = False, post_j_factor: float = 1.0, base_k_factor: float = 1.0, ew_braces: bool = True,
          ns_braces: bool = True) -> tuple[FEModel3D, P]:
    """base_spring=False: pinned bases. True: rotational springs with the post base's published stiffness.
    A knee brace the variant leaves out (`model.knee_*_idle`) is not in the model at all: no member, no stub, no wind.
    post_j_factor scales the posts' torsional stiffness (1.0 = solid section, used for forces; less for sway).
    ew_braces=False is another thing: the east-west braces are installed but idle (a millionth of their area, free to spin
    about their own axis): the frame before the play in their bolt holes is taken up. ns_braces=False does the same for the north-south braces. Only meaningful
    with base_spring=True."""
    f = p.frame
    mo = model_options(p)
    has_ew, has_ns = not mo.knee_ew_idle, not mo.knee_ns_idle
    paired, centred = mo.ew_system == "paired", mo.ew_system == "centred"
    assert centred == bool(f.get("beam_on_post_line", False)), "a centred frame needs frame.beam_on_post_line, and only it"
    ns_plies = 1 if centred else 2  # centred: one brace between the two bent rafters, in line with the post
    link_x = g.post_w / 2 + mo.beam_end_bolts_in if centred else g.post_w / 4
    mat = timber.materials()
    th = g.theta
    c, s = math.cos(th), math.sin(th)
    lr = f.rafter_length_in
    m = FEModel3D()
    rho = mat.general.density_pcf / 1728

    def add_mat(sec):
        v = timber.adjusted(sec, 1.0)
        m.add_material(f"M{sec}", v.e, v.e / 16, 0.3, rho)

    def add_sec(name, sec, plies, soft_torsion=False, soft_weak=False, j_factor=1.0):
        sp = timber.section(sec, plies)
        m.add_section(name, sp.a, sp.iy * (mo.rafter_weak_axis_factor if soft_weak else 1.0), sp.ix, sp.j * (0.01 if soft_torsion else j_factor))

    for sec in {f.post, f.beam, f.rafter, f.brace_ns, f.brace_ew, mo.wall_brace_section}:
        add_mat(sec)
    add_sec("post", f.post, 1, j_factor=post_j_factor)
    add_sec("beam", f.beam, f.beam_plies, soft_torsion=True)
    # rafter seats do not transfer moment about the vertical axis: weak-axis stiffness is released
    sp = timber.section(f.rafter, 1)
    m.add_section("rafter", sp.a, sp.iy * MODEL_DEFAULTS["rafter_weak_axis_factor"], sp.ix, sp.j)  # rafter_weak_axis_factor is about the bent ones only
    add_sec("rafter2", f.rafter, mo.bent_rafter_plies, soft_weak=True)
    add_sec("brace_ew", f.brace_ew, 1)
    if not ew_braces:
        sp = timber.section(f.brace_ew, 1)
        m.add_section("brace_ew_idle", sp.a * 1e-6, sp.iy, sp.ix, sp.j)
    if not ns_braces:
        sp = timber.section(f.brace_ns, ns_plies)
        m.add_section("brace_ns2_idle", sp.a * 1e-6, sp.iy, sp.ix, sp.j)
    add_sec("brace_ns2", f.brace_ns, ns_plies)
    sp = timber.section(f.post, 1)
    m.add_section("link", sp.a * 20, sp.iy * 20, sp.ix * 20, sp.j * 20)

    def node(name, x, y, z):  # canopy coordinates -> model axes
        if name not in m.nodes:
            m.add_node(name, x, z, -y)
        return name

    meta = P(posts=[], beams=[], rafters=[], braces_ns=[], braces_ew=[], links=[], bases=[], trib={}, diagonals=[], beams2=[], braces_ew2=[],
             wall_braces=[], anchors=[], options=mo)
    lines = (("S", g.y_post_s, g.y_beam_s, g.z_beam_s_top), ("N", g.y_post_n, g.y_beam_n, g.z_beam_n_top))
    npost = len(g.post_x)

    # posts, and the stiff link from each post to its beam line
    for ln, yp, yb, zt in lines:
        for i, x in enumerate(g.post_x):
            base = node(f"P{ln}{i}_0", x, yp, g.z_pier_top)
            node(f"P{ln}{i}_KE", x, yp, g.zc(yb) - g.brace_ew[ln].drop)
            node(f"P{ln}{i}_KN", x, yp, g.brace_ns[ln].z_post)
            node(f"P{ln}{i}_B", x, yp, zt - g.beam_d / 2)
            top = node(f"P{ln}{i}_T", x, yp, g.zc(yp))
            name = f"P{ln}{i}"
            m.add_member(name, base, top, f"M{f.post}", "post")
            # centred: the rafters clasp two faces of the post, so they turn on it about the east-west axis only
            m.def_releases(name, Ryj=True, Rzj=not centred)
            m.def_support(base, True, True, True, False, not mo.base_twist_free, False)
            if base_spring:
                k = p.connectors.mpb_rot_stiffness_lbin_per_rad * base_k_factor
                m.def_support_spring(base, "RX", k)
                m.def_support_spring(base, "RZ", k)
            elif mo.base_ew_spring_lbin_per_rad:
                m.def_support_spring(base, "RZ", mo.base_ew_spring_lbin_per_rad)
            # Each beam end has its own link, a quarter post width off the post centreline (where its bolt
            # row is), so that the beam line is not joined to the bent rafter that crosses above it.
            ends = []
            for sx in (-1, 1):
                if 0 <= i + sx < npost:
                    bm = node(f"B{ln}{i}{'W' if sx < 0 else 'E'}_N", x + sx * link_x, yb, g.zc(yb))
                    lk = f"LK{ln}{i}{'W' if sx < 0 else 'E'}"
                    m.add_member(lk, f"P{ln}{i}_B", bm, f"M{f.post}", "link")
                    meta.links.append(lk)
                    ends.append((lk, bm))
            # east-west brace foot: in the plane where the brace meets its foot block, joined to the post by a stiff stub
            y_foot = yp if centred else yp + (g.brace_ew.face_offset if yb > yp else -g.brace_ew.face_offset)
            if has_ew and not centred:
                m.add_member(f"LE{ln}{i}", f"P{ln}{i}_KE", node(f"P{ln}{i}_KEo", x, y_foot, g.zc(yb) - g.brace_ew[ln].drop), f"M{f.post}", "link")
                meta.links.append(f"LE{ln}{i}")
            ends2 = []
            if paired:  # a second beam line and brace on the opposite post face, mirrored about the post centreline
                yb2 = 2 * yp - yb
                node(f"P{ln}{i}_B2", x, yp, zt - g.beam_d / 2 + (yb2 - yb) * math.tan(th))
                for sx in (-1, 1):
                    if 0 <= i + sx < npost:
                        bm = node(f"C{ln}{i}{'W' if sx < 0 else 'E'}_N", x + sx * g.post_w / 4, yb2, g.zc(yb2))
                        lk = f"LK2{ln}{i}{'W' if sx < 0 else 'E'}"
                        m.add_member(lk, f"P{ln}{i}_B2", bm, f"M{f.post}", "link")
                        meta.links.append(lk)
                        ends2.append((lk, bm))
                m.add_member(f"LE2{ln}{i}", f"P{ln}{i}_KE", node(f"P{ln}{i}_KEi", x, 2 * yp - y_foot, g.zc(yb) - g.brace_ew[ln].drop), f"M{f.post}", "link")
                meta.links.append(f"LE2{ln}{i}")
            meta.posts.append(P(name=name, line=ln, i=i, base=base, top=top, beam_links=[e[0] for e in ends], beam_node=ends[0][1],
                                beam_links2=[e[0] for e in ends2], interior=0 < i < npost - 1))
            meta.bases.append(base)

    # rafters: bent rafters (pairs) at the post lines, field rafters between
    bent_trib = {}
    for x, trib in zip(g.rafter_x, g.rafter_trib):
        if x in g.bent_rafter_x:
            i = min(range(npost), key=lambda k: abs(g.post_x[k] - x))
            bent_trib[i] = bent_trib.get(i, 0.0) + trib
    rafters = [(f"RB{i}", g.post_x[i], bent_trib[i], "rafter2", i) for i in range(npost)]
    rafters += [(f"RF{k}", x, g.rafter_trib[g.rafter_x.index(x)], "rafter", None) for k, x in enumerate(g.field_rafter_x)]
    for name, x, trib, sec, ipost in rafters:
        a = node(f"{name}_a", x, 0.0, g.zc(0.0))
        b = node(f"{name}_b", x, lr * c, g.zc(lr * c))
        for ln, yp, yb, _zt in lines:
            if ipost is None:
                node(f"{name}_{ln}", x, yb, g.zc(yb))  # field rafter seat, on the beam line
                if paired:
                    node(f"{name}_{ln}2", x, 2 * yp - yb, g.zc(2 * yp - yb))
            else:
                run = g.brace_ns[ln].run * (1 if ln == "S" else -1)
                node(f"KN{ln}{ipost}_R", x, yp + run, g.zc(yp + run))
        m.add_member(name, a, b, f"M{f.rafter}", sec)
        meta.rafters.append(P(name=name, x=x, trib=trib, bent=ipost is not None, plies=mo.bent_rafter_plies if ipost is not None else 1))
        meta.trib[name] = trib

    # beams: one simple span per bay, on the beam line at the rafter centreline level
    for ln, _yp, yb, _zt in lines:
        for i in range(npost):
            node(f"KE{ln}{i}_B", g.post_x[i] + g.brace_ew.dirs[i] * g.brace_ew[ln].drop, yb, g.zc(yb))
            if centred and 0 < i < npost - 1:  # an interior post has a brace on each side
                node(f"KF{ln}{i}_B", g.post_x[i] - g.brace_ew.dirs[i] * g.brace_ew[ln].drop, yb, g.zc(yb))
        for j in range(npost - 1):
            name = f"B{ln}{j}"
            m.add_member(name, f"B{ln}{j}E_N", f"B{ln}{j + 1}W_N", f"M{f.beam}", "beam")
            m.def_releases(name, Ryi=True, Rzi=True, Ryj=True, Rzj=True)
            meta.beams.append(P(name=name, line=ln, span=g.post_x[j + 1] - g.post_x[j] - 2 * link_x))
    if paired:
        for ln, yp, yb, _zt in lines:
            yb2 = 2 * yp - yb
            for i in range(npost):
                node(f"KE{ln}{i}_B2", g.post_x[i] + g.brace_ew.dirs[i] * g.brace_ew[ln].drop, yb2, g.zc(yb2))
            for j in range(npost - 1):
                name = f"C{ln}{j}"
                m.add_member(name, f"C{ln}{j}E_N", f"C{ln}{j + 1}W_N", f"M{f.beam}", "beam")
                m.def_releases(name, Ryi=True, Rzi=True, Ryj=True, Rzj=True)
                meta.beams2.append(P(name=name, line=ln, span=g.post_x[j + 1] - g.post_x[j] - g.post_w / 2))

    # knee braces, pin-ended
    for ln, *_ in lines:
        for i in range(npost):
            name = f"KN{ln}{i}"
            if has_ns:
                m.add_member(name, f"P{ln}{i}_KN", f"KN{ln}{i}_R", f"M{f.brace_ns}", "brace_ns2" if ns_braces else "brace_ns2_idle")
                m.def_releases(name, Ryi=True, Rzi=True, Ryj=True, Rzj=True, Rxi=bool(mo.diag_release_rx) or not ns_braces)
            meta.braces_ns.append(P(name=name, line=ln, i=i, plies=ns_plies))
            if centred and 0 < i < npost - 1 and has_ew:
                m.add_member(f"KF{ln}{i}", f"P{ln}{i}_KE", f"KF{ln}{i}_B", f"M{f.brace_ew}", "brace_ew")
                m.def_releases(f"KF{ln}{i}", Ryi=True, Rzi=True, Ryj=True, Rzj=True, Rxi=True)
                meta.braces_ew.append(P(name=f"KF{ln}{i}", line=ln, i=i, plies=1))
            name = f"KE{ln}{i}"
            if has_ew:
                m.add_member(name, f"P{ln}{i}_KE" if centred else f"P{ln}{i}_KEo", f"KE{ln}{i}_B", f"M{f.brace_ew}", "brace_ew" if ew_braces else "brace_ew_idle")
                m.def_releases(name, Ryi=True, Rzi=True, Ryj=True, Rzj=True, Rxi=bool(mo.diag_release_rx) or not ew_braces)
            meta.braces_ew.append(P(name=name, line=ln, i=i, plies=1))
            if paired and has_ew:
                name = f"KE2{ln}{i}"
                m.add_member(name, f"P{ln}{i}_KEi", f"KE{ln}{i}_B2", f"M{f.brace_ew}", "brace_ew" if ew_braces else "brace_ew_idle")
                m.def_releases(name, Ryi=True, Rzi=True, Ryj=True, Rzj=True, Rxi=bool(mo.diag_release_rx) or not ew_braces)
                meta.braces_ew2.append(P(name=name, line=ln, i=i, plies=1))

    # ---- study bracing: ideal pin-ended diagonals with no weight (comparison study only; no connection is designed)
    xa = timber.section(f.brace_ew, 1)
    e_ref = timber.adjusted(f.brace_ew, 1.0).e
    m.add_material("Mideal", e_ref, e_ref / 16, 0.3, 0.0)

    def diagonal(name, n1, n2, factor, kind):
        sec = f"diag{factor:g}"
        if sec not in m.sections:
            m.add_section(sec, xa.a * factor, xa.iy, xa.ix, xa.j)
        m.add_member(name, n1, n2, "Mideal", sec, tension_only=bool(mo.diag_tension_only))
        m.def_releases(name, Ryi=True, Rzi=True, Ryj=True, Rzj=True, Rxi=True)
        meta.diagonals.append(P(name=name, kind=kind, i_node=n1, j_node=n2))

    if mo.roof_cross_area_factor > 0:
        for j in range(npost - 1):
            diagonal(f"XR{j}a", f"PS{j}_T", f"PN{j + 1}_T", mo.roof_cross_area_factor, "roof")
            diagonal(f"XR{j}b", f"PN{j}_T", f"PS{j + 1}_T", mo.roof_cross_area_factor, "roof")
    if mo.wall_brace != "none":
        # Real timber diagonals, one per braced plane, bolted to the posts above the base and below the top: one in the
        # plane of every bent (foot on the south post, rising north) and one on each long side of the middle bay
        # (the two rising in opposite directions). Pin-ended, with their weight and the wind on them.
        add_sec("wall_brace", mo.wall_brace_section, 1)
        zf, zt_ = g.z_pier_top + mo.wall_brace_foot_in, mo.wall_brace_top_in

        def wall_brace(name, post_a, post_b, plane):
            (ia, lna), (ib, lnb) = post_a, post_b  # (post number, line) of the foot and of the top
            ys = {"S": g.y_post_s, "N": g.y_post_n}
            # a foot at zero height is anchored to the pier itself, at the post base's point (no anchor is designed here)
            n1 = f"P{lna}{ia}_0" if mo.wall_brace_foot_in == 0 else node(f"P{lna}{ia}_WF", g.post_x[ia], ys[lna], zf)
            n2 = node(f"P{lnb}{ib}_WT", g.post_x[ib], ys[lnb], tops[lnb] - zt_)
            off = mo.wall_brace_offset_in
            if off:  # lapped on one face of the posts: it works off the post's centreline, through stiff stubs
                def beside(n, i_, ln_, z_):
                    dy = 0.0 if plane == "bent" else (off if ln_ == "S" else -off)  # side diagonals: on the inner post face
                    return node(f"{n}o_{name}", g.post_x[i_] + (off if plane == "bent" else 0.0), ys[ln_] + dy, z_)

                top_ = beside(n2, ib, lnb, tops[lnb] - zt_)
                m.add_member(f"LT_{name}", n2, top_, f"M{f.post}", "link")
                meta.links.append(f"LT_{name}")
                n2 = top_
                foot = beside(n1, ia, lna, zf)
                if mo.wall_brace_foot_in == 0:  # its own anchor on the pier, beside the post base
                    m.def_support(foot, True, True, True, True, True, True)
                    meta.anchors.append(P(node=foot, base=n1, dx=off if plane == "bent" else 0.0, dz=0.0 if plane == "bent" else (-off if lna == "S" else off)))
                else:
                    m.add_member(f"LF_{name}", n1, foot, f"M{f.post}", "link")
                    meta.links.append(f"LF_{name}")
                n1 = foot
            elif mo.wall_brace_foot_in == 0 and mo.wall_brace_foot_clear_in:  # in line with the posts, on its own anchor beside the post base
                a_, b_ = m.nodes[n1], m.nodes[n2]
                away, rise = math.hypot(b_.X - a_.X, b_.Z - a_.Z), b_.Y - a_.Y
                out = mo.wall_brace_foot_clear_in + timber.SECTIONS[mo.wall_brace_section][0] / 2 * math.hypot(away, rise) / rise  # half the timber's level cut
                dx_, dz_ = (b_.X - a_.X) / away * out, (b_.Z - a_.Z) / away * out
                foot = f"{n1}a_{name}"
                m.add_node(foot, a_.X + dx_, a_.Y, a_.Z + dz_)
                m.def_support(foot, True, True, True, True, True, True)
                meta.anchors.append(P(node=foot, base=n1, dx=dx_, dz=dz_))
                n1 = foot
            m.add_member(name, n1, n2, f"M{mo.wall_brace_section}", "wall_brace")
            m.def_releases(name, Ryi=True, Rzi=True, Ryj=True, Rzj=True, Rxi=True)
            meta.wall_braces.append(P(name=name, plane=plane, foot=n1, top=n2))

        tops = {"S": g.zc(g.y_post_s), "N": g.zc(g.y_post_n)}
        for i in range(npost):
            wall_brace(f"WB{i}", (i, "S"), (i, "N"), "bent")
        if mo.wall_brace == "stalls":
            j = (npost - 1) // 2
            wall_brace("WLS", (j, "S"), (j + 1, "S"), "side")
            wall_brace("WLN", (j + 1, "N"), (j, "N"), "side")
    if mo.wall_x != "none":  # "stalls": a braced plane at every bent and on both long sides of the middle bay; "ends": the two end bents only
        for i in (range(npost) if mo.wall_x == "stalls" else (0, npost - 1)):
            diagonal(f"XT{i}a", f"PS{i}_0", f"PN{i}_T", mo.wall_x_area_factor, "wall")
            diagonal(f"XT{i}b", f"PN{i}_0", f"PS{i}_T", mo.wall_x_area_factor, "wall")
        j = (npost - 1) // 2
        for ln, *_ in (lines if mo.wall_x == "stalls" else ()):
            diagonal(f"XL{ln}a", f"P{ln}{j}_0", f"P{ln}{j + 1}_T", mo.wall_x_area_factor, "wall")
            diagonal(f"XL{ln}b", f"P{ln}{j + 1}_0", f"P{ln}{j}_T", mo.wall_x_area_factor, "wall")

    # ---- loads ---------------------------------------------------------------
    w, sn, dl = loads.wind(p, g), loads.snow(p, g), loads.dead(p, g)
    scale = g.slope_len / lr  # the panel field overhangs the rafter ends slightly
    m.add_member_self_weight("FY", -1.0, "D")
    m.add_member_self_weight("FY", -mat.general.density_min_pcf / mat.general.density_pcf, "Dmin")
    for lk in meta.links:  # the links are not real timbers: cancel their self-weight
        sw = sp.a * 20 * rho
        m.add_member_dist_load(lk, "FY", sw, sw, case="D")
        m.add_member_dist_load(lk, "FY", sw * mat.general.density_min_pcf / mat.general.density_pcf,
                               sw * mat.general.density_min_pcf / mat.general.density_pcf, case="Dmin")
    dc = p.design_criteria
    path = mo.roof_load_path
    inside = g.overhang_panel < 0  # the panel field ends short of the rafter ends
    if path == "panel_field" and inside:
        x_lo, x_hi, sc = -g.overhang_panel, lr + g.overhang_panel, 1.0
    else:
        x_lo, x_hi, sc = 0.0, lr, scale
    widths = dict(zip(g.rafter_x, rail_reaction_widths(g))) if path == "rails" else None
    n_rail = len(g.rail_u)
    qd = w.qh_psf * w.g * dc.ew_cf_member / 144  # psi on a flat-sided member square to the wind
    seat_blk_d = timber.SECTIONS[f.seat_blocking][1]
    for r in meta.rafters:
        k = r.trib / 144 * sc  # psf on slope area -> lb per inch of rafter
        kp = 0.0
        if widths is not None:  # width from the continuous rail's reactions; a bent pair takes both of its rafters
            wr = sum(v for x_, v in widths.items() if abs(x_ - r.x) < g.post_w)
            kp = wr / 144 * g.slope_len / n_rail  # psf -> lb at each rail

        def push(case, fy, fz, x1, x2, k=k, r=r):
            m.add_member_dist_load(r.name, "FY", fy * k, fy * k, x1, x2, case=case)
            if fz:
                m.add_member_dist_load(r.name, "FZ", fz * k, fz * k, x1, x2, case=case)

        def roof(case, south, north, vertical=False, r=r, kp=kp):
            """Load on this rafter, psf of slope area on its south and north halves. vertical: gravity load (acts
            straight down); otherwise a pressure, positive toward the top surface: force = -pr x (up-normal) = (0, -c, -s)."""
            cy, cz = (1.0, 0.0) if vertical else (c, s)
            if path == "rails":
                for j, u in enumerate(g.rail_u):
                    pr = south if j < n_rail / 2 else north
                    m.add_member_pt_load(r.name, "FY", -pr * cy * kp, u, case=case)
                    if cz:
                        m.add_member_pt_load(r.name, "FZ", -pr * cz * kp, u, case=case)
            elif south == north:
                push(case, -south * cy, -south * cz, x_lo, x_hi)
            else:
                push(case, -south * cy, -south * cz, x_lo, lr / 2)
                push(case, -north * cy, -north * cz, lr / 2, x_hi)

        for case in ("D", "Dmin"):
            roof(case, dl.psf, dl.psf, vertical=True)
        roof("S", sn.ps_psf * c, sn.ps_psf * c, vertical=True)
        lrp = dc.roof_live_psf
        roof("Lr", lrp * c, lrp * c, vertical=True)
        for pat in w.patterns:
            south, north = (pat.pl_psf, pat.pw_psf) if pat.gamma == 0 else (pat.pw_psf, pat.pl_psf)
            roof(pat.name, south, north)
        roof("Wcc+", w.cc.zone1.p_pos_psf, w.cc.zone1.p_pos_psf)
        roof("Wcc-", w.cc.zone1.p_neg_psf, w.cc.zone1.p_neg_psf)
        for n in w.ew_patterns:  # wind along the canopy: roof pressure by distance from the windward end
            pr = loads.ew_roof_pressure(w, g, n, r.x)
            roof(n, pr, pr)
        if mo.ns_member_drag == "all":
            # ribs across the wind under the roof: the mid-span blocking lines and the rails. The first rail the wind
            # meets takes the full force with the panel edge; everything behind a windward line takes the shelter share.
            for pat in w.patterns:
                sg = 1 if pat.gamma == 0 else -1  # wind from the north pushes south (+Z in the model)
                rails_in_order = sorted(g.rail_u, reverse=pat.gamma == 0)
                for j, u in enumerate(rails_in_order):
                    face = p.rail.height_in + (g.panel_t if j == 0 else 0.0)
                    m.add_member_pt_load(r.name, "FZ", sg * qd * face * r.trib * (1.0 if j == 0 else mo.ns_shielding_factor), u, case=pat.name)
                for u in g.blocking_u:
                    m.add_member_pt_load(r.name, "FZ", sg * qd * g.rafter_d * r.trib * mo.ns_shielding_factor, u, case=pat.name)

    def across(name, axis):
        """Length of a member as the wind sees it, over its true length. axis: 0 for an east-west wind, 2 for a north-south one."""
        mem = m.members[name]
        d = (mem.j_node.X - mem.i_node.X, mem.j_node.Y - mem.i_node.Y, mem.j_node.Z - mem.i_node.Z)
        return math.sqrt(max(0.0, 1 - (d[axis] / mem.L()) ** 2))

    wb_face = timber.SECTIONS[mo.wall_brace_section][1]
    ns_t, ns_d = timber.SECTIONS[f.brace_ns]
    ew_t, ew_d = timber.SECTIONS[f.brace_ew]
    there_ns = meta.braces_ns if has_ns else []
    there_ew = [*meta.braces_ew, *meta.braces_ew2] if has_ew else []
    meta.ew_parts_lb = {q.name: q.force_lb for q in w.ew_parts}
    along = []  # members that take the east-west wind along their length: (name, breadth seen)
    if mo.ew_drag_at == "members":
        # only the roof's edge and rafters still enter at the beam lines; every member below the roof takes its own wind
        along = [(q.name, g.post_w, "posts") for q in meta.posts]
        along += [(q.name, ns_d, "north-south braces") for q in there_ns]  # one of each pair; its twin is in its lee
        along += [(q.name, ew_t, "east-west braces") for q in there_ew]
        for part in ("posts", "north-south braces"):
            meta.ew_parts_lb[part] = 0.0
    along += [(q.name, wb_face, "wall diagonals") for q in meta.wall_braces]
    for name, breadth, part in along:
        q_ = qd * breadth * across(name, 0)
        meta.ew_parts_lb[part] = meta.ew_parts_lb.get(part, 0.0) + q_ * m.members[name].L()
        for n in w.ew_patterns:
            sg = 1 if n[1] == "E" else -1
            m.add_member_dist_load(name, "FX", sg * q_, sg * q_, case=n)
    at_nodes = w.ew_lateral_lb if mo.ew_drag_at == "beam_nodes" else meta.ew_parts_lb["windward roof edge"] + meta.ew_parts_lb["rafters behind the edge"]
    for post in meta.posts:  # ... and the horizontal force, entering at the beam lines
        for n in w.ew_patterns:
            m.add_node_load(post.beam_node, "FX", (1 if n[1] == "E" else -1) * at_nodes / len(meta.posts), case=n)
    meta.ew_drag_lb = at_nodes + sum(v for k, v in meta.ew_parts_lb.items() if k in {q[2] for q in along})
    meta.ns_drag_lb = 0.0
    if mo.ns_member_drag != "none":  # direct wind on the framing, wind north-south (review S8-1)
        total = 0.0
        for pat in w.patterns:
            sg = 1 if pat.gamma == 0 else -1
            windward = "N" if pat.gamma == 0 else "S"
            for post in meta.posts:
                m.add_member_dist_load(post.name, "FZ", sg * qd * g.post_w, sg * qd * g.post_w, case=pat.name)
                total += qd * g.post_w * m.members[post.name].L()
            if mo.ns_member_drag in ("framing", "all"):
                # the beam alone is the exposed member below the roof; "all" adds the seat blocking standing on it
                beam_face = g.beam_d + (seat_blk_d if mo.ns_member_drag == "all" else 0.0)
                groups = [(q.name, beam_face, q.line, False) for q in meta.beams] + [(q.name, beam_face, q.line, True) for q in meta.beams2]
                groups += [(q.name, ew_d, q.line, q.name.startswith("KE2")) for q in there_ew]
                groups += [(q.name, ns_plies * ns_t, q.line, False) for q in there_ns]  # a pair shows two edges to this wind
                groups += [(q.name, wb_face, windward, False) for q in meta.wall_braces]
                for name, breadth, line, second in groups:  # second: the inner beam or brace of a pair, a post width behind or in front of the outer one
                    k_ = mo.ns_shielding_factor if second else 1.0 if line == windward else mo.ns_framing_shelter
                    q_ = qd * breadth * k_ * across(name, 2)
                    m.add_member_dist_load(name, "FZ", sg * q_, sg * q_, case=pat.name)
                    total += q_ * m.members[name].L()
                for r in (meta.rafters if mo.ns_member_drag == "all" else ()):
                    total += qd * r.trib * ((p.rail.height_in + g.panel_t) + (n_rail - 1) * p.rail.height_in * mo.ns_shielding_factor
                                            + len(g.blocking_u) * g.rafter_d * mo.ns_shielding_factor)
        meta.ns_drag_lb = total / len(w.patterns)  # per pattern, unfactored

    meta.combos = loads.combinations(w)
    for cb in meta.combos:
        m.add_load_combo(cb.name, cb.factors)
    meta.wind, meta.snow, meta.dead = w, sn, dl
    return m, meta


def _stations(mem, combo: str) -> list:
    """(axial, Mz, My) just either side of every node along a member, and where the shear passes through zero between
    nodes (a member with wind along it bends in a curve between them): the extremes of each moment, with the other
    forces at the same point. Axial + = compression."""
    xs = [0.0]
    inside = []
    for sm in mem.sub_members.values():
        a, b = xs[-1], xs[-1] + sm.L()
        for key in ("Fy", "Fz"):
            va, vb = float(mem.shear(key, a + 1e-3, combo)), float(mem.shear(key, b - 1e-3, combo))
            if va * vb < 0:
                inside.append(a + (b - a) * va / (va - vb))
        xs.append(b)
    out = []
    for x in xs:
        for xx in (max(x - 1e-3, 0.0), min(x + 1e-3, xs[-1])):
            out.append((float(mem.axial(xx, combo)), float(mem.moment("Mz", xx, combo)), float(mem.moment("My", xx, combo))))
    out += [(float(mem.axial(x, combo)), float(mem.moment("Mz", x, combo)), float(mem.moment("My", x, combo))) for x in inside]
    return out


def _forces(mem, combo: str) -> dict:
    """Envelope forces in one member for one combination. Pynite axial: + = compression."""
    return {
        "c": max(mem.max_axial(combo), 0.0),
        "t": max(-mem.min_axial(combo), 0.0),
        "mz": max(abs(mem.max_moment("Mz", combo)), abs(mem.min_moment("Mz", combo))),
        "my": max(abs(mem.max_moment("My", combo)), abs(mem.min_moment("My", combo))),
        "v": max(abs(mem.max_shear("Fy", combo)), abs(mem.min_shear("Fy", combo)),
              abs(mem.max_shear("Fz", combo)), abs(mem.min_shear("Fz", combo))),
    }


def analyze(p: P, g: P, base_spring: bool = False, post_j_factor: float = 1.0, base_k_factor: float = 1.0, ew_braces: bool = True,
            ns_braces: bool = True) -> P:
    """Run the model. Returns member force envelopes per combination, reactions, joint forces and deflections."""
    m, meta = build(p, g, base_spring, post_j_factor, base_k_factor, ew_braces, ns_braces)
    if meta.options.diag_tension_only and meta.diagonals:
        m.analyze(check_statics=False, check_stability=False)  # iterates each combination until no diagonal is in compression
    else:
        m.analyze_linear(check_statics=False)
    for mem in m.members.values():  # the direction matrices no longer change: work each out once (halves the time, same figures)
        for q in (mem, *mem.sub_members.values()):
            fixed = q.T()
            q.T = lambda fixed=fixed: fixed
    res = P(meta=meta, combos=meta.combos, forces={}, reactions={}, base_twist={}, joints={}, beam_ends={}, top_rotation={}, defl=P())
    groups = [("post", meta.posts), ("beam", meta.beams), ("rafter", meta.rafters),
              ("brace_ns", meta.braces_ns), ("brace_ew", meta.braces_ew), ("beam2", meta.beams2), ("brace_ew2", meta.braces_ew2), ("wall_brace", meta.wall_braces)]
    for grp, items in groups:
        for it in items:
            if it.name not in m.members:  # a knee brace the variant leaves out
                res.forces[it.name] = P(group=grp, info=it, by_combo={cb.name: dict.fromkeys(FORCE_KEYS, 0.0) for cb in meta.combos})
                continue
            mem = m.members[it.name]
            res.forces[it.name] = P(group=grp, info=it, by_combo={cb.name: _forces(mem, cb.name) for cb in meta.combos})
            if grp == "post":
                for cb in meta.combos:
                    res.forces[it.name].by_combo[cb.name]["stations"] = _stations(mem, cb.name)
    for cb in meta.combos:
        res.reactions[cb.name] = {b: (m.nodes[b].RxnFX[cb.name], m.nodes[b].RxnFY[cb.name], m.nodes[b].RxnFZ[cb.name],
                                      m.nodes[b].RxnMX[cb.name], m.nodes[b].RxnMZ[cb.name]) for b in meta.bases}
        res.base_twist[cb.name] = {b: abs(float(m.nodes[b].RxnMY[cb.name])) for b in meta.bases}
    # what the post alone brings to its base (the support reaction less whatever study diagonals deliver to the same
    # point), and the axial force in each study diagonal (+ = compression)
    res.post_reactions, res.diagonals = {}, {}
    first = {q.base: next(sm for sm in m.members[q.name].sub_members.values() if sm.i_node.name == q.base) for q in meta.posts}
    for cb in meta.combos:
        res.post_reactions[cb.name] = {}
        for b, sm in first.items():
            fo = sm.F(cb.name)
            res.post_reactions[cb.name][b] = tuple(float(fo[k, 0]) for k in (0, 1, 2, 3, 5))
    # base_reactions: what the post base itself has to carry. pier_reactions: everything that reaches the pier, moment
    # about the pier's centre. Both are the support reactions unless a wall diagonal has its foot on the pier.
    shared = {wb.foot for wb in meta.wall_braces} & set(meta.bases)
    res.base_reactions = {c_: {b: res.post_reactions[c_][b] if b in shared else v for b, v in by.items()} for c_, by in res.reactions.items()} if shared else res.reactions
    res.pier_reactions, res.anchor_reactions = res.reactions, {}
    res.pier_torque = {cb.name: {b: float(m.nodes[b].RxnMY[cb.name]) for b in meta.bases} for cb in meta.combos}  # about the pier's axis, signed
    if meta.anchors:
        res.pier_reactions = {c_: dict(by) for c_, by in res.reactions.items()}
        for cb in meta.combos:
            for an in meta.anchors:
                nd = m.nodes[an.node]
                fx, fy, fz = (float(q[cb.name]) for q in (nd.RxnFX, nd.RxnFY, nd.RxnFZ))
                res.anchor_reactions.setdefault(cb.name, {})[an.node] = (fx, fy, fz)
                res.pier_torque[cb.name][an.base] += an.dz * fx - an.dx * fz
                q = res.pier_reactions[cb.name][an.base]
                res.pier_reactions[cb.name][an.base] = (q[0] + fx, q[1] + fy, q[2] + fz, q[3] - an.dz * fy, q[4] + an.dx * fy)
    for dg in meta.diagonals:
        mem = m.members[dg.name]
        res.diagonals[dg.name] = P(kind=dg.kind, by_combo={cb.name: (float(mem.max_axial(cb.name)), float(mem.min_axial(cb.name))) for cb in meta.combos})
    res.top_move = {cb.name: max(math.hypot(float(m.nodes[q.top].DX[cb.name]), float(m.nodes[q.top].DZ[cb.name])) for q in meta.posts) for cb in meta.combos}
    # Joint forces in canopy axes (x east, y north, z up), per combination:
    #   beam: force the beam line puts on the post through the link (seat block and beam bolts)
    #   top:  force the bent rafter pair puts on the post top (through its screws)
    #   brace_ew: signed axial force in the east-west brace, + = compression
    def to_canopy(v):
        return (float(v[0]), -float(v[2]), float(v[1]))

    for post in meta.posts:
        links = [next(iter(m.members[lk].sub_members.values())) for lk in post.beam_links]
        psub = list(m.members[post.name].sub_members.values())
        top_seg = next(sm for sm in psub if sm.j_node.name == post.top)
        ke = m.members.get(f"KE{post.line}{post.i}")
        pm = m.members[post.name]
        res.joints[post.name] = {}
        # rotation of the bent rafters relative to the post at the post top, about the east-west axis (the joint is a pin
        # in the model; the screw group that makes it resists this rotation, see design.py)
        len_p = pm.L()
        res.top_rotation[post.name] = {
            cb.name: abs(float(m.nodes[post.top].RX[cb.name]) - (float(pm.deflection("dz", len_p, cb.name)) - float(pm.deflection("dz", len_p - 0.5, cb.name))) / 0.5)
            for cb in meta.combos}
        for lk in post.beam_links:
            res.beam_ends[lk] = P(post=post.name, line=post.line, side=lk[-1], interior=post.interior, by_combo={})
        for cb in meta.combos:
            # global end forces acting on each member; the post receives the opposite of what acts on a link's post end
            beam_on_post = [0.0, 0.0, 0.0]
            for lk, link in zip(post.beam_links, links):
                fl = link.F(cb.name)
                for k in range(3):
                    beam_on_post[k] -= float(fl[k, 0])
                # each beam end on its own: force on the post (east, north, up)
                res.beam_ends[lk].by_combo[cb.name] = P(force=to_canopy([-fl[0, 0], -fl[1, 0], -fl[2, 0]]))
            ft = top_seg.F(cb.name)
            cmax, cmin = (ke.max_axial(cb.name), ke.min_axial(cb.name)) if ke is not None else (0.0, 0.0)
            res.joints[post.name][cb.name] = P(beam=to_canopy(beam_on_post), top=to_canopy([ft[6, 0], ft[7, 0], ft[8, 0]]),
                                               brace_ew=cmax if abs(cmax) >= abs(cmin) else cmin,
                                               torque=max(abs(pm.max_torque(cb.name)), abs(pm.min_torque(cb.name))))
    # serviceability under unfactored service wind (0.6 W taken as the service level) and snow
    wind_combos = [cb.name for cb in meta.combos if cb.name.startswith("D+0.6W") and cb.kind == "frame"]
    res.defl.drift_ns = max(abs(m.nodes[pt.top].DZ[cn]) for pt in meta.posts for cn in wind_combos)
    res.defl.drift_ew_line = {ln: max(abs(m.nodes[pt.top].DX[cn]) for pt in meta.posts if pt.line == ln for cn in wind_combos) for ln in "SN"}
    res.defl.drift_ew = max(res.defl.drift_ew_line.values())
    # east-west movement of each line's post tops in every combination (for the brace-play estimate in design.py)
    res.top_dx = {cb.name: {ln: max(abs(float(m.nodes[pt.top].DX[cb.name])) for pt in meta.posts if pt.line == ln) for ln in "SN"} for cb in meta.combos}
    res.top_dz = {cb.name: {ln: max(abs(float(m.nodes[pt.top].DZ[cb.name])) for pt in meta.posts if pt.line == ln) for ln in "SN"} for cb in meta.combos}
    lr = p.frame.rafter_length_in

    def rel(mem, x, cn):
        return abs(mem.rel_deflection("dy", x, cn))

    gcombos = ["D+S"] + [cb.name for cb in meta.combos if "0.75S" in cb.name]
    res.defl.rafter_mid = max(rel(m.members[r.name], lr / 2, cn) for r in meta.rafters for cn in gcombos)
    res.defl.beam_mid = max(rel(m.members[b.name], b.span / 2, cn) for b in meta.beams for cn in gcombos)
    res.model = m

    def shear_at(member: str, node_name: str, combo: str, key: str) -> float:
        """Largest shear just either side of a node along a member. key: 'Fy' or 'Fz' (member axes)."""
        mem = m.members[member]
        x, total = None, 0.0
        for sm in mem.sub_members.values():
            if sm.i_node.name == node_name:
                x = total
            total += sm.L()
            if sm.j_node.name == node_name:
                x = total
        assert x is not None, (member, node_name)
        return max(abs(float(mem.shear(key, xx, combo))) for xx in (max(x - 1e-3, 0.0), min(x + 1e-3, total)))

    res.shear_at = shear_at
    return res
