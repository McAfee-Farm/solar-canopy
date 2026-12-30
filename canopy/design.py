"""Structural design checks for one canopy module.

Member forces come from the 3D frame model (pinned bases); rail, clamp and tie
checks use component-and-cladding pressures by hand. Every check is one row:
demand, capacity, ratio (demand / capacity, must be <= 1.0), governing combination.
"""

from __future__ import annotations

import itertools
import math

from . import foundation, frame, geometry, loads, timber
from .params import P

HOLE = 1 / 16  # bolt hole oversize, in


def _row(rows, group, item, check, demand, capacity, unit, combo="", ref="", note=""):
    rows.append(P(group=group, item=item, check=check, demand=float(demand), capacity=float(capacity), unit=unit,
                  ratio=float(demand) / float(capacity), combo=combo, ref=ref, note=note))


def _member_env(res, names, kinds, divide, check_kwargs, section, plies, variants=({},)):
    """Worst stress ratios over the named members and all applicable combinations.

    Members that carry "stations" (posts) are checked with the concurrent axial force and moments at each
    node along the member; the others with the envelope of each force over the member (conservative).
    variants: alternative keyword sets (for example the two possible bolt-hole directions); the worst governs.
    """
    worst = {}
    for name in names:
        fr = res.forces[name]
        for cb in res.combos:
            if cb.kind not in kinds:
                continue
            f = fr.by_combo[cb.name]
            if "stations" in f:
                cases = [(ax / divide, mz / divide, my / divide) for ax, mz, my in f["stations"]]
            else:
                cases = [(ax, f["mz"] / divide, f["my"] / divide) for ax in (f["c"] / divide, -f["t"] / divide)]
            for axial, mz, my in cases:
                for var in variants:
                    chk = timber.member_check(section, plies, cb.cd, axial=axial, mx=mz, my=my, v=f["v"] / divide, **{**check_kwargs, **var})
                    for kind, ratio in (("combined bending and axial", chk.ratio), ("shear", chk.shear_ratio)):
                        if kind not in worst or ratio > worst[kind].ratio:
                            worst[kind] = P(ratio=ratio, combo=cb.name, member=name, forces=f, chk=chk, axial=axial, cd=cb.cd)
    return worst


def _max_force(res, names, key, kinds=("frame",)):
    best = (0.0, "", "")
    for name in names:
        for cb in res.combos:
            if cb.kind in kinds:
                v = res.forces[name].by_combo[cb.name][key]
                if v > best[0]:
                    best = (v, cb.name, name)
    return best


def _base_inter(cn: P, rx, ry, rz, mx, mz) -> float:
    """The post-base check used: axial load, shear and moment as shares of their ratings, added in a straight line.
    ESR-3050 gives one value for each, good in either direction, and no rule for combining them: the sum is this
    design's reading. Shear and moment are taken as their resultants; the axial term is uplift or download, whichever
    uses more of its rating."""
    axial = max(max(-ry, 0) / cn.mpb_uplift_lb, max(ry, 0) / cn.mpb_download_lb)
    return axial + math.hypot(rx, rz) / cn.mpb_lateral_lb + math.hypot(mx, mz) / 12 / cn.mpb_moment_lbft


def _base_inter_each_way(cn: P, rx, ry, rz, mx, mz) -> float:
    """A stricter reading, reported for the engineer and not used as a limit (owner's decision, see assumptions.md):
    each direction of shear and of moment as its own term."""
    axial = max(max(-ry, 0) / cn.mpb_uplift_lb, max(ry, 0) / cn.mpb_download_lb)
    return axial + (abs(rx) + abs(rz)) / cn.mpb_lateral_lb + (abs(mx) + abs(mz)) / 12 / cn.mpb_moment_lbft


def _base_env(cn: P, r: P, which: str = "base_reactions") -> P:
    """Largest uplift, download, shear, moment and interaction at any post base over the frame combinations.
    which="pier_reactions": the same for the piers, which also carry any wall diagonal anchored to them."""
    out = P(uplift=(0, ""), down=(0, ""), shear=(0, ""), moment=(0, ""), inter=(0, ""))
    for cb in r.combos:
        if cb.kind != "frame":
            continue
        for rx, ry, rz, mx, mz in r[which][cb.name].values():
            vals = (("uplift", max(-ry, 0)), ("down", max(ry, 0)), ("shear", math.hypot(rx, rz)), ("moment", math.hypot(mx, mz) / 12),
                    ("inter", _base_inter(cn, rx, ry, rz, mx, mz)))
            for key, val in vals:
                if val > out[key][0]:
                    out[key] = (val, cb.name)
    return out


def _env_max(a: P, b: P | None) -> P:
    """The larger entry of two envelopes from _base_env, item by item."""
    return a if b is None else P({k: max(a[k], b[k], key=lambda v: v[0]) for k in a})


def _ns_play_rotation(p: P, g: P, ln: str, play: float) -> float:
    """Change of the angle between post and rafter (rad) when the play at the foot and at the top of a north-south
    brace is taken up: the triangle post / rafter / brace changes shape."""
    bg = g.brace_ns[ln]
    tilt = p.layout.tilt_deg if ln == "S" else -p.layout.tilt_deg
    tri = bg.drop * bg.run / math.cos(g.theta) * math.sin(math.radians(90 + tilt))  # twice the triangle's area
    return 2 * play * bg.length / tri


def _tree_max(a, b):
    """The larger of two nested results, number by number (for figures quoted from the two torsion runs)."""
    if isinstance(a, dict):
        return type(a)({k: _tree_max(v, b[k]) if k in b else v for k, v in a.items()})
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return max(a, b)
    return a


def _base_with_play(p: P, g: P, tight: P, idle_ew: P | None, idle_ns: P | None, joints: int, play: float) -> P:
    """Estimate of the post-base check if the knee braces do nothing until the play in their bolt holes is taken up.

    Not a row: a mix of linear models for the engineer. `tight` is the frame as designed; `idle_ew` and `idle_ns` are
    the same frame with the east-west or the north-south braces doing nothing (None leaves that direction tight).
    In each direction the frame sways as the idle model until the post tops have moved by the slack, which takes the
    share slack / (sway of the idle model under the whole combination) of the load; the rest is carried as `tight`.
    Slack east-west: joints x play x sqrt(2) / brace drop x post height. Slack north-south: the rotation that play at
    both ends of a brace allows between post and rafter, x post height. The same kinematics as the sway rows."""
    cn = p.connectors
    worst = P(ratio=0.0, combo="", moment=0.0, share_ew=0.0, share_ns=0.0)
    line_of = {q.base: q.line for q in tight.meta.posts}
    for cb in tight.combos:
        if cb.kind != "frame":
            continue
        s_ew, s_ns = {"S": 0.0, "N": 0.0}, {"S": 0.0, "N": 0.0}
        for ln in "SN":
            h_ln = g.zc(g.y_post_s if ln == "S" else g.y_post_n) - g.z_pier_top
            if idle_ew is not None:
                sway = idle_ew.top_dx[cb.name][ln]
                s_ew[ln] = min(1.0, joints * play * math.sqrt(2) / g.brace_ew[ln].drop * h_ln / sway) if sway > 1e-9 else 0.0
            if idle_ns is not None:
                sway = idle_ns.top_dz[cb.name][ln]
                s_ns[ln] = min(1.0, _ns_play_rotation(p, g, ln, play) * h_ln / sway) if sway > 1e-9 else 0.0
        for b_, rt in tight.base_reactions[cb.name].items():
            ln = line_of[b_]
            mix = list(rt)
            for share, idle in ((s_ew[ln], idle_ew), (s_ns[ln], idle_ns)):
                if idle is not None:
                    mix = [m_ + share * (a - t_) for m_, a, t_ in zip(mix, idle.base_reactions[cb.name][b_], rt)]
            ratio = _base_inter(cn, *mix)
            if ratio > worst.ratio:
                worst = P(ratio=ratio, combo=cb.name, moment=math.hypot(mix[3], mix[4]) / 12, share_ew=s_ew[ln], share_ns=s_ns[ln])
    return worst


def post_effective_lengths(p: P, g: P, ln: str) -> tuple[float, float]:
    """Buckling lengths of a post on this line (in): for bending east-west (Mz in the model) and north-south (My).

    In a direction whose knee braces are there the post is pinned at its foot and the frame may sway: 2.1 times the
    height to the brace. In a direction held by diagonals instead the post top cannot move: the whole height. With both
    sets of knee braces the longer of the two is used both ways, as filed (on the safe side)."""
    mo = frame.model_options(p)
    full = g.zc(g.y_post_s if ln == "S" else g.y_post_n) - g.z_pier_top
    ew, ns = (2.1 * (g[k][ln].z_post - g.z_pier_top) for k in ("brace_ew", "brace_ns"))
    if not mo.knee_ew_idle and not mo.knee_ns_idle:
        return max(ew, ns), max(ew, ns)
    held_ew = mo.wall_brace == "stalls"
    assert held_ew or not mo.knee_ew_idle, "nothing holds the posts east-west"
    assert mo.wall_brace != "none" or mo.wall_x != "none" or not mo.knee_ns_idle, "nothing holds the posts north-south"
    return (full if mo.knee_ew_idle else ew), (full if mo.knee_ns_idle else ns)


def run(p: P, with_spring_model: bool = True) -> P:
    """Every check, as the worse of two frame models: posts with their solid torsional stiffness, and posts with the
    reduced stiffness of a seasoned, checked timber. Neither is the safe side for every row: the stiff post attracts more
    twist and brace force, the soft one sways further and sends more moment to the post bases."""
    g = geometry.build(p)
    dc, cn = p.design_criteria, p.connectors
    res = frame.analyze(p, g)
    soft = frame.analyze(p, g, post_j_factor=dc.post_torsion_sway_factor)
    drift_ns = max(res.defl.drift_ns, soft.defl.drift_ns)
    drift_line = {k: max(v, soft.defl.drift_ew_line[k]) for k, v in res.defl.drift_ew_line.items()}
    for r_ in (res, soft):
        r_.defl.drift_ns, r_.defl.drift_ew_line, r_.defl.drift_ew = drift_ns, dict(drift_line), max(drift_line.values())
    # sensitivity, for assumptions.md only: the same sway with half of that assumed stiffness
    softer = frame.analyze(p, g, post_j_factor=dc.post_torsion_sway_factor / 2) if with_spring_model else None
    # sway with the bases' published stiffness reduced for post shrinkage (ESR-3050 Table 11 footnote 9): the soft case for sway
    drift_spring = (frame.analyze(p, g, base_spring=True, base_k_factor=cn.mpb_stiffness_shrinkage_factor).defl.drift_ns
                    if with_spring_model else None)
    out = _checks(p, g, res, softer, drift_spring, with_spring_model, 1.0)
    alt = _checks(p, g, soft, softer, drift_spring, with_spring_model, dc.post_torsion_sway_factor)
    assert [(r.group, r.item, r.check) for r in out.rows] == [(r.group, r.item, r.check) for r in alt.rows]
    for i, (a, b) in enumerate(zip(out.rows, alt.rows)):
        if b.ratio > a.ratio + 1e-9:
            b.note = (b.note + "; " if b.note else "") + f"posts at {dc.post_torsion_sway_factor:g} of their solid torsional stiffness"
            out.rows[i] = b
    # figures quoted in the documents are the worse of the two runs, like the rows
    out.info.base_pinned = _env_max(out.info.base_pinned, alt.info.base_pinned)
    out.info.base_twist_lbft = max(out.info.base_twist_lbft, alt.info.base_twist_lbft)
    out.info.embed_req_single_ft = max(out.info.embed_req_single_ft, alt.info.embed_req_single_ft)
    out.info.reactions_soft = alt.info.reactions
    out.runs = P(pinned_solid=res, pinned_soft=soft, **({"spring_solid": out.spring, "spring_soft": alt.spring} if with_spring_model else {}))
    out.info.beam_alt = _tree_max(out.info.beam_alt, alt.info.beam_alt)
    out.info.brace = _tree_max(out.info.brace, alt.info.brace)
    if with_spring_model:
        out.info.base_spring = _env_max(out.info.base_spring, alt.info.base_spring)
        out.info.embed_req_spring_single_ft = max(out.info.embed_req_spring_single_ft, alt.info.embed_req_spring_single_ft)
        out.info.base_strict = P({k: max(v, alt.info.base_strict[k]) for k, v in out.info.base_strict.items()})
        out.info.reactions_spring = {"solid": out.spring.reactions, "soft": alt.spring.reactions}
        # sensitivities for assumptions.md, not rows.
        # (a) the post-base check with half the assumed torsional stiffness of the posts
        half = frame.analyze(p, g, base_spring=True, post_j_factor=dc.post_torsion_sway_factor / 2)
        out.info.base_spring_half_j = _base_env(cn, half).inter[0]
        # (b) the same check if the knee braces are idle until the play in their bolt holes is taken up: east-west
        # braces (three joints, two joints, half the play), north-south braces, and both at once
        s_, h_ = dc.bolt_slip_in, dc.bolt_slip_in / 2
        cases = {"three_joints": ("ew", 3, s_), "two_joints": ("ew", 2, s_), "half_play": ("ew", 3, h_), "ns": ("ns", 3, s_), "ns_half_play": ("ns", 3, h_),
                 "both": ("both", 3, s_), "both_half_play": ("both", 3, h_)}
        play = {}
        for j_, tight in ((1.0, out.spring), (dc.post_torsion_sway_factor, alt.spring)):
            idle_ew = frame.analyze(p, g, base_spring=True, post_j_factor=j_, ew_braces=False)
            idle_ns = frame.analyze(p, g, base_spring=True, post_j_factor=j_, ns_braces=False)
            for key, (which, joints, gap) in cases.items():
                est = _base_with_play(p, g, tight, idle_ew if which != "ns" else None, idle_ns if which != "ew" else None, joints, gap)
                if key not in play or est.ratio > play[key].ratio:
                    play[key] = est
        out.info.base_play = P(play)
        out.info.base_play_worst = max(float(v.ratio) for v in play.values() if v is not None)
    out.max_ratio = max(r.ratio for r in out.rows)
    return out


def _checks(p: P, g: P, res: P, softer: P | None, drift_spring: float | None, with_spring_model: bool, post_j: float) -> P:
    f, cn = p.frame, p.connectors
    w, sn, dl = res.meta.wind, res.meta.snow, res.meta.dead
    mat = timber.materials()
    wet = mat.wet_service
    th = g.theta
    c, s = math.cos(th), math.sin(th)
    rows: list[P] = []
    info = P(sway_slip={})
    dc = p.design_criteria

    # ---------------------------------------------------------------- panels and racking
    panel_area = g.panel_l * g.panel_w / 144
    cpos, cneg = loads.cc_coefficient(w, panel_area, 3)
    qg = w.qh_psf * w.g
    d_n = dl.psf * c  # dead load component normal to the roof, psf
    s_n = sn.ps_psf * c * c  # snow (on horizontal projection) normal to the roof, psf of slope area
    down, down_combo = max((d_n + 0.6 * qg * cpos, "D+0.6W (C&C)"), (d_n + 0.45 * qg * cpos + 0.75 * s_n, "D+0.45W+0.75S (C&C)"), (d_n + s_n, "D+S"))
    up = 0.6 * qg * abs(cneg) - 0.6 * d_n
    allow_panel = p.panel.test_load_pa / p.panel.test_load_safety_factor * 0.0208854
    _row(rows, "Panels and racking", "PV module", "pressure toward module (edge and corner zones)", down, allow_panel, "psf",
         down_combo, "ASCE 7-16 Fig. 30.7-1; module test load / 1.5")
    _row(rows, "Panels and racking", "PV module", "uplift pressure (edge and corner zones)", up, allow_panel, "psf",
         "0.6D+0.6W (C&C)", "ASCE 7-16 Fig. 30.7-1; module test load / 1.5")

    rail_trib = g.panel_l / 2 / 12  # ft of slope carried by one rail
    span = g.rafter_spacing_max
    rail_area = span / 12 * rail_trib
    rpos, rneg = loads.cc_coefficient(w, rail_area, 3)
    w_rail_down = max(d_n + 0.6 * qg * rpos, d_n + 0.45 * qg * rpos + 0.75 * s_n) * rail_trib / 12  # lb/in
    w_rail_up = (0.6 * qg * abs(rneg) - 0.6 * d_n) * rail_trib / 12
    w_rail = max(w_rail_down, w_rail_up)
    m_rail = max(w_rail * span**2 / 8, w_rail * g.rail_cantilever**2 / 2)
    m_allow = p.rail.fy_psi / 1.65 * p.rail.sx_in3
    _row(rows, "Panels and racking", "Rail (XR100)", f"bending, {span:.1f} in span", m_rail, m_allow, "lb-in", "D+0.6W (C&C)",
         "Aluminum Design Manual, Fy/1.65", "simple span assumed; rails are continuous")
    d_rail = 5 * w_rail * span**4 / (384 * p.rail.e_psi * p.rail.ix_in4)
    _row(rows, "Panels and racking", "Rail (XR100)", "deflection, span/180", d_rail, span / 180, "in", "D+0.6W (C&C)")
    lf_area = rail_area
    _, lneg = loads.cc_coefficient(w, lf_area, 3)
    lf_up = (0.6 * qg * abs(lneg) - 0.6 * d_n) * lf_area * f.rail_continuity_factor
    lag = timber.lag_withdrawal(p.rail.lag_dia_in, p.rail.lag_thread_in)
    lf_cap = min(cn.lfoot_uplift_lb * wet.lag_withdrawal, lag)
    _row(rows, "Panels and racking", "L-foot and 5/16 lag", "uplift per attachment", lf_up, lf_cap, "lb", "0.6D+0.6W (C&C)",
         "IronRidge GF-1 letter x wet-service 0.7; NDS 12.2.1", f"tributary {lf_area:.1f} ft2 x {f.rail_continuity_factor} for rail continuity")
    lf_slide = (dl.psf + sn.ps_psf * c) * s * lf_area * f.rail_continuity_factor
    _row(rows, "Panels and racking", "L-foot and 5/16 lag", "down-slope shear per attachment", lf_slide, cn.lfoot_lateral_lb * wet.lag_withdrawal,
         "lb", "D+S", "IronRidge GF-1 letter x 0.7")
    info.racking = P(panel_area=panel_area, cn_panel=(cpos, cneg), rail_area=rail_area, cn_rail=(rpos, rneg), w_rail=w_rail,
                     lf_up=lf_up, down_psf=down, up_psf=up)

    # ---------------------------------------------------------------- rafters
    all_k = ("frame", "cc")
    field = [r.name for r in res.meta.rafters if not r.bent]
    bent = [r.name for r in res.meta.rafters if r.bent]
    bolt_d = f.brace_bolt_dia_in
    rd = g.rafter_d
    lu_r = g.rafter_lu
    rail_gap = max(b - a for a, b in zip(g.rail_u, g.rail_u[1:]))  # rails tie the rafter top edge to the braced bents
    kw = {"lu_x": lu_r, "le_x": g.span_rafter, "le_y": rail_gap}
    e1 = _member_env(res, field, all_k, 1, dict(kw, net_factor=1.0), f.rafter, 1)
    # bent rafters: frame forces from the main-frame wind patterns; component pressures checked below as an isolated beam
    e2 = _member_env(res, bent, ("frame",), 2, dict(kw, net_factor=(rd - bolt_d - HOLE) / rd), f.rafter, 1)
    for label, e in (("Field rafter", e1), ("Bent rafter (each of pair)", e2)):
        for kind in e:
            _row(rows, "Rafters", f"{label} {f.rafter}", kind, e[kind].ratio, 1.0, "ratio", e[kind].combo, "NDS 3.9 / 3.4",
                 f"member {e[kind].member}")
    info.rafter_field, info.rafter_bent = e1, e2
    bt = max(r.trib for r in res.meta.rafters if r.bent) / 2 / 12  # ft, one rafter of the pair
    cpb, cnb = loads.cc_coefficient(w, 2 * bt * g.slope_len / 12, 1)
    w_cc = max(d_n + 0.6 * qg * cpb, d_n + 0.45 * qg * cpb + 0.75 * s_n, 0.6 * qg * abs(cnb) - 0.6 * d_n) * bt / 12
    m_cc = w_cc * g.span_rafter**2 / 8
    chk = timber.member_check(f.rafter, 1, 1.6, mx=m_cc, lu_x=lu_r, net_factor=(rd - bolt_d - HOLE) / rd)
    _row(rows, "Rafters", f"Bent rafter (each of pair) {f.rafter}", "bending, component pressure on own tributary, simple span", chk.ratio, 1.0,
         "ratio", "D+0.6W (C&C)", "NDS 3.3", "knee braces ignored")
    # one person's weight on one rafter (IBC Table 1607.1 concentrated roof live load) with dead load, simple span
    trib_f = max(r.trib for r in res.meta.rafters if not r.bent)
    m_pt = p.design_criteria.roof_live_point_lb * c * g.span_rafter / 4 + d_n * trib_f / 144 * g.span_rafter**2 / 8
    chk = timber.member_check(f.rafter, 1, 1.25, mx=m_pt, lu_x=lu_r)
    _row(rows, "Rafters", f"Field rafter {f.rafter}", f"{p.design_criteria.roof_live_point_lb} lb concentrated roof live load at mid-span, with dead load",
         chk.ratio, 1.0, "ratio", "D+Lr", "IBC Table 1607.1; NDS 3.3", "one rafter alone, simple span")
    _row(rows, "Rafters", f"Rafter {f.rafter}", "deflection between beams, span/180", res.defl.rafter_mid, g.span_rafter / 180, "in",
         "D+0.45W+0.75S", "")
    # ---- field rafter seats: bearing, uplift ties, thrust through the seat blocking
    trib_ft2 = g.rafter_spacing_max / 12 * g.slope_len / 12
    rp, rn = loads.cc_coefficient(w, trib_ft2, 1)
    # upper bound for uplift: the edge-zone coefficient of the next smaller area band (the code allows zone 1 at this area)
    _, rn2 = loads.cc_coefficient(w, 3.9 * w.cc_a_ft**2, 2)
    rn_u = min(rn, rn2)
    r_down = max(d_n + 0.6 * qg * rp, d_n + 0.45 * qg * rp + 0.75 * s_n) * trib_ft2 / 2 / c + 30
    r_up = (0.6 * qg * abs(rn_u) - 0.6 * d_n) * trib_ft2 / 2 * c
    rt = timber.SECTIONS[f.rafter][0]
    seat = rt * f.rafter_seat_in
    cb_factor = (rt + 0.375) / rt
    _row(rows, "Rafters", "Rafter seat on beam", "bearing perpendicular to grain", r_down / seat,
         timber.adjusted(f.beam, 1.0).fc_perp * cb_factor, "psi", "D+0.6W (C&C)", "NDS 3.10", f"{f.rafter_seat_in:g} in level seat")
    nt = f.ties_per_field_seat
    _row(rows, "Rafters", f"Rafter ties ({nt} x {f.rafter_tie})", "uplift per seat; ties carry no other load", r_up,
         nt * cn.h10a_uplift_lb * cn.connector_wet_factor, "lb", "0.6D+0.6W (C&C)", "ICC-ES ESR-2613 x wet-service 0.7",
         f"tributary {trib_ft2:.0f} ft2, CN {rn_u:.2f} (edge-zone value used as an upper bound); one tie on each face of the beam (ESR-2613 Table 1 fn 1)")
    # thrust: wind pressure is normal to the roof, so each seat sees a horizontal force along the rafter. The ties' lateral
    # ratings are not used (ESR-2613 requires uplift and lateral utilisation to be added). Suction pushes the rafter
    # south, away from the birdsmouth heel: toe-nails from the rafter into the beam carry that. Pressure pushes it north:
    # the heel bears on the south face of the beam. The blocking between rafters only stops them rolling over.
    h_up = 0.6 * qg * abs(rn_u) * trib_ft2 * s / 2
    h_dn = 0.6 * qg * rp * trib_ft2 * s / 2
    h_seat = max(h_up, h_dn)
    nl = f.nail_length_in
    nz = timber.nail_z(f.nail_dia_in, nl / 3, nl * math.cos(math.radians(30)))  # toe-nail: side member L/3, NDS 12.1.6.3
    ntn = f.rafter_toe_nails
    _row(rows, "Rafters", "Rafter to beam", f"{ntn} x 16d toe-nails: roof thrust away from the birdsmouth heel", h_up,
         ntn * nz.z * 1.6 * wet.nail * 0.83, "lb", "0.6W (C&C)", "NDS 12.1.6.3, 12.5.4 (Ctn 0.83)",
         f"thrust {h_up:.0f} lb per seat with the edge-zone coefficient; Z = {nz.z:.0f} lb per toe-nail; the seat blocking is not counted; pre-drill 1/8 in")
    _row(rows, "Rafters", "Rafter to beam", "birdsmouth heel bearing on the beam face: roof thrust toward the heel", h_dn / (rt * g.birdsmouth_plumb),
         timber.adjusted(f.beam, 1.0).fc_perp * cb_factor, "psi", "0.6W (C&C)", "NDS 3.10", f"thrust {h_dn:.0f} lb on a {g.birdsmouth_plumb:.2f} in deep plumb cut")
    _row(rows, "Rafters", "Birdsmouth", "notch depth square to the rafter vs d/6", g.birdsmouth_depth, rd / 6, "in", "", "NDS 4.4.3")
    v_r = max(max(res.forces[n].by_combo[cb.name]["v"] / (2 if n in bent else 1) / timber.adjusted(f.rafter, cb.cd).fv
                  for cb in res.combos if cb.kind in all_k) for n in field + bent)  # V / Fv', worst case
    _row(rows, "Rafters", "Birdsmouth", "shear at the notched seat", v_r, timber.notched_shear_allow(f.rafter, 1.0, g.birdsmouth_depth) / timber.adjusted(f.rafter, 1.0).fv,
         "in2", "", "NDS 3.4.3.2", "demand and capacity divided by the adjusted shear stress")
    info.rafter_seat = P(r_down=r_down, r_up=r_up, trib_ft2=trib_ft2, thrust=h_seat, nail_z=nz.z)

    # ---------------------------------------------------------------- beams
    beams = [b.name for b in res.meta.beams]
    eb = _member_env(res, beams, all_k, 1, {"lu_x": g.rafter_spacing_max, "le_x": f.bay_in, "le_y": g.rafter_spacing_max, "net_factor": 1.0,
                                        "cr": 1.15 if f.beam_plies >= 3 else 1.0}, f.beam, f.beam_plies)
    for kind in eb:
        _row(rows, "Beams", f"Beam {f.beam_plies}-{f.beam}", kind, eb[kind].ratio, 1.0, "ratio", eb[kind].combo, "NDS 3.9 / 3.4",
             f"member {eb[kind].member}; includes the east-west brace forces; plies not composite sideways; Cr = 1.15 for three plies")
    _row(rows, "Beams", f"Beam {f.beam_plies}-{f.beam}", "deflection, span/240", res.defl.beam_mid, f.bay_in / 240, "in", "D+0.45W+0.75S")
    info.beam = eb
    # the same row on less favourable readings, for assumptions.md: each ply on its own for lateral stability, and no
    # repetitive-member factor
    bkw = {"lu_x": g.rafter_spacing_max, "le_x": f.bay_in, "le_y": g.rafter_spacing_max, "net_factor": 1.0}
    ply_b = timber.section(f.beam, 1).b
    kind_ = "combined bending and axial"
    info.beam_alt = P(ply_stability=_member_env(res, beams, all_k, 1, {**bkw, "cr": 1.15 if f.beam_plies >= 3 else 1.0, "stability_b": ply_b}, f.beam, f.beam_plies)[kind_].ratio,
                      no_cr=_member_env(res, beams, all_k, 1, {**bkw, "cr": 1.0}, f.beam, f.beam_plies)[kind_].ratio,
                      neither=_member_env(res, beams, all_k, 1, {**bkw, "cr": 1.0, "stability_b": ply_b}, f.beam, f.beam_plies)[kind_].ratio)

    # ---------------------------------------------------------------- posts
    fr_k = ("frame",)
    frame_combos = [cb for cb in res.combos if cb.kind == "frame"]
    pw = g.post_w
    hole = bolt_d + HOLE
    for ln, label in (("S", "South post"), ("N", "North post")):
        names = [q.name for q in res.meta.posts if q.line == ln]
        le_ew, le_ns = post_effective_lengths(p, g, ln)
        # Bolt holes run east-west or north-south on the post centreline, never both at one level: a hole lies on
        # the neutral axis for bending in its own plane and narrows the section for bending across it.
        nf = (pw - hole) / pw
        e = _member_env(res, names, fr_k, 1, {"le_x": le_ew, "le_y": le_ns, "net_factor": nf}, f.post, 1,
                        variants=({"net_sx": nf, "net_sy": 1.0}, {"net_sx": 1.0, "net_sy": nf}))
        for kind in e:
            _row(rows, "Posts", f"{label} {f.post}", kind, e[kind].ratio, 1.0, "ratio", e[kind].combo, "NDS 3.9 / 3.4",
                 f"member {e[kind].member}, le = {f'{le_ew:.0f} in' if le_ew == le_ns else f'{le_ew:.0f} in east-west, {le_ns:.0f} in north-south'}; concurrent forces at each joint level; full section less one bolt hole (no notch)")
        # torsion from the beam and brace sitting off the post centreline, added to the flexural shear
        best = (0.0, "", "")
        for n in names:
            for cb in frame_combos:
                tau = timber.torsion_stress(f.post, res.joints[n][cb.name].torque) + 1.5 * res.forces[n].by_combo[cb.name]["v"] / (pw * (pw - hole))
                r = tau / timber.adjusted(f.post, cb.cd).fv
                if r > best[0]:
                    best = (r, cb.name, n)
        _row(rows, "Posts", f"{label} {f.post}", "torsion + shear", best[0], 1.0, "ratio", best[1], "NDS 3.4; Saint-Venant torsion",
             f"member {best[2]}; NDS gives no torsion value, the shear value is used")
        info[f"post_{ln}"] = e
        h_ln = g.zc(g.y_post_s if ln == "S" else g.y_post_n) - g.z_pier_top
        _row(rows, "Posts", f"Frame sway, east-west, {label.split()[0].lower()} line", "drift at post top, height/100", res.defl.drift_ew_line[ln], h_ln / 100, "in", "D+0.6W",
             "", f"elastic, rigid joints, posts with {dc.post_torsion_sway_factor:g} of their solid torsional stiffness; joint slip is in the next row, pier rotation is not included")
        # slip: the brace joints at the post and at the beam, and the beam-to-post joint, each close by the hole clearance
        # before they bear, and then give a little more under load (NDS load-slip modulus, two bolts per shear plane).
        # A 45 degree brace that shortens by e lets the post lean by e x sqrt(2) / drop.
        f_ke = max(_max_force(res, [b_.name for b_ in res.meta.braces_ew if b_.line == ln], k_)[0] for k_ in ("c", "t"))
        give = f_ke / (f.brace_bolts_per_end * timber.slip_modulus(f.brace_bolt_dia_in))
        slip = 3 * (dc.bolt_slip_in + give) * math.sqrt(2) / g.brace_ew[ln].drop * h_ln
        info.sway_slip[f"EW_{ln}"] = slip
        if softer is not None:
            info.setdefault("drift_ew_half_j", {})[ln] = softer.defl.drift_ew_line[ln] / (h_ln / 100)
        _row(rows, "Posts", f"Frame sway, east-west, {label.split()[0].lower()} line", f"drift at post top with bolt slip, height/{dc.sway_limit_with_slip}",
             res.defl.drift_ew_line[ln] + slip, h_ln / dc.sway_limit_with_slip, "in", "D+0.6W", "",
             f"elastic drift plus {slip:.2f} in from {dc.bolt_slip_in:g} in of play and {give:.3f} in of give under load at each of three joints; the limit is an assumption, see assumptions.md")
    h_s = g.zc(g.y_post_s) - g.z_pier_top
    _row(rows, "Posts", "Frame sway, north-south", "drift at post top, height/100", res.defl.drift_ns, h_s / 100, "in", "D+0.6W", "",
         "elastic, rigid joints; joint slip is in the next row, pier rotation is not included")
    # north-south: play at the brace foot and the brace top lets the triangle post / rafter / brace change shape
    slip_ns = 0.0
    info.slip_rotation = {}
    for ln_ in "SN":
        bg = g.brace_ns[ln_]
        tri = bg.drop * bg.run / c * math.sin(math.radians(90 + (p.layout.tilt_deg if ln_ == "S" else -p.layout.tilt_deg)))  # twice the triangle area
        f_kn = max(_max_force(res, [b_.name for b_ in res.meta.braces_ns if b_.line == ln_], k_)[0] for k_ in ("c", "t"))  # the pair of braces
        gam = timber.slip_modulus(f.brace_bolt_dia_in)
        give_ns = f_kn / (2 * f.brace_bolts_per_end * gam) + f_kn / (2 * bg.n_top * gam)  # foot: double shear; top: one plane in each brace
        info.slip_rotation[ln_] = _ns_play_rotation(p, g, ln_, dc.bolt_slip_in)  # rad: change of the angle between post and rafter from play alone
        slip_ns = max(slip_ns, (2 * dc.bolt_slip_in + give_ns) * bg.length / tri * (g.zc(g.y_post_s if ln_ == "S" else g.y_post_n) - g.z_pier_top))
    info.sway_slip["NS"] = slip_ns
    _row(rows, "Posts", "Frame sway, north-south", f"drift at post top with bolt slip, height/{dc.sway_limit_with_slip}", res.defl.drift_ns + slip_ns,
         h_s / dc.sway_limit_with_slip, "in", "D+0.6W", "", f"elastic drift plus {slip_ns:.2f} in from {dc.bolt_slip_in:g} in of play at each end of a brace and the give of the bolts under load")

    # ---------------------------------------------------------------- connections: helpers
    e_post = timber.adjusted(f.post, 1.0).e * pw * pw

    def ea(sec, plies=1):
        t, d = timber.SECTIONS[sec]
        return timber.adjusted(sec, 1.0).e * t * d * plies

    def bolts(n, lm, ls, am, as_, double, cd, spacing, ea_m, ea_s, c_delta=1.0, d=bolt_d, cm=None):
        """Adjusted capacity of a row of n bolts: Z x CD x CM x Cg x C_delta."""
        return (timber.bolt_allow(d, lm, ls, am, as_, double, cd=cd, n=n, cm=cm) * timber.group_action(d, n, spacing, ea_m, ea_s) * c_delta)

    def split(member, node, key, section, de, within_5d, share=1.0, plies=1, combos=None):
        """Worst case of NDS 3.4.3.3 at one bolted joint: the member's shear beside the joint against the reduced
        capacity of the wood between the bolts and the loaded edge. Returns (demand, capacity, combo, member)."""
        return max(((res.shear_at(member, node, cb.name, key) * share, timber.connection_shear_allow(section, cb.cd, de, within_5d, plies), cb.name, member)
                    for cb in (combos or frame_combos)), key=lambda t: t[0] / t[1])

    def split_row(item, check, cases, de, within_5d, note=""):
        dmd, cap, combo, member = worst(cases)
        _row(rows, "Splitting at bolted joints", item, check, dmd, cap, "lb", combo, f"NDS 3.4.3.3({'a' if within_5d else 'b'})",
             f"member {member}; effective depth {de:.2f} in, {'within' if within_5d else 'more than'} five depths of the member end{note}")

    def worst(cases):
        """cases: iterable of (demand, capacity, combo, note). Returns the one with the highest ratio."""
        return max(cases, key=lambda t: t[0] / t[1])

    sp = f.bolt_spacing_in
    assert sp >= 4 * bolt_d - 1e-9, "bolt spacing in a row below 4D"

    # ---------------------------------------------------------------- knee braces
    n_b = f.brace_bolts_per_end
    kb, kbd = timber.SECTIONS[f.brace_ns]
    tongue = kb - rt  # brace thickness left where it laps the rafter
    info.brace = P(dap_remaining=tongue)
    for ln, label in (("S", "south"), ("N", "north")):
        names = [b.name for b in res.meta.braces_ns if b.line == ln]
        geo = g.brace_ns[ln]
        e = _member_env(res, names, fr_k, 2, {"le_x": geo.length, "le_y": geo.length}, f.brace_ns, 1)
        _row(rows, "Knee braces", f"N-S brace, {label} posts ({f.brace_ns})", "compression / tension", e["combined bending and axial"].ratio, 1.0,
             "ratio", e["combined bending and axial"].combo, "NDS 3.6-3.9", f"length {geo.length:.0f} in")
        cmax, ccombo, _ = _max_force(res, names, "c")
        tmax, tcombo, _ = _max_force(res, names, "t")
        info.brace[ln] = P(pair_c=cmax, pair_t=tmax)
        # dapped end: the 2 in leaf carries the brace force off-centre
        holes = 1 if geo.top_along_brace else geo.n_top
        b_net = kbd - holes * hole
        ecc = tongue / 2  # the bolts hand the force to the rafter at the lap face: half the leaf thickness from the leaf's centre
        adj = timber.adjusted(f.brace_ns, 1.6)
        big, bcombo = (cmax, ccombo) if cmax > tmax else (tmax, tcombo)
        ratio = big / 2 / (tongue * b_net) / adj.ft + big / 2 * ecc / (b_net * tongue**2 / 6) / (adj.fb * adj.cfu)
        _row(rows, "Knee braces", f"N-S brace, {label} posts", "dapped end: axial force + bending from its eccentricity, net section", ratio, 1.0, "ratio", bcombo,
             "NDS 3.8, 3.9", f"leaf {tongue:g} x {kbd:g} in less {holes} hole(s), force taken at the lap face, {ecc:g} in off the leaf centre; tension value used for either sign")
        info.brace[ln].leaf_ratio_upper = big / 2 / (tongue * b_net) / adj.ft + big / 2 * (tongue / 2 + rt / 2) / (b_net * tongue**2 / 6) / (adj.fb * adj.cfu)
        # foot: one vertical row on the post centreline, double shear
        assert geo.end_dist_foot >= 7 * bolt_d and geo.edge_dist_foot >= 1.5 * bolt_d, "N-S brace foot bolt distances"
        assert pw / 2 >= 4 * bolt_d, "loaded edge distance in the post"
        cap = bolts(n_b, pw, kb, geo.angle_to_post, 0, True, 1.6, sp, e_post, 2 * ea(f.brace_ns))
        _row(rows, "Knee braces", f"N-S brace pair to {label} post", f"{n_b} x {bolt_d} in bolts, double shear, vertical row", max(cmax, tmax), cap, "lb",
             bcombo, "NDS 12.3, 11.3.6", f"force at {geo.angle_to_post:.0f} deg to the post grain; end distance in the brace {geo.end_dist_foot:.1f} in")
        # top: leaf to rafter, single shear
        n_t = geo.n_top
        assert geo.edge_dist_top >= 1.5 * bolt_d and geo.edge_dist_rafter >= 4 * bolt_d and geo.end_dist_top >= 3.5 * bolt_d, "N-S brace top bolt distances"
        cdelta = min(1.0, geo.end_dist_top / (7 * bolt_d))
        cap_c = bolts(n_t, rt, tongue, geo.angle_to_rafter, 0, False, 1.6, sp, ea(f.rafter), ea(f.brace_ns) * tongue / kb)
        _row(rows, "Knee braces", f"N-S brace to rafter, {label}", f"{n_t} x {bolt_d} in bolts, single shear (compression)", cmax / 2, cap_c, "lb",
             ccombo, "NDS 12.3", "the dap shoulder bearing on the rafter edge is not counted")
        _row(rows, "Knee braces", f"N-S brace to rafter, {label}", f"{n_t} x {bolt_d} in bolts, single shear (tension)", tmax / 2, cap_c * cdelta, "lb",
             tcombo, "NDS 12.3, 12.5.1", f"end distance {geo.end_dist_top:.1f} in, geometry factor {cdelta:.2f}")
    ke_t = timber.SECTIONS[f.brace_ew][0]
    blk_t = g.seat_block.thick
    bew = g.brace_ew
    assert min(bew.end_dist, bew.end_dist_top) >= 7 * bolt_d and bew.edge_dist >= 1.5 * bolt_d and bew.beam_edge_dist >= 4 * bolt_d, "E-W brace bolt distances"
    info.brace["EW"] = P()
    for ln, label in (("S", "south"), ("N", "north")):
        names = [b.name for b in res.meta.braces_ew if b.line == ln]
        ln_len = bew[ln].length
        e = _member_env(res, names, fr_k, 1, {"le_x": ln_len, "le_y": ln_len}, f.brace_ew, 1)
        _row(rows, "Knee braces", f"E-W brace, {label} line ({f.brace_ew})", "compression / tension", e["combined bending and axial"].ratio, 1.0, "ratio",
             e["combined bending and axial"].combo, "NDS 3.6-3.9", f"length {ln_len:.0f} in")
        cmax, ccombo, _ = _max_force(res, names, "c")
        tmax, tcombo, _ = _max_force(res, names, "t")
        info.brace["EW"][ln] = P(c=cmax, t=tmax)
        big, bc = (cmax, ccombo) if cmax > tmax else (tmax, tcombo)
        # foot: the brace is bolted to the foot block (one shear plane) and the block is bolted to the post (a second
        # plane) by the same two bolts plus two of its own, so the block cannot work loose and act as a mere spacer
        nfb = n_b + len(f.foot_block_bolts_in)
        gaps = sorted([*(o for o in f.foot_block_bolts_in), *((k - (n_b - 1) / 2) * sp for k in range(n_b))])
        gap_max = max(b_ - a_ for a_, b_ in itertools.pairwise(gaps))
        _row(rows, "Knee braces", f"E-W brace to foot block, {label} line", f"{n_b} x {bolt_d} in bolts, single shear", big,
             bolts(n_b, blk_t, ke_t, 45, 0, False, 1.6, sp, ea(f.seat_block, f.seat_block_plies), ea(f.brace_ew)), "lb", bc, "NDS 12.3",
             "same bolts continue through the post")
        _row(rows, "Knee braces", f"Foot block to post at the E-W brace, {label} line", f"{nfb} x {bolt_d} in bolts, single shear, vertical row", big,
             bolts(nfb, pw, blk_t, 45, 45, False, 1.6, gap_max, e_post, ea(f.seat_block, f.seat_block_plies)), "lb", bc, "NDS 12.3, 11.3.6",
             f"the two brace bolts and the block's own {len(f.foot_block_bolts_in)} bolts; brace force only")
        # the block itself: its grain is plumb and the brace's level component crosses it. Each brace bolt brings half of
        # that component into the block. All four bolts have the same stiffness at the block-to-post plane, so each takes a
        # quarter out again: the block carries a quarter between a brace bolt and the block's own bolt next to it.
        blk_d = timber.SECTIONS[f.seat_block][1]
        cap_blk = timber.connection_shear_allow(f.seat_block, 1.6, blk_d / 2, True, f.seat_block_plies)
        v_blk = big * math.sqrt(0.5) * (1 / n_b - 1 / nfb)
        info.brace["EW"][ln].block_upper = big * math.sqrt(0.5) / n_b / cap_blk
        _row(rows, "Splitting at bolted joints", f"Foot block at the E-W brace bolts, {label} line", f"shear across the block between a brace bolt and the block's own bolt, {nfb} bolts sharing equally",
             v_blk, cap_blk, "lb", bc, "NDS 3.4.3.3(a), applied by analogy",
             f"effective depth {blk_d / 2:.2f} in. If the brace bolts passed nothing to the post directly it would be {info.brace['EW'][ln].block_upper:.2f}: see assumptions.md")
        _row(rows, "Knee braces", f"E-W brace to beam, {label} line", f"{n_b} x {bolt_d} in bolts, single shear, row along the brace", big,
             bolts(n_b, g.beam_w, ke_t, 45, 0, False, 1.6, bew.top_spacing, ea(f.beam, f.beam_plies), ea(f.brace_ew)), "lb", bc, "NDS 12.3",
             f"one bolt above and one below the beam mid-depth, {bew.top_spacing:.2f} in apart along the brace")
        # the brace laps the face of block and beam: its force reaches them at that face, half a brace thickness off its axis
        worst_lap = (0.0, "")
        for nme in names:
            for cb in frame_combos:
                fo = res.forces[nme].by_combo[cb.name]
                for ax in (fo["c"], -fo["t"]):
                    chk = timber.member_check(f.brace_ew, 1, cb.cd, axial=ax, my=abs(ax) * ke_t / 2, le_x=ln_len, le_y=ln_len,
                                              net_factor=(timber.SECTIONS[f.brace_ew][1] - hole) / timber.SECTIONS[f.brace_ew][1])
                    if chk.ratio > worst_lap[0]:
                        worst_lap = (chk.ratio, cb.name)
        _row(rows, "Knee braces", f"E-W brace, {label} line", "lapped ends: axial force + bending from its eccentricity, net section", worst_lap[0], 1.0, "ratio",
             worst_lap[1], "NDS 3.9", f"force taken at the lap face, {ke_t / 2:g} in off the brace axis")
        # ... and twists the beam, which is three separate plies: each ply takes a third of the twist, added to the beam shear there
        bt_, bdp = timber.SECTIONS[f.beam]
        worst_tw = (0.0, "", 0.0)
        for bi in res.meta.braces_ew:
            if bi.line != ln:
                continue
            beam_name = f"B{ln}{bi.i if g.brace_ew.dirs[bi.i] > 0 else bi.i - 1}"
            for cb in frame_combos:
                fo = res.forces[bi.name].by_combo[cb.name]
                tq = max(fo["c"], fo["t"]) * math.sqrt(0.5) * g.beam_w / 2
                tau = tq / f.beam_plies * (3 + 1.8 * bt_ / bdp) / (bt_**2 * bdp) + 1.5 * res.shear_at(beam_name, f"KE{ln}{bi.i}_B", cb.name, "Fy") / (g.beam_w * bdp)
                r = tau / timber.adjusted(f.beam, cb.cd).fv
                if r > worst_tw[0]:
                    worst_tw = (r, cb.name, tq)
        _row(rows, "Knee braces", f"Beam at the E-W brace, {label} line", "twist from the brace on its face + shear, each ply on its own", worst_tw[0], 1.0, "ratio",
             worst_tw[1], "NDS 3.4; Saint-Venant torsion", f"twist {worst_tw[2]:.0f} lb-in: the brace's vertical force x {g.beam_w / 2:g} in from the lap face to the beam centre")
    assert bew.foot_block_end_dist >= 7 * bolt_d, "foot block bolts: end distance"

    # ---------------------------------------------------------------- post top connections
    # Each bent rafter is fastened to the post face with structural screws (ICC-ES ESR-2236 Table 3, with the spacing of
    # its Table 4A). Demand: half of the vector resultant at the post top, every combination. The screw shank is under
    # 1/4 in (ESR-2236 sections 3.2 and 4.1.3: a No. 14 wood screw), so NDS Table 11.3.3 gives a wet-service factor of 0.7
    # whether the green post stays wet or dries in place. With 0.4 the joint would not pass: see assumptions.md.
    rp_ = g.rafter_post
    assert rp_.edge_dist_rafter >= cn.sds_edge_in and rp_.edge_dist_post >= cn.sds_edge_in, "rafter-to-post screws: edge distance"
    assert rp_.end_dist_post >= cn.sds_end_in and rp_.min_pair >= cn.sds_spacing_in - 1e-9, "rafter-to-post screws: end distance and spacing"
    assert rp_.penetration >= rt and abs(rt - 1.5) < 1e-9 and cn.sds_shank_dia_in < 0.25, "ESR-2236 Table 3 conditions"
    cases, cases_cc, cases_rot = [], [], []
    rot_cc, slip_lb = 0.0, 0.0
    gamma_s = timber.slip_modulus(cn.sds_shank_dia_in)
    for q in res.meta.posts:
        for cb in res.combos:
            _, fy, fz = res.joints[q.name][cb.name].top  # force of the rafters on the post: +z lifts the post
            case = (math.hypot(fy, fz) / 2, rp_.n * cn.sds_wood_lateral_lb * cb.cd * wet.screw, cb.name,
                    f"post {q.name}: {math.hypot(fy, fz):.0f} lb on the pair ({abs(fy):.0f} lb sideways, {abs(fz):.0f} lb vertical)")
            def screw_max(k_, fy=fy, fz=fz):  # worst screw: direct share plus the rotation term, either sense
                return max(math.hypot(fy / 2 / rp_.n - sg * k_ * (b_ - rp_.centroid[1]), fz / 2 / rp_.n + sg * k_ * (a_ - rp_.centroid[0]))
                           for a_, b_ in rp_.offsets for sg in (-1, 1))
            if cb.kind != "frame":
                cases_cc.append(case)
                rot_cc = max(rot_cc, screw_max(gamma_s * res.top_rotation[q.name][cb.name]) / (cn.sds_wood_lateral_lb * cb.cd * wet.screw))
                continue
            cases.append(case)
            slip_lb = max(slip_lb, screw_max(gamma_s * info.slip_rotation[q.line]))
            # the screw group is tight and resists the small rotation between rafter and post that the pinned model allows:
            # moment = slip modulus x polar second moment x rotation. Each screw: its direct share plus a force square to its
            # radius from the centroid of the group, added as vectors, for either sense of rotation; the worst screw governs.
            k_rot = gamma_s * res.top_rotation[q.name][cb.name]
            f_far = screw_max(k_rot)
            cases_rot.append((f_far, cn.sds_wood_lateral_lb * cb.cd * wet.screw, cb.name,
                              f"post {q.name}: {case[0] / rp_.n:.0f} lb direct, up to {k_rot * rp_.r_max:.0f} lb more from a rotation of {res.top_rotation[q.name][cb.name]:.4f} rad"))
    dmd, cap, combo, note = worst(cases)
    _row(rows, "Post connections", "Bent rafter to post", f"{rp_.n} x {f.rafter_post_screw} screws in each rafter, single shear", dmd, cap, "lb", combo,
         "ICC-ES ESR-2236 Table 3 x wet-service 0.7", note + f"; {cn.sds_wood_lateral_lb} lb reference value per screw; bearing of these rafters on the beam is not counted")
    info.post_top = P(v=dmd, n=rp_.n, cap=cap, ratio_at_04=dmd / cap * wet.screw / wet.bolt_two_rows_green)
    dmd, cap, combo, note = worst(cases_cc)
    _row(rows, "Post connections", "Bent rafter to post", f"the same {rp_.n} screws with component wind pressure on the whole roof at once (upper bound)", dmd, cap, "lb", combo,
         "ICC-ES ESR-2236 Table 3 x wet-service 0.7", note + "; the true force lies between this row and the one above")
    dmd, cap, combo, note = worst(cases_rot)
    _row(rows, "Post connections", "Bent rafter to post", "worst screw: direct force + moment the tight screw group attracts (elastic estimate)", dmd, cap, "lb", combo,
         "ESR-2236 Table 3; NDS 11.3.6 slip modulus", note + f"; group polar second moment {rp_.polar:.0f} in2, farthest screw {rp_.r_max:.2f} in; main-frame wind (with component pressure on the whole roof the same estimate gives {rot_cc:.2f}); bolt-hole slip in the braces would add to the rotation: see assumptions.md")
    info.post_top.rot_ratio = dmd / cap
    # what the same linear estimate gives if the play in the brace bolt holes is taken up before the braces bear (not a row:
    # the screws yield long before that and the braces then carry the load; recorded for the engineer in assumptions.md)
    info.post_top.slip_rot_lb = gamma_s * max(info.slip_rotation.values()) * rp_.r_max
    info.post_top.slip_total_lb = slip_lb          # the same with the screw's direct share added as a vector
    info.post_top.rot_ratio_cc = rot_cc            # the worst-screw estimate under the component-pressure loading
    info.post_top.ratio_at_04_rot = info.post_top.rot_ratio * wet.screw / wet.bolt_two_rows_green
    info.post_top.screw_allow_lb = cn.sds_wood_lateral_lb * 1.6 * wet.screw
    info.post_top.ratio_at_04_cc = worst(cases_cc)[0] / worst(cases_cc)[1] * wet.screw / wet.bolt_two_rows_green

    # beam to post: seat block for download, beam bolts for uplift and for east-west shear, a strap across each butt joint
    bd_ = f.beam_bolt_dia_in
    nb = f.beam_bolts_per_end
    ends = res.beam_ends

    def tension(be, cn_):  # pull of one beam end away from its joint: a beam lying west of the post pulls the post west
        fx = be.by_combo[cn_].force[0]
        return -fx if be.side == "W" else fx

    for interior, label in ((True, "interior post (2 beam ends)"), (False, "end post (1 beam end)")):
        posts_ = [q for q in res.meta.posts if q.interior == interior]
        end_dist = g.beam_bolt_end_dist_interior if interior else g.beam_end_ext
        assert end_dist >= 2 * bd_, "beam-end bolts closer than 2D to the end of the beam"
        c_delta = min(1.0, end_dist / (4 * bd_))
        up_cases, ew_cases, dn_cases, blk_cases, pull_cases = [], [], [], [], []
        for q in posts_:
            n = q.name
            for cb in frame_combos:
                fx, fy, fz = res.joints[n][cb.name].beam  # force of the beam line on the post
                for lk in q.beam_links:  # each beam end on its own bolts
                    _ex, ey, ez = ends[lk].by_combo[cb.name].force
                    if ez > 0:  # uplift, loaded across the beam grain
                        cap = bolts(nb, pw, g.beam_w, 0, 90, False, cb.cd, f.beam_bolt_spacing_in, e_post, ea(f.beam, f.beam_plies), c_delta, bd_)
                        up_cases.append((ez, cap, cb.name, f"beam end {lk[2:]}"))
                    away = ey if q.line == "S" else -ey  # beam end pushed away from the post face
                    if away > 0:
                        washer = (3.0**2 - math.pi * (bd_ + HOLE) ** 2 / 4) * timber.adjusted(f.post, 1.0).fc_perp
                        pull_cases.append((away, washer * nb, cb.name, f"beam end {lk[2:]}"))
                # east-west: one row of bolts, the one that bears away from its own beam end. It carries the net force
                # of the beam line on the post (the strap passes a pulling end's force to its neighbour), and never
                # less than the push of either end on its own
                push = max([0.0] + [-tension(ends[lk], cb.name) for lk in q.beam_links]) if interior else 0.0
                ew = max(abs(fx), push)
                up_share = max([0.0] + [ends[lk].by_combo[cb.name].force[2] for lk in q.beam_links])
                cap = bolts(nb, pw, g.beam_w, 90, 0, False, cb.cd, f.beam_bolt_spacing_in, e_post, ea(f.beam, f.beam_plies), c_delta, bd_)
                ew_cases.append((math.hypot(ew, up_share), cap, cb.name, f"post {n}"))
                if fz < 0:
                    dn_cases.append((-fz / (g.beam_w * g.seat_block.width), timber.adjusted(f.beam, 1.0).fc_perp, cb.name, f"post {n}"))
                    nsb = len(f.seat_block_bolts_in)
                    cap = bolts(nsb, pw, blk_t, 0, 0, False, cb.cd, abs(f.seat_block_bolts_in[1] - f.seat_block_bolts_in[0]), e_post,
                                ea(f.seat_block, f.seat_block_plies))
                    blk_cases.append((-fz, cap, cb.name, f"post {n}"))
        if up_cases:
            dmd, cap, combo, note = worst(up_cases)
            _row(rows, "Post connections", f"Beam to {label}", f"{nb} x {bd_} in bolts per beam end, uplift", dmd, cap, "lb", combo, "NDS 12.3, 12.5.1",
                 f"{note}; end distance in the beam {end_dist:.2f} in, geometry factor {c_delta:.2f}")
        dmd, cap, combo, note = worst(ew_cases)
        _row(rows, "Post connections", f"Beam to {label}", f"{nb} x {bd_} in bolts, east-west shear with its share of uplift", dmd, cap, "lb", combo,
             "NDS 12.3, 12.5.1", f"{note}; one row of bolts counted, geometry factor {c_delta:.2f}; capacity for load across the post grain used for the resultant")
        dmd, cap, combo, note = worst(dn_cases)
        _row(rows, "Post connections", f"Beam on seat block, {label}", "bearing perpendicular to grain", dmd, cap, "psi", combo, "NDS 3.10", note)
        dmd, cap, combo, note = worst(blk_cases)
        _row(rows, "Post connections", f"Seat block to {label}", f"{len(f.seat_block_bolts_in)} x {bolt_d} in bolts, single shear, vertical row", dmd, cap, "lb", combo,
             "NDS 12.3, 11.3.6", f"{note}; all of the beam reaction on these bolts, parallel to grain in block and post")
        if pull_cases:
            dmd, cap, combo, note = worst(pull_cases)
            _row(rows, "Post connections", f"Beam to {label}", f"beam end pulled off the post face: bearing under {nb} x 3 in plate washers", dmd, cap, "lb", combo, "NDS 3.10", note)
    # strap across each butt joint: a beam end that is pulled away from the joint (it anchors its own east-west brace)
    # cannot bear on bolts that are only 2.5 diameters from its end, so the strap carries all of its pull to the next beam
    t_cases = [(tension(be, cb.name), min(cn.strap_steel_lb, cn.strap_nails_per_side * cn.strap_nail_lb * wet.nail), cb.name, f"beam end {lk[2:]}")
               for lk, be in ends.items() if be.interior for cb in frame_combos]
    dmd, cap, combo, note = worst(t_cases)
    _row(rows, "Post connections", f"Beam splice strap ({cn.strap})", f"tension across the butt joint, {cn.strap_nails_per_side} x 10d nails each side", dmd, cap, "lb", combo,
         "ICC-ES ESR-2105 Table 3; nail value x wet-service 0.7", f"{note}; the whole pull of one beam end; steel limit {cn.strap_steel_lb} lb")
    info.strap = P(tension=dmd, combo=combo)
    # the strap is on the outer ply and the bolts work at the inner ply: screws inside the strap length carry the pull
    # across each of the two ply interfaces (outer-face screws for the outer interface, inner-face screws for the inner one)
    npi = g.ply_screws_per_interface
    _row(rows, "Post connections", "Beam plies at a butt joint", f"{npi} x {f.rafter_post_screw} screws across each ply interface, the whole strap pull", dmd,
         npi * cn.sds_wood_lateral_lb * 1.6 * wet.screw, "lb", combo, "ICC-ES ESR-2236 Table 3 x wet-service 0.7",
         "each screw counted for the interface nearest its head only; load along the grain")

    # ---------------------------------------------------------------- splitting where bolts load a member across its grain
    # NDS 3.4.3.3: the shear in the member beside the joint is carried only by the wood between the loaded edge and the
    # farthest bolt (the effective depth), with a further reduction within five member depths of the member's end.
    for ln, label in (("S", "South"), ("N", "North")):
        posts_ = [q for q in res.meta.posts if q.line == ln]
        geo = g.brace_ns[ln]
        engaged = min(1.0, 2 * rp_.penetration / pw)  # the screws reach 3 in in from each face: only that width of the post is counted
        split_row(f"{label} post at the rafter screws", "north-south shear in the post",
                  [(c_[0], c_[1] * engaged, c_[2], c_[3]) for c_ in (split(q.name, q.top, "Fz", f.post, rp_.de_post, True) for q in posts_)],
                  rp_.de_post, True, f"; screw lines {max(rp_.columns):g} in either side of the post centreline; width counted {2 * rp_.penetration:g} in, the depth the screws reach from the two faces "
                  "(the rule is written for bolts and lag screws; applied here as well)")
        near = geo.post_top_dist < 5 * pw
        split_row(f"{label} post at the N-S brace bolts", "north-south shear in the post", [split(q.name, f"{q.name}_KN", "Fz", f.post, pw / 2, near) for q in posts_],
                  pw / 2, near, f"; {geo.post_top_dist:.0f} in below the post top")
        z_top = g.z_post_s_top_low if ln == "S" else g.z_post_n_top_low
        zb_mid = (g.z_beam_s_top if ln == "S" else g.z_beam_n_top) - g.beam_d / 2
        near = z_top - (zb_mid + f.beam_bolt_spacing_in * (nb - 1) / 2) < 5 * pw
        for interior, lab2, de in ((True, "interior", pw / 2 + g.beam_bolt_end_dist_interior), (False, "end", pw / 2)):
            split_row(f"{label} post at the beam bolts ({lab2} posts)", "east-west shear in the post",
                      [split(q.name, f"{q.name}_B", "Fy", f.post, de, near) for q in posts_ if q.interior == interior], de, near,
                      "; the row that bears away from its beam end" if interior else "")
        zf = g.brace_ew[ln].z_post
        near = min(z_top - (zf + max(f.foot_block_bolts_in)), zf + min(f.foot_block_bolts_in) - g.z_post_bot) < 5 * pw
        split_row(f"{label} post at the foot block bolts", "east-west shear in the post", [split(q.name, f"{q.name}_KE", "Fy", f.post, pw / 2, near) for q in posts_],
                  pw / 2, near)
        u_post = (g.y_post_s if ln == "S" else g.y_post_n) / c
        near = min(u_post, f.rafter_length_in - u_post) - pw / 2 < 5 * rd
        # the loaded edge of the rafter is the one the post pushes it toward: the top edge under load pressing down, the bottom edge in uplift
        for up_, de_r, lab3 in ((True, rp_.de_rafter_up, "pushed up by the post"), (False, rp_.de_rafter_down, "held down by the post (uplift)")):
            cases_r = []
            for q in posts_:
                for cb in frame_combos:
                    _, fy_, fz_ = res.joints[q.name][cb.name].top
                    if (fy_ * s - fz_ * c > 0) == up_:  # force of the post on the rafters, square to the rafter, toward its top edge
                        cases_r.append((res.shear_at(f"RB{q.i}", q.top, cb.name, "Fy") * 0.5, timber.connection_shear_allow(f.rafter, cb.cd, de_r, near), cb.name, f"RB{q.i}"))
            if cases_r:
                split_row(f"Bent rafter at the {label.lower()} post screws, {lab3}", "shear in each rafter of the pair", cases_r, de_r, near)
        near = geo.rafter_end_dist < 5 * rd
        split_row(f"Bent rafter at the {label.lower()} N-S brace bolts", "shear in each rafter of the pair",
                  [split(f"RB{q.i}", f"KN{ln}{q.i}_R", "Fy", f.rafter, geo.de_rafter, near, 0.5) for q in posts_], geo.de_rafter, near,
                  f"; nearest bolt {geo.rafter_end_dist:.1f} in from the rafter end")
        for interior, lab2 in ((True, "interior"), (False, "end")):
            dist = g.brace_ew[ln].drop - sp * (n_b - 1) / 2 + (0.0 if interior else g.beam_end_ext)
            near = dist < 5 * g.beam_d
            split_row(f"{label} beam at the E-W brace bolts ({lab2} posts)", "shear in the beam",
                      [split(f"B{ln}{q.i if g.brace_ew.dirs[q.i] > 0 else q.i - 1}", f"KE{ln}{q.i}_B", "Fy", f.beam, bew.de_beam, near, 1.0, f.beam_plies)
                       for q in posts_ if q.interior == interior], bew.de_beam, near, f"; nearest bolt {dist:.1f} in from the beam end")
    # beam ends held down by their bolts in uplift
    de_b = g.beam_d / 2 + f.beam_bolt_spacing_in * (nb - 1) / 2
    cases = [(be.by_combo[cb.name].force[2], timber.connection_shear_allow(f.beam, cb.cd, de_b, True, f.beam_plies), cb.name, f"beam end {lk[2:]}")
             for lk, be in ends.items() for cb in frame_combos]
    split_row("Beam end at its bolts", "uplift on the beam end", cases, de_b, True)

    # ---------------------------------------------------------------- post bases and piers
    be = _base_env(cn, res)
    pe = _base_env(cn, res, "pier_reactions")
    _row(rows, "Post bases and piers", f.post_base, "uplift + lateral interaction, pinned-base model", be.inter[0], 1.0, "ratio", be.inter[1],
         "ICC-ES ESR-3050, wet service", "straight-line sum of the axial share (uplift or download, whichever is larger) and resultant shear")
    _row(rows, "Post bases and piers", f.post_base, "download", be.down[0], cn.mpb_download_lb, "lb", be.down[1], "ICC-ES ESR-3050, wet service")
    info.base_pinned = be
    # twist about the post axis (the east-west brace sits off the post centreline). ESR-3050 has no torsion value, so this is
    # mechanics on the base's own screws: twist and shear along the steel, uplift up the post, as one resultant per screw.
    info.base_twist_lbft = max(v for cb in frame_combos for v in res.base_twist[cb.name].values()) / 12
    tw = (0.0, 0.0, "", 0.0)
    for cb in frame_combos:
        for b_, (rx, ry, rz, _mx, _mz) in res.base_reactions[cb.name].items():
            t_ = res.base_twist[cb.name][b_]
            per = math.hypot(t_ / (cn.mpb_screws * pw / 2) + math.hypot(rx, rz) / cn.mpb_screws, max(-ry, 0) / cn.mpb_screws)
            cap_s = cn.sds_lateral_lb * cb.cd * wet.screw
            if per / cap_s > tw[0]:
                tw = (per / cap_s, per, cb.name, t_, cap_s)
    _row(rows, "Post bases and piers", f.post_base, "twist about the post axis + shear + uplift, per screw (by mechanics, not a published rating)", tw[1], tw[4], "lb",
         tw[2], "ICC-ES ESR-2236 Table 2 x wet-service 0.7", f"twist {tw[3] / 12:.0f} lb-ft in the governing combination (shear and uplift decide it); the largest twist in any combination is in assumptions.md; "
         f"shared by {cn.mpb_screws} screws at {pw / 2:g} in from the post axis; ESR-3050 gives no torsion value")
    if with_spring_model:
        # the base's published stiffness, unreduced: a green post is tight in the sleeve, and the stiffer base attracts more moment
        res2 = frame.analyze(p, g, base_spring=True, post_j_factor=post_j)
        be2 = _base_env(cn, res2)
        _row(rows, "Post bases and piers", f.post_base, "uplift + lateral + moment interaction, spring-base model", be2.inter[0], 1.0, "ratio",
             be2.inter[1], "ICC-ES ESR-3050 Table 11, wet service", f"largest base moment {be2.moment[0]:.0f} lb-ft (resultant) with the full published rotational stiffness; "
             "straight-line sum of the axial share (uplift or download, whichever is larger), resultant shear and resultant moment: this design's reading, "
             "ESR-3050 gives no rule. Assumes every knee-brace joint is tight and rigid; the estimates with play in the brace bolt holes (above 1.00) and the stricter readings are in assumptions.md")
        info.base_spring = be2
        pe2 = _base_env(cn, res2, "pier_reactions")
        info.drift_spring = drift_spring
        spring = res2
        # stricter readings, reported for the engineer and not used as limits: each direction as its own term, and the
        # twist share of the base's screws added on top (no published rule covers either)
        each, with_tw = 0.0, 0.0
        for cb in frame_combos:
            for b_, react in res2.base_reactions[cb.name].items():
                e_ = _base_inter_each_way(cn, *react)
                t_u = max(res.base_twist[cb.name][b_], res2.base_twist[cb.name][b_]) / (cn.mpb_screws * pw / 2) / (cn.sds_lateral_lb * cb.cd * wet.screw)
                each, with_tw = max(each, e_), max(with_tw, e_ + t_u)
        info.base_strict = P(each_way=each, with_twist=with_tw)
    pr = foundation.pier(p, g)
    fd = p.foundation
    _row(rows, "Post bases and piers", "Concrete pier", "uplift vs 0.6 x pier weight + skin friction", pe.uplift[0], 0.6 * pr.weight_lb + pr.friction_lb,
         "lb", pe.uplift[1], "IBC Table 1806.2 cohesion (below the 1/6-of-bearing limit of IBC 1810.3.3.1.4)", f"0.6D on the post is already in the combination; pier {pr.weight_lb:.0f} lb; ground water at grade would make this about 0.84")
    _row(rows, "Post bases and piers", "Concrete pier", "bearing + skin friction, wind combination", pe.down[0] + pr.net_weight_lb, pr.bearing_lb + pr.friction_lb,
         "lb", pe.down[1], "IBC Table 1806.2")
    ds_max = max(max(v[1] for v in res.pier_reactions[n].values()) for n in ("D+S", "D+Lr"))
    _row(rows, "Post bases and piers", "Concrete pier", "end bearing only, D+S", (ds_max + pr.net_weight_lb) / pr.area_ft2, fd.soil_bearing_psf, "psf",
         "D+S", "IBC Table 1806.2")
    d_req = foundation.embedment_required_ft(pe.shear[0], g.z_pier_top / 12, pr.dia_ft, fd.soil_lateral_psf_per_ft)
    _row(rows, "Post bases and piers", "Concrete pier", "embedment for base shear (pinned-base model)", d_req, pr.depth_ft, "ft", pe.shear[1],
         "IBC 1807.3.2.1, 1806.3.4")
    info.pier = pr
    info.embed_req_ft = d_req
    info.embed_req_single_ft = foundation.embedment_required_ft(pe.shear[0], g.z_pier_top / 12, pr.dia_ft, fd.soil_lateral_psf_per_ft, doubled=False)
    if with_spring_model:
        sh2, mo2 = pe2.shear[0], pe2.moment[0]
        d2 = foundation.embedment_required_ft(sh2, g.z_pier_top / 12 + mo2 / max(sh2, 1), pr.dia_ft, fd.soil_lateral_psf_per_ft)
        _row(rows, "Post bases and piers", "Concrete pier", "embedment for base shear + moment (spring-base model)", d2, pr.depth_ft, "ft",
             pe2.shear[1], "IBC 1807.3.2.1, 1806.3.4", "maximum shear and maximum moment taken together")
        info.embed_req_spring_ft = d2
        info.embed_req_spring_single_ft = foundation.embedment_required_ft(sh2, g.z_pier_top / 12 + mo2 / max(sh2, 1), pr.dia_ft, fd.soil_lateral_psf_per_ft, doubled=False)
    _row(rows, "Post bases and piers", "Concrete pier", "depth below frost line", p.design_criteria.frost_depth_in, fd.pier_depth_in, "in", "",
         "Greene County frost depth")
    _row(rows, "Post bases and piers", "Concrete pier", f"side cover for {f.post_base}", pw + 2 * cn.mpb_side_cover_in, fd.pier_dia_in, "in", "", "ESR-3050 Table 11 fn 4")
    _row(rows, "Post bases and piers", "Concrete pier", "diameter to contain the reinforced pedestal", cn.mpb_pedestal_square_in * math.sqrt(2), fd.pier_dia_in,
         "in", "", "ESR-3050 Fig. 11A", f"{cn.mpb_pedestal_square_in} in square minimum, measured on its diagonal")
    cage_diag = fd.rebar_cage_square_in * math.sqrt(2)
    _row(rows, "Post bases and piers", "Concrete pier", "cover to the corner bars of the tie cage", fd.rebar_cover_in, (fd.pier_dia_in - cage_diag) / 2,
         "in", "", "ACI 318 20.5.1.3 (cast against earth)")

    # ---------------------------------------------------------------- totals
    wt = sum(v[1] for v in res.pier_reactions["D"].values())
    seis = loads.seismic(p, wt)
    info.weight_lb = wt
    info.seismic = seis
    info.wind_base_shear_asd = max(abs(r.horizontal_lb) for r in loads.summary(p, g).resultants)
    info.reactions = res.pier_reactions
    return P(p=p, g=g, wind=w, snow=sn, dead=dl, rows=rows, info=info, defl=res.defl, max_ratio=max(r.ratio for r in rows), fe=res,
             spring=spring if with_spring_model else None)
