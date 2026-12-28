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
"""

from __future__ import annotations

import math

from Pynite import FEModel3D

from . import loads, timber
from .params import P

FORCE_KEYS = ("c", "t", "mz", "my", "v")


def build(p: P, g: P, base_spring: bool = False, post_j_factor: float = 1.0, base_k_factor: float = 1.0, ew_braces: bool = True,
          ns_braces: bool = True) -> tuple[FEModel3D, P]:
    """base_spring=False: pinned bases. True: rotational springs with the post base's published stiffness.
    post_j_factor scales the posts' torsional stiffness (1.0 = solid section, used for forces; less for sway).
    ew_braces=False leaves the east-west braces in place but idle (a millionth of their area): the frame before the
    play in their bolt holes is taken up. ns_braces=False does the same for the north-south braces. Only meaningful
    with base_spring=True."""
    f = p.frame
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
        m.add_section(name, sp.a, sp.iy * (0.01 if soft_weak else 1.0), sp.ix, sp.j * (0.01 if soft_torsion else j_factor))

    for sec in {f.post, f.beam, f.rafter, f.brace_ns, f.brace_ew}:
        add_mat(sec)
    add_sec("post", f.post, 1, j_factor=post_j_factor)
    add_sec("beam", f.beam, f.beam_plies, soft_torsion=True)
    # rafter seats do not transfer moment about the vertical axis: weak-axis stiffness is released
    add_sec("rafter", f.rafter, 1, soft_weak=True)
    add_sec("rafter2", f.rafter, 2, soft_weak=True)
    add_sec("brace_ew", f.brace_ew, 1)
    if not ew_braces:
        sp = timber.section(f.brace_ew, 1)
        m.add_section("brace_ew_idle", sp.a * 1e-6, sp.iy, sp.ix, sp.j)
    if not ns_braces:
        sp = timber.section(f.brace_ns, 2)
        m.add_section("brace_ns2_idle", sp.a * 1e-6, sp.iy, sp.ix, sp.j)
    add_sec("brace_ns2", f.brace_ns, 2)
    sp = timber.section(f.post, 1)
    m.add_section("link", sp.a * 20, sp.iy * 20, sp.ix * 20, sp.j * 20)

    def node(name, x, y, z):  # canopy coordinates -> model axes
        if name not in m.nodes:
            m.add_node(name, x, z, -y)
        return name

    meta = P(posts=[], beams=[], rafters=[], braces_ns=[], braces_ew=[], links=[], bases=[], trib={})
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
            m.def_releases(name, Ryj=True, Rzj=True)
            m.def_support(base, True, True, True, False, True, False)
            if base_spring:
                k = p.connectors.mpb_rot_stiffness_lbin_per_rad * base_k_factor
                m.def_support_spring(base, "RX", k)
                m.def_support_spring(base, "RZ", k)
            # Each beam end has its own link, a quarter post width off the post centreline (where its bolt
            # row is), so that the beam line is not joined to the bent rafter that crosses above it.
            ends = []
            for sx in (-1, 1):
                if 0 <= i + sx < npost:
                    bm = node(f"B{ln}{i}{'W' if sx < 0 else 'E'}_N", x + sx * g.post_w / 4, yb, g.zc(yb))
                    lk = f"LK{ln}{i}{'W' if sx < 0 else 'E'}"
                    m.add_member(lk, f"P{ln}{i}_B", bm, f"M{f.post}", "link")
                    meta.links.append(lk)
                    ends.append((lk, bm))
            # east-west brace foot: in the plane where the brace meets its foot block, joined to the post by a stiff stub
            y_foot = yp + (g.brace_ew.face_offset if yb > yp else -g.brace_ew.face_offset)
            m.add_member(f"LE{ln}{i}", f"P{ln}{i}_KE", node(f"P{ln}{i}_KEo", x, y_foot, g.zc(yb) - g.brace_ew[ln].drop), f"M{f.post}", "link")
            meta.links.append(f"LE{ln}{i}")
            meta.posts.append(P(name=name, line=ln, i=i, base=base, top=top, beam_links=[e[0] for e in ends], beam_node=ends[0][1],
                                interior=0 < i < npost - 1))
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
            else:
                run = g.brace_ns[ln].run * (1 if ln == "S" else -1)
                node(f"KN{ln}{ipost}_R", x, yp + run, g.zc(yp + run))
        m.add_member(name, a, b, f"M{f.rafter}", sec)
        meta.rafters.append(P(name=name, x=x, trib=trib, bent=ipost is not None, plies=2 if ipost is not None else 1))
        meta.trib[name] = trib

    # beams: one simple span per bay, on the beam line at the rafter centreline level
    for ln, _yp, yb, _zt in lines:
        for i in range(npost):
            node(f"KE{ln}{i}_B", g.post_x[i] + g.brace_ew.dirs[i] * g.brace_ew[ln].drop, yb, g.zc(yb))
        for j in range(npost - 1):
            name = f"B{ln}{j}"
            m.add_member(name, f"B{ln}{j}E_N", f"B{ln}{j + 1}W_N", f"M{f.beam}", "beam")
            m.def_releases(name, Ryi=True, Rzi=True, Ryj=True, Rzj=True)
            meta.beams.append(P(name=name, line=ln, span=g.post_x[j + 1] - g.post_x[j] - g.post_w / 2))

    # knee braces, pin-ended
    for ln, *_ in lines:
        for i in range(npost):
            name = f"KN{ln}{i}"
            m.add_member(name, f"P{ln}{i}_KN", f"KN{ln}{i}_R", f"M{f.brace_ns}", "brace_ns2" if ns_braces else "brace_ns2_idle")
            m.def_releases(name, Ryi=True, Rzi=True, Ryj=True, Rzj=True)
            meta.braces_ns.append(P(name=name, line=ln, i=i, plies=2))
            name = f"KE{ln}{i}"
            m.add_member(name, f"P{ln}{i}_KEo", f"KE{ln}{i}_B", f"M{f.brace_ew}", "brace_ew" if ew_braces else "brace_ew_idle")
            m.def_releases(name, Ryi=True, Rzi=True, Ryj=True, Rzj=True)
            meta.braces_ew.append(P(name=name, line=ln, i=i, plies=1))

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
    for r in meta.rafters:
        k = r.trib / 144 * scale  # psf on slope area -> lb per inch of rafter
        for case in ("D", "Dmin"):
            m.add_member_dist_load(r.name, "FY", -dl.psf * k, -dl.psf * k, case=case)
        m.add_member_dist_load(r.name, "FY", -sn.ps_psf * c * k, -sn.ps_psf * c * k, case="S")
        lrp = p.design_criteria.roof_live_psf
        m.add_member_dist_load(r.name, "FY", -lrp * c * k, -lrp * c * k, case="Lr")

        def normal(case, pr, x1, x2, k=k, r=r):
            # pr psf, positive toward the top surface: force = -pr * (up-normal) = (0, -c, -s) in model axes
            m.add_member_dist_load(r.name, "FY", -pr * c * k, -pr * c * k, x1, x2, case=case)
            m.add_member_dist_load(r.name, "FZ", -pr * s * k, -pr * s * k, x1, x2, case=case)

        for pat in w.patterns:
            south, north = (pat.pl_psf, pat.pw_psf) if pat.gamma == 0 else (pat.pw_psf, pat.pl_psf)
            normal(pat.name, south, 0.0, lr / 2)
            normal(pat.name, north, lr / 2, lr)
        normal("Wcc+", w.cc.zone1.p_pos_psf, 0.0, lr)
        normal("Wcc-", w.cc.zone1.p_neg_psf, 0.0, lr)
        for n in w.ew_patterns:  # wind along the canopy: roof pressure by distance from the windward end
            normal(n, loads.ew_roof_pressure(w, g, n, r.x), 0.0, lr)
    for post in meta.posts:  # ... and the horizontal force, entering at the beam lines
        for n in w.ew_patterns:
            m.add_node_load(post.beam_node, "FX", (1 if n[1] == "E" else -1) * w.ew_lateral_lb / len(meta.posts), case=n)

    meta.combos = loads.combinations(w)
    for cb in meta.combos:
        m.add_load_combo(cb.name, cb.factors)
    meta.wind, meta.snow, meta.dead = w, sn, dl
    return m, meta


def _stations(mem, combo: str) -> list:
    """(axial, Mz, My) just either side of every node along a member: the moment diagram of a member with no
    load between nodes is straight between them, so its extremes are here. Axial + = compression."""
    xs = [0.0]
    for sm in mem.sub_members.values():
        xs.append(xs[-1] + sm.L())
    out = []
    for x in xs:
        for xx in (max(x - 1e-3, 0.0), min(x + 1e-3, xs[-1])):
            out.append((float(mem.axial(xx, combo)), float(mem.moment("Mz", xx, combo)), float(mem.moment("My", xx, combo))))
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
    m.analyze_linear(check_statics=False)
    res = P(meta=meta, combos=meta.combos, forces={}, reactions={}, base_twist={}, joints={}, beam_ends={}, top_rotation={}, defl=P())
    groups = [("post", meta.posts), ("beam", meta.beams), ("rafter", meta.rafters),
              ("brace_ns", meta.braces_ns), ("brace_ew", meta.braces_ew)]
    for grp, items in groups:
        for it in items:
            mem = m.members[it.name]
            res.forces[it.name] = P(group=grp, info=it, by_combo={cb.name: _forces(mem, cb.name) for cb in meta.combos})
            if grp == "post":
                for cb in meta.combos:
                    res.forces[it.name].by_combo[cb.name]["stations"] = _stations(mem, cb.name)
    for cb in meta.combos:
        res.reactions[cb.name] = {b: (m.nodes[b].RxnFX[cb.name], m.nodes[b].RxnFY[cb.name], m.nodes[b].RxnFZ[cb.name],
                                      m.nodes[b].RxnMX[cb.name], m.nodes[b].RxnMZ[cb.name]) for b in meta.bases}
        res.base_twist[cb.name] = {b: abs(float(m.nodes[b].RxnMY[cb.name])) for b in meta.bases}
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
        ke = m.members[f"KE{post.line}{post.i}"]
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
            cmax, cmin = ke.max_axial(cb.name), ke.min_axial(cb.name)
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
