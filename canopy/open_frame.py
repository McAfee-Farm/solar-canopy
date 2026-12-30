"""The centred open timber frame of the comparison study: three open bays and an east-west passage, with beams, braces and
posts in one plane per line, joined by purpose-made steel (design/open_frame.toml).

Why it exists: the frames before it stand up east-west only if the post bases resist twist, for which no maker gives a
rating. Here nothing sits beside the posts, so the wind does not twist them, and knee braces in both directions make
the frame stable on bases that are plain hinges, free to turn about every axis. Everything is therefore checked with
the bases giving no help at all, and again with the help they might give, because a base that holds also attracts moment.

This is a concept with first calculations, not a design: `NOT_CHECKED` lists what is missing. Allowable stress design,
NDS 2018 for the timber (dowel equations with steel side plates), AISC 360 allowable strengths for the plates.
"""

from __future__ import annotations

import itertools
import math

from . import buckling, design, frame, geometry, timber
from .params import ROOT, P

STEEL_FILE = ROOT / "design" / "open_frame.toml"
STEEL_PCI = 0.2836  # lb per cubic inch
OMEGA_BEND, OMEGA_TENSION = 1.67, 2.0
HOLE = 1 / 16

# The support and stiffness assumptions every row is checked against; the worst counts. J: share of the posts' solid torsional stiffness.
RUNS = {
    "hinge, solid posts": {"j": 1.0},
    "hinge, checked posts": {"j": "sway"},
    "hinge, checked posts, rafters grip the posts sideways": {"j": "sway", "model.rafter_weak_axis_factor": 1.0},
    "base plates hold east-west": {"j": 1.0, "model.base_ew_spring_lbin_per_rad": 12.0e6},
    "base fixed east-west": {"j": 1.0, "model.base_ew_spring_lbin_per_rad": 1.0e9},
}

PLAY_ELSEWHERE_IN = 0.125  # sway: play beyond the ends of the braces (the sleeve's oversize hole, the hangers' bolts)

NOT_CHECKED = [
    "welds, and local bending and buckling of plates beyond the rows listed",
    "anchor rods: development into the pier's cage and concrete breakout",
    "wear or rust seizing the rocking base",
    "retightening: the nuts between the hangers and the beam ends of an interior post are out of reach once the beams are in, and a green 8x8 shrinks about 0.3 in",
    "size tolerance of the timber: shims are needed where a brace is narrower than its post (1/8 in of gap a side costs about 8 % of the bolts' value there)",
    "sharing of load between the four plies of a bent rafter, and between two bolts in one joint (equal shares are assumed; the figure for one bolt alone is given at the post head)",
    "the bolts' clamping of green timber, tolerances, bolt access, drainage of the sleeve and the shoe, and galvanized steel against copper-treated timber",
    "the rafter seats, ties and rails of the roof: borrowed from `c_wide96`, not run on this frame",
    "lifting and temporary bracing: the frame is not stable until its braces and rafters are bolted",
]


steel = geometry.open_steel


def _cd_cm(cd: float) -> float:
    return cd * timber.materials().wet_service.bolt


def analyses(p: P, g: P) -> list[tuple[str, P]]:
    from . import params

    out = []
    for tag, o in RUNS.items():
        q = params.P(p)
        q.model = params.P({**p.model, **{k.split(".")[1]: v for k, v in o.items() if k.startswith("model.")}})
        assert q.model.base_twist_free and q.model.ew_system == "centred"
        j = p.design_criteria.post_torsion_sway_factor if o["j"] == "sway" else o["j"]
        out.append((tag, frame.analyze(q, g, post_j_factor=j)))
    return out


class Rows:
    """Worst demand over capacity per check, with the combination, member and run it comes from."""

    def __init__(self):
        self.best: dict[tuple, dict] = {}

    def put(self, group, item, check, demand, capacity, unit, combo, where, run, ref="", note=""):
        ratio = float(demand) / float(capacity)
        key = (group, item, check)
        if key not in self.best or ratio > self.best[key]["ratio"]:
            self.best[key] = {"group": group, "item": item, "check": check, "demand": float(demand), "capacity": float(capacity), "unit": unit, "ratio": ratio,
                              "combo": combo, "where": where, "run": run, "ref": ref, "note": note}

    def list(self) -> list[dict]:
        return list(self.best.values())


def member_rows(p: P, g: P, r: P, tag: str, rows: Rows) -> None:
    f = p.frame
    mo = frame.model_options(p)
    pw, rd = g.post_w, g.rafter_d
    hole = f.brace_bolt_dia_in + HOLE
    nf = (pw - hole) / pw
    held = buckling.post_lengths(p, g)
    rail_gap = max(b - a for a, b in itertools.pairwise(g.rail_u))

    def env(item, names, kinds, divide, kw, sec, plies, ref, variants=({},), note=""):
        for kind, e in design._member_env(r, names, kinds, divide, kw, sec, plies, variants=variants).items():
            rows.put("Members", item, kind, e.ratio, 1.0, "ratio", e.combo, e.member, tag, ref, note)

    for ln, word in (("S", "South"), ("N", "North")):
        names = [q.name for q in r.meta.posts if q.line == ln]
        le_ew, le_ns = held[ln]
        env(f"{word} post {f.post}", names, ("frame",), 1, {"le_x": le_ew, "le_y": le_ns, "net_factor": 2 * nf - 1}, f.post, 1, "NDS 3.9",
            ({"net_sx": nf, "net_sy": nf},), f"holes both ways taken in one section (NDS 3.1.2); buckling lengths by plane-frame analysis, {le_ew:.0f} in east-west, {le_ns:.0f} in north-south")
        ln_b = g.brace_ns[ln].length
        env(f"{word} north-south brace {f.brace_ns}", [q.name for q in r.meta.braces_ns if q.line == ln], ("frame",), 1, {"le_x": ln_b, "le_y": ln_b, "net_factor": nf}, f.brace_ns, 1, "NDS 3.9")
        for cb in r.combos:
            if cb.kind != "frame":
                continue
            for name in names:
                tau = timber.torsion_stress(f.post, r.joints[name][cb.name].torque)
                fv = 1.5 * r.forces[name].by_combo[cb.name]["v"] / (pw * pw * nf)
                rows.put("Members", f"{word} post {f.post}", "shear and torsion together", tau + fv, timber.adjusted(f.post, cb.cd).fv, "psi", cb.name, name, tag, "NDS 3.4; Roark",
                         "torsion judged on the shear value: NDS gives none for torsion")
    kw = {"lu_x": g.rafter_lu, "le_x": g.span_rafter, "le_y": rail_gap}
    n = mo.bent_rafter_plies
    env(f"Bent rafter, each of {n} {f.rafter}", [q.name for q in r.meta.rafters if q.bent], ("frame",), n, dict(kw, net_factor=(rd - hole) / rd), f.rafter, 1, "NDS 3.9",
        note="equal shares between the plies")
    env(f"Field rafter {f.rafter}", [q.name for q in r.meta.rafters if not q.bent], ("frame", "cc"), 1, dict(kw, net_factor=1.0), f.rafter, 1, "NDS 3.9")
    env(f"Beam {f.beam_plies}-{f.beam}", [q.name for q in r.meta.beams], ("frame", "cc"), 1, {"lu_x": g.rafter_spacing_max, "le_x": f.bay_in, "le_y": g.rafter_spacing_max, "cr": 1.15}, f.beam, f.beam_plies,
        "NDS 3.9, Cr 4.3.9")


def joint_rows(p: P, g: P, r: P, tag: str, rows: Rows, st: P) -> None:
    """Timber and bolts at the steel parts. Forces come from the same combination and the same end of the member."""
    f = p.frame
    mo = frame.model_options(p)
    d, wet = st.steel.bolt_dia_in, timber.adjusted
    pw, n_ply = g.post_w, mo.bent_rafter_plies
    rb = timber.SECTIONS[f.rafter][0] * n_ply / 2  # timber on one side of the post
    perp_post = wet(f.post, 1.0).fc_perp
    perp_beam = wet(f.beam, 1.0).fc_perp
    tilt = p.layout.tilt_deg
    fb_steel = st.steel.fy_psi / OMEGA_BEND

    def plate_m(width, t):  # allowable moment of a flat plate, lb-in
        return fb_steel * width * t**2 / 4
    nsb, ewb, hg, hd, ba = st.ns_brace, st.ew_brace, st.hanger, st.head, st.base
    z = timber.bolt_z_steel

    def z1(dia, wood, plate, angle, plates):
        return float(z(dia, wood, plate, angle, plates).z)

    zc = {}  # reference values that do not depend on the combination
    zc["base"] = z1(ba.bolt_dia_in, pw, ba.side_plate_t_in, 0, "both sides")
    zc["head_post"] = z1(hd.bolt_dia_in, pw, hd.plate_t_in, 0, "both sides")
    t_ns = timber.SECTIONS[f.brace_ns][0]
    zc["ns_brace"] = z1(d, t_ns, nsb.plate_t_in, 0, "both sides")
    zc["ew_beam"] = z1(d, g.beam_w, ewb.saddle_t_in, 45, "both sides")
    zc["ns_post"] = z1(d, pw, nsb.back_plate_t_in, 0, "one side")
    zc["ew_post"] = z1(d, pw, ewb.back_plate_t_in, 0, "one side")
    zc["hang_post"] = z1(d, pw, hg.back_plate_t_in, 0, "one side")
    end_factor = min(1.0, hg.bolt_from_beam_end_in / (7 * d))  # NDS 12.5.1: full value of softwood in tension at 7 diameters
    washer = hg.washer_in**2 - math.pi * (d + HOLE) ** 2 / 4  # bearing area of a plate washer
    whit = 2 * math.tan(math.radians(30)) * nsb.brace_bolt_spacing_in * (nsb.bolts_in_brace - 1)  # width of brace plate that works behind the bolts
    tube_foot = ewb.tube_deep_in / math.sqrt(0.5)  # height of the tubes' cut ends on the post plate
    tube_mid = (ewb.slot_in + ewb.tube_wide_in) / 2  # centreline of the brace to the middle of a tube
    for cb in r.combos:
        if cb.kind != "frame":
            continue
        k = _cd_cm(cb.cd)
        # ---- rocking base: reactions act on the post from below
        for post in r.meta.posts:
            b = post.base
            rx, ry, rz, _mx, mz = (float(v) for v in r.reactions[cb.name][b])
            up, down = max(-ry, 0.0), max(ry, 0.0)
            g_ = "Post base (rocking shoe)"
            rows.put(g_, "Bolt through the post", "uplift, along the grain", up, zc["base"] * k, "lb", cb.name, b, tag, "NDS 12.3.1", f"end distance {ba.bolt_above_post_end_in:g} in = 7 diameters")
            rows.put(g_, "Post on the bar", "end-grain bearing", down / (ba.bar_w_in * pw), wet(f.post, cb.cd).fc, "psi", cb.name, b, tag, "NDS 3.10.1")
            rows.put(g_, "Stop on the post's face", "north-south shear in bearing across the grain", abs(rz) / (ba.lip_bearing_h_in * pw), perp_post, "psi", cb.name, b, tag, "NDS 3.10.2")
            rows.put(g_, "Side plate on the post's face", "east-west shear in bearing across the grain", abs(rx) / (ba.lip_bearing_h_in * pw), perp_post, "psi", cb.name, b, tag, "NDS 3.10.2")
            turn = abs(float(r.model.nodes[b].RX[cb.name]))
            rows.put(g_, "Stops", "lean of the post against the room it has to rock", turn * ba.lip_h_in, ba.lip_clear_in, "in", cb.name, b, tag, "", "above 1.00 the shoe would start to hold the post")
            m_lip = abs(rz) * (ba.bar_h_in + ba.lip_h_in - ba.lip_bearing_h_in / 2)
            rows.put(g_, "Stop", "bending at its weld", m_lip, fb_steel * pw * ba.lip_t_in**2 / 4, "lb-in", cb.name, b, tag, "AISC 360 F11")
            lever = pw + ba.side_plate_t_in
            t_side = max(up / 2 + abs(mz) / lever, 0.0)  # one side plate in tension; mz only where the plates hold the post east-west
            rows.put(g_, "Base plate", "bending between side plate and anchors", t_side * ba.anchor_beyond_side_plate_in, fb_steel * ba.base_plate_ns_in * ba.base_plate_t_in**2 / 4, "lb-in", cb.name, b, tag, "AISC 360 F11")
            arm = lever + 2 * ba.anchor_beyond_side_plate_in
            m_rock = down * ba.bar_w_in / 2  # the download can sit at the edge of the bar
            area = math.pi * st.steel.anchor_dia_in**2 / 4
            t_anchor = max(up / 4 + abs(mz) / arm / 2 + max(m_rock - down * ba.anchor_spacing_ns_in / 2, 0) / ba.anchor_spacing_ns_in / 2, 0.0)
            v_anchor = math.hypot(rx, rz) / 4
            f_t, f_v = 0.75 * st.steel.anchor_fu_psi / OMEGA_TENSION * area, 0.45 * st.steel.anchor_fu_psi / OMEGA_TENSION * area
            rows.put(g_, "Anchor rod (steel only)", "tension and shear, added", t_anchor / f_t + v_anchor / f_v, 1.0, "ratio", cb.name, b, tag, "AISC 360 J3")

        # ---- post head
        for name, by in r.joints.items():
            _x, y, up = by[cb.name].top  # what the rafters put on the post, up +
            force = math.hypot(y, up)
            grain = abs(math.degrees(math.atan2(up, y)) - tilt) % 180
            ang = min(grain, 180 - grain)
            g_ = "Post head (sleeve)"
            one = 2 * z1(hd.bolt_dia_in, rb, hd.plate_t_in, ang, "one side") * k
            rows.put(g_, "Bolts through the rafters", "two bolts sharing equally", force, 2 * one, "lb", cb.name, name, tag, "NDS 12.3.1", f"{force / one:.2f} if one bolt had to carry the whole joint")
            v_perp = force * math.sin(math.radians(ang))
            de = min(max(hd.bolts_below_top_in) * math.cos(g.theta), g.rafter_d - min(hd.bolts_below_top_in) * math.cos(g.theta))  # loaded edge at the top or at the bottom: the smaller
            rows.put(g_, "Bent rafter at the head bolts", "splitting", v_perp, timber.connection_shear_allow(f.rafter, cb.cd, de, True, n_ply), "lb", cb.name, name, tag, "NDS 3.4.3.3",
                     f"effective depth {de:.1f} in, near the rafter's end")
            rows.put(g_, "Sleeve on the post's face", "horizontal push across the grain", abs(y) / (hd.bearing_h_in * pw), perp_post, "psi", cb.name, name, tag, "NDS 3.10.2")
            rows.put(g_, "Sleeve plate", "bending across the post's face", abs(y) * pw / 8, fb_steel * hd.bearing_h_in * hd.plate_t_in**2 / 4, "lb-in", cb.name, name, tag, "AISC 360 F11")
            c_end = min(1.0, max(hd.bolts_below_top_in) / (7 * hd.bolt_dia_in))
            rows.put(g_, "Bolt through the post", "lift, along the grain, lower bolt alone", max(up, 0.0), zc["head_post"] * k * c_end, "lb", cb.name, name, tag, "NDS 12.3.1")
            theta = r.top_rotation[name][cb.name]
            free = 2 * HOLE / (max(hd.bolts_below_top_in) - min(hd.bolts_below_top_in))
            rows.put(g_, "Two bolts as a hinge", "turn of the rafters against the play in the holes", theta, free, "rad", cb.name, name, tag, "", "above 1.00 the pair starts to act as a clamp; the model takes a hinge")

        # ---- north-south braces
        for q in r.meta.braces_ns:
            fo = r.forces[q.name].by_combo[cb.name]
            force = max(fo["c"], fo["t"])
            bg = g.brace_ns[q.line]
            word = "South" if q.line == "S" else "North"
            g_ = "North-south braces"
            a_h = math.radians(bg.angle_deg)
            rows.put(g_, f"{word} brace bolts", "each end, double shear between steel plates", force, nsb.bolts_in_brace * zc["ns_brace"] * k, "lb", cb.name, q.name, tag, "NDS 12.3.1")
            rows.put(g_, f"{word} brace to the bent rafters", "bolts through the plies on both sides", force,
                     2 * nsb.rafter_bolts_each_side * z1(nsb.rafter_bolt_dia_in, rb, nsb.plate_t_in, bg.angle_to_rafter, "one side") * k, "lb", cb.name, q.name, tag, "NDS 12.3.1")
            v_r = r.shear_at(f"RB{q.i}", f"KN{q.line}{q.i}_R", cb.name, "Fy")
            near = min(bg.u_top, f.rafter_length_in - bg.u_top) < 5 * g.rafter_d
            de = g.rafter_d / 2  # one row on the rafter's centreline
            rows.put(g_, f"Bent rafter at the {word.lower()} brace", "splitting", v_r, timber.connection_shear_allow(f.rafter, cb.cd, de, near, n_ply), "lb", cb.name, q.name, tag, "NDS 3.4.3.3",
                     f"effective depth {de:.1f} in, {'within' if near else 'more than'} five depths of the rafter's end")
            rows.put(g_, f"{word} foot bracket bolts", "along the post, single shear", force * math.sin(a_h), nsb.post_bolts * zc["ns_post"] * k, "lb", cb.name, q.name, tag, "NDS 12.3.1")
            across = force * math.cos(a_h)
            rows.put(g_, f"{word} foot bracket", "pull or push across the post, on its plate", across / (nsb.far_plate_in[0] * nsb.far_plate_in[1]), perp_post, "psi", cb.name, q.name, tag, "NDS 3.10.2")
            rows.put(g_, f"{word} foot bracket's back plate", "bending between the two brace plates and the bolts on the post's centreline", fo["t"] * math.cos(a_h) / 2 * (pw + nsb.plate_t_in) / 2,
                     plate_m(nsb.back_plate_in[1], nsb.back_plate_t_in), "lb-in", cb.name, q.name, tag, "AISC 360 F11")
            cut = g.ns_cut[q.line]
            free = max(cut.foot_bolts[0], cut.head_bolts[0])
            slender = 1.2 * free / (nsb.plate_t_in / math.sqrt(12))
            rows.put(g_, f"{word} brace plates", "buckling between the brace and the bracket or the rafter", fo["c"] / 2, _column(slender, st.steel.fy_psi, st.steel.e_psi) * whit * nsb.plate_t_in, "lb", cb.name, q.name, tag, "AISC 360 E3",
                     f"free length {free:.1f} in, slenderness {slender:.0f}, {whit:.1f} in of width")

        # ---- east-west braces
        at_post: dict[str, list] = {}
        for q in r.meta.braces_ew:
            fo = r.forces[q.name].by_combo[cb.name]
            force = max(fo["c"], fo["t"])
            word = "South" if q.line == "S" else "North"
            g_ = "East-west braces"
            ln_t = g.brace_ew[q.line].length
            m_end, turn_b = welded_end(g, r, q.name, cb.name, ewb, st)
            bend = (math.hypot(fo["mz"], fo["my"]) + m_end) / (ewb.modulus_in3 * ewb.fy_psi / OMEGA_BEND)
            pc = _column(ln_t / ewb.radius_in, ewb.fy_psi, st.steel.e_psi) * ewb.area_in2
            rows.put(g_, f"{word} brace tubes", "compression or tension with bending", force / pc + bend, 1.0, "ratio", cb.name, q.name, tag, "AISC 360 H1", f"added in full, on the safe side of H1; with {m_end:,.0f} lb-in for the welded end")
            apart = (max(ewb.beam_bolts_above_bottom_in) - min(ewb.beam_bolts_above_bottom_in)) / math.sqrt(0.5)
            rows.put(g_, f"{word} saddle as a hinge", "turn of the beam against the play in its two holes", turn_b, 2 * HOLE / apart, "rad", cb.name, q.name, tag, "", "above 1.00 the pair of bolts starts to act as a clamp; the model takes a hinge")
            rows.put(g_, f"{word} brace to the beam", "bolts through the three plies", force, ewb.beam_bolts * zc["ew_beam"] * k, "lb", cb.name, q.name, tag, "NDS 12.3.1")
            node = f"{q.name}_B"
            beam = next(m.name for m in r.meta.beams if m.line == q.line and any(node in (s.i_node.name, s.j_node.name) for s in r.model.members[m.name].sub_members.values()))
            v_b = r.shear_at(beam, node, cb.name, "Fy")
            down_ = max(ewb.beam_bolts_above_bottom_in)
            to_end = g.brace_ew[q.line].drop - pw / 2 - hg.beam_set_back_in + min(ewb.beam_bolts_above_bottom_in) - g.beam_d / 2
            de = min(down_, g.beam_d - min(ewb.beam_bolts_above_bottom_in))  # loaded edge at the bottom (push up) or at the top (pull down): the smaller
            rows.put(g_, f"{word} beam at the brace bolts", "splitting", v_b, timber.connection_shear_allow(f.beam, cb.cd, de, to_end < 5 * g.beam_d, f.beam_plies), "lb", cb.name, q.name, tag, "NDS 3.4.3.3",
                     f"effective depth {de:.1f} in, {'within' if to_end < 5 * g.beam_d else 'more than'} five depths of the beam's end")
            push = force * math.sqrt(0.5)
            rows.put(g_, f"{word} saddle", "bending of the plate under the beam", push / 2 * ((g.beam_w + ewb.saddle_t_in) / 2 - tube_mid), plate_m(tube_foot, ewb.saddle_bottom_t_in), "lb-in", cb.name, q.name, tag, "AISC 360 F11")
            t_post = fo["t"] * math.sqrt(0.5) / len(ewb.post_bolts_from_centre_in) + m_end / (max(ewb.post_bolts_from_centre_in) - min(ewb.post_bolts_from_centre_in))  # tension in a bolt through the post
            up_to_tube = max(ewb.post_bolts_from_centre_in) + ewb.back_plate_t_in - tube_foot / 2  # lower bolt to the tubes' cut ends, which meet the plate's outer surface; the load spreads at 45 degrees on the way
            rows.put(g_, f"{word} post plate", "bending between the tubes and the bolts, with the welded end's moment", t_post * math.hypot(up_to_tube, tube_mid), plate_m(min(ewb.back_plate_in[0], 2 * up_to_tube), ewb.back_plate_t_in), "lb-in", cb.name, q.name, tag, "AISC 360 F11", "without prying")
            rows.put(g_, f"{word} post bolts' washers", "pull across the post and the welded end's moment, on the outer face of an end post", (0.0 if 0 < q.i < len(g.post_x) - 1 else t_post) / washer, perp_post, "psi", cb.name, q.name, tag, "NDS 3.10.2")
            at_post.setdefault(f"P{q.line}{q.i}", []).append(force)
            rows.put(g_, f"{word} foot bracket", "push across the post, on its plate", fo["c"] * math.sqrt(0.5) / (ewb.back_plate_in[0] * ewb.back_plate_in[1]), perp_post, "psi", cb.name, q.name, tag, "NDS 3.10.2")
        for name, forces in at_post.items():  # the two brackets of an interior post share their bolts, each with its own shear plane
            rows.put("East-west braces", "Foot bracket bolts", "along the post, one shear plane per bracket", max(forces) * math.sqrt(0.5), len(ewb.post_bolts_from_centre_in) * zc["ew_post"] * k, "lb", cb.name, name, tag, "NDS 12.3.1")

        # ---- beam hangers
        for lk, be in r.beam_ends.items():
            ax, side, up = be.by_combo[cb.name].force  # on the post; the beam end sees the opposite
            g_ = "Beam hangers"
            lift, down = max(up, 0.0), max(-up, 0.0)
            force = math.hypot(ax, lift)  # the seat takes the download, the bolts the rest
            ang = math.degrees(math.atan2(lift, abs(ax))) if force else 0.0
            if force:
                rows.put(g_, "Bolts through the beam", "pull along the beam and lift", force, hg.bolts_in_beam * z1(d, g.beam_w, hg.plate_t_in, ang, "both sides") * k * end_factor, "lb", cb.name, lk, tag, "NDS 12.3.1",
                         f"end distance {hg.bolt_from_beam_end_in:g} in: {end_factor:.2f} of the full value")
            rows.put(g_, "Beam on the seat", "bearing across the grain", down / (hg.seat_in * g.beam_w), perp_beam, "psi", cb.name, lk, tag, "NDS 3.10.2")
            rows.put(g_, "Beam end at its bolts", "splitting when lifted", lift, timber.connection_shear_allow(f.beam, cb.cd, max(hg.bolt_heights_in), True, f.beam_plies), "lb", cb.name, lk, tag, "NDS 3.4.3.3")
            shear = max(down, lift)
            rows.put(g_, "Beam end where its top corner is cut off", "shear", shear, 2 / 3 * wet(f.beam, cb.cd).fv * g.beam_w * (g.beam_d - hg.beam_top_cut_in[1]), "lb", cb.name, lk, tag, "NDS 3.4.3.2", "a cut on the compression side, no longer than the seat")
            rows.put(g_, "Bolts to the post", "along and across the post, single shear, across-grain value", math.hypot(up, side), len(hg.post_bolt_heights_in) * z1(d, pw, hg.back_plate_t_in, 90, "one side") * k, "lb", cb.name, lk, tag, "NDS 12.3.1")
            pull = max(ax if be.side == "E" else -ax, 0.0)
            apart = max(hg.post_bolt_heights_in) - min(hg.post_bolt_heights_in)
            arm_seat, arm_bolts = hg.beam_set_back_in + hg.seat_in / 2, hg.beam_set_back_in + hg.bolt_from_beam_end_in
            t_bolt = pull / 2 + max(down * arm_seat, lift * arm_bolts) / apart + abs(side) * arm_bolts / (g.beam_w / 2) / 2  # the last part: the beam's sideways push turning the hanger on its edge
            rows.put(g_, "Post bolts' washer", "pull of the beam and tilting of the hanger, on the outer face of an end post", (0.0 if be.interior else t_bolt) / washer, perp_post, "psi", cb.name, lk, tag, "NDS 3.10.2",
                     f"seat load {arm_seat:g} in and lift {arm_bolts:g} in off the post's face; bolts {apart:g} in apart")
            rows.put(g_, "Hanger's back plate", "bending between its sides and the bolts", t_bolt * (g.beam_w + hg.plate_t_in) / 4, plate_m(5.0, hg.back_plate_t_in), "lb-in", cb.name, lk, tag, "AISC 360 F11", "5 in of its height taken to work at a bolt")
            area_t = math.pi * d**2 / 4
            rows.put(g_, "Bolt to the post (steel only)", "tension and shear, added", t_bolt / (0.75 * 60000 / OMEGA_TENSION * area_t) + math.hypot(up, side) / len(hg.post_bolt_heights_in) / (0.45 * 60000 / OMEGA_TENSION * area_t), 1.0, "ratio", cb.name, lk, tag, "AISC 360 J3")
            rows.put(g_, "Hanger plate on the post", "push along the beam", abs(ax) / (g.beam_w * hg.height_in), perp_post, "psi", cb.name, lk, tag, "NDS 3.10.2")


def welded_end(g: P, r: P, name: str, combo: str, ewb: P, st: P) -> tuple[float, float]:
    """The tubes are welded to the post plate, the model has a pin there. (moment at that end, lb-in, on the safe side while the saddle turns freely within its bolts' play; how much
    the beam turns against the brace at the saddle, rad): the model's movements put on tubes clamped at both ends."""
    m = r.model.members[name]
    a, b = m.i_node, m.j_node
    dx, dy = b.X - a.X, b.Y - a.Y
    ln = math.hypot(dx, dy)
    chord = (dx * (float(b.DY[combo]) - float(a.DY[combo])) - dy * (float(b.DX[combo]) - float(a.DX[combo]))) / ln**2
    ta, tb = float(a.RZ[combo]) - chord, float(b.RZ[combo]) - chord
    clear = ln - (g.post_w / 2 + g.beam_d / 2) * math.sqrt(2)
    return abs(st.steel.e_psi * ewb.inertia_in4 / clear * (4 * ta + 2 * tb)), abs(tb)


def _column(slenderness: float, fy: float, e: float) -> float:
    """Allowable compressive stress of a steel strut, psi (AISC 360 E3)."""
    fe = math.pi**2 * e / slenderness**2
    return (0.658 ** (fy / fe) * fy if fy / fe <= 2.25 else 0.877 * fe) / 1.67


def sway_rows(p: P, g: P, r: P, tag: str, rows: Rows) -> dict:
    """Elastic sway plus the play in the bolt holes, and how much the leaning gravity load adds."""
    dc = p.design_criteria
    out = {}
    for ln in "SN":
        h = g.zc(g.y_post_s if ln == "S" else g.y_post_n) - g.z_pier_top
        ew = r.defl.drift_ew_line[ln] + 2 * dc.bolt_slip_in * math.sqrt(2) / g.brace_ew[ln].drop * h + PLAY_ELSEWHERE_IN
        ns = r.defl.drift_ns + design._ns_play_rotation(p, g, ln, dc.bolt_slip_in) * h + PLAY_ELSEWHERE_IN
        for way, v, el in (("east-west", ew, r.defl.drift_ew_line[ln]), ("north-south", ns, r.defl.drift_ns)):
            rows.put("Sway", f"{'South' if ln == 'S' else 'North'} posts, {way}", f"0.6 W, with play at both ends of the braces, height/{dc.sway_limit_with_slip}", v, h / dc.sway_limit_with_slip, "in",
                     "D+0.6W", ln, tag, "ASSUMED limit", f"elastic part {el:.2f} in")
        out[ln] = (ns, ew)
    for way, q, cn in second_order(g, r):
        rows.put("Sway", f"Second-order effect, {way}", "load x sway / (shear x height), against 0.10", q, 0.10, "ratio", cn, "all", tag, "", "below 0.10 a first-order model is accepted practice")
    return out


def second_order(g: P, r: P):
    """(direction, load x sway / (shear x height), combination) for each wind combination: what a linear model leaves out."""
    h = g.zc(g.y_post_s) - g.z_pier_top
    for cb in r.combos:
        if cb.kind != "frame" or "W" not in cb.name:
            continue
        shear_x, shear_z = (abs(sum(float(v[i]) for v in r.pier_reactions[cb.name].values())) for i in (0, 2))
        load = sum(max(float(v[1]), 0.0) for v in r.pier_reactions[cb.name].values())
        for way, shear, disp in (("east-west", shear_x, max(r.top_dx[cb.name].values())), ("north-south", shear_z, max(r.top_dz[cb.name].values()))):
            if shear > 500:
                yield way, load * disp / (shear * h), cb.name


def crossings(p: P, g: P, st: P) -> dict:
    """Vertical positions of the two brackets' bolts in each post: they cross at right angles on its centreline."""
    out = {}
    for ln in "SN":
        kn, ke = g.brace_ns[ln], g.brace_ew[ln]
        rise = g.post_w / 2 * math.tan(math.radians(kn.angle_deg))
        z_ns = [kn.z_post + rise + (k - (st.ns_brace.post_bolts - 1) / 2) * st.ns_brace.post_bolt_spacing_in for k in range(st.ns_brace.post_bolts)]
        z_ew = [ke.z_post + g.post_w / 2 + q for q in st.ew_brace.post_bolts_from_centre_in]
        gap = min(abs(a - b) for a in z_ns for b in z_ew)
        out[ln] = {"north_south_bolts_z_in": [round(v, 2) for v in z_ns], "east_west_bolts_z_in": [round(v, 2) for v in z_ew], "least_gap_in": round(gap, 2)}
    return out


def placements(p: P, g: P, st: P) -> list[dict]:
    """Every bolt group's end, edge and spacing distances against what its rated value needs (NDS 12.5.1, tables A to D),
    and the clearances without which the parts do not go together. need: the full-value distance unless the row's own check
    applies the reduction, in which case the least permitted."""
    d, f = st.steel.bolt_dia_in, p.frame
    nsb, ewb, hg, hd, ba = st.ns_brace, st.ew_brace, st.hanger, st.head, st.base
    c, db = math.cos(g.theta), hd.bolt_dia_in
    out = []

    def put(where, what, have, need):
        out.append({"where": where, "what": what, "have_in": round(have, 2), "need_in": round(need, 2), "ok": have >= need - 1e-6})

    top, low = min(hd.bolts_below_top_in), max(hd.bolts_below_top_in)
    head = "Post head: bolts in the bent rafters"
    put(head, "to the top edge, loaded (4 diameters)", top * c, 4 * db)
    put(head, "to the bottom edge, loaded (4 diameters)", g.rafter_d - low * c, 4 * db)
    put(head, "apart (4 diameters)", low - top, 4 * db)
    put(head, "to the nearer end of the rafter (7 diameters)", min(g.y_post_s / c, f.rafter_length_in - g.y_post_n / c), 7 * db)
    put(head, "lower bolt to the end of the post (7 diameters)", low, 7 * db)
    deep = math.inf  # least room between the beam's cut and the bent rafters
    for ln, word in (("S", "South"), ("N", "North")):
        cut, bg, ke = g.ns_cut[ln], g.brace_ns[ln], g.brace_ew[ln]
        w = f"{word} north-south brace"
        put(w, "bolt to the end of the timber (7 diameters)", cut.end_dist, 7 * d)
        put(w, "bolts apart (4 diameters)", nsb.brace_bolt_spacing_in, 4 * d)
        put(w, "bolts of one end to those of the other (4 diameters)", cut.between, 4 * d)
        put(w, "corner of the timber to the line of the rafter bolts (half a bolt head)", cut.corner_to_rafter_line, st.steel.bolt_head_across_corners_in / 2)
        put(w, "rafter bolts to the rafter's edge, loaded (4 diameters)", g.rafter_d / 2, 4 * nsb.rafter_bolt_dia_in)
        put(w, "rafter bolts to the rafter's end (7 diameters)", min(bg.u_top, f.rafter_length_in - bg.u_top) - (nsb.rafter_bolts_each_side - 1) / 2 * nsb.rafter_bolt_spacing_in, 7 * nsb.rafter_bolt_dia_in)
        put(w, "gap between its plates and the rafters, against the plate's thickness", g.rafter_standoff + (g.post_w - timber.SECTIONS[f.brace_ns][0]) / 2, nsb.plate_t_in)
        put(w, "foot: bolts in the post apart (4 diameters)", nsb.post_bolt_spacing_in, 4 * d)
        w = f"{word} east-west brace"
        put(w, "beam bolts to the bottom edge, loaded (4 diameters)", min(ewb.beam_bolts_above_bottom_in), 4 * d)
        put(w, "beam bolts to the top edge, loaded (4 diameters)", g.beam_d - max(ewb.beam_bolts_above_bottom_in), 4 * d)
        put(w, "beam bolts apart (4 diameters)", (max(ewb.beam_bolts_above_bottom_in) - min(ewb.beam_bolts_above_bottom_in)) / math.sqrt(0.5), 4 * d)
        foot = ewb.tube_deep_in / math.sqrt(0.5) / 2  # half the tubes' cut end
        bolts = [h - g.beam_d / 2 for h in ewb.beam_bolts_above_bottom_in]  # along the beam, from the working point
        put(w, "beam bolts to the end of the saddle (AISC table J3.4)", ewb.saddle_len_in / 2 - ewb.saddle_centre_in - max(bolts), 1.0)
        put(w, "tubes to the other end of the saddle (room for the weld)", ewb.saddle_len_in / 2 + ewb.saddle_centre_in - g.beam_d / 2 - ewb.saddle_bottom_t_in - foot, 0.25)
        put(w, "slot between the tubes for the post bolts' heads and a socket", ewb.slot_in, st.steel.socket_in)
        put(w, "outline of the tubes against the beam's width", g.beam_w + 2 * ewb.saddle_t_in, ewb.slot_in + 2 * ewb.tube_wide_in)
        put(w, "clear length of tubes between post plate and saddle", ke.length - (g.post_w / 2 + ewb.back_plate_t_in + g.beam_d / 2 + ewb.saddle_bottom_t_in) * math.sqrt(2), 3.0)
        put(f"{word} posts", "bolts in the two directions, centre to centre (2 diameters)", crossings(p, g, st)[ln]["least_gap_in"], 2 * d)
        yb = g.y_post_s if ln == "S" else g.y_post_n
        under = min(g.zc(yb + q) for q in (-g.beam_w / 2, g.beam_w / 2)) - g.rafter_d / 2 / c
        reach = (g.z_beam_s_top if ln == "S" else g.z_beam_n_top) - under  # how far the bent rafters come below the beam's top
        deep = min(deep, hg.beam_top_cut_in[1] - reach)
        put(f"{word} beam", "depth of its top cut against the depth the bent rafters reach into it", hg.beam_top_cut_in[1], reach + 0.25)
    w = "Beam hanger"
    put(w, "beam bolts to the beam's end (3.5 diameters: the reduction is in the row)", hg.bolt_from_beam_end_in, 3.5 * d)
    put(w, "beam bolts to the bottom edge, loaded by lift (4 diameters)", min(hg.bolt_heights_in), 4 * d)
    put(w, "beam bolts to the cut top edge, not loaded (1.5 diameters)", g.beam_d - hg.beam_top_cut_in[1] - max(hg.bolt_heights_in), 1.5 * d)
    put(w, "room for a nut and washer behind the beam's end", hg.beam_set_back_in - hg.back_plate_t_in, 1.0)
    put(w, "its top edge to the underside of the bent rafters", g.beam_d - hg.beam_top_cut_in[1] + deep - (hg.height_in - hg.seat_t_in), 0.5)
    put(w, "post bolts to the plate's top edge (AISC table J3.4)", hg.height_in - hg.seat_t_in - max(hg.post_bolt_heights_in), 1.0)
    put(w, "length of the top cut against the rafters' outer face", hg.beam_top_cut_in[0], hd.plate_t_in + p.model.bent_rafter_plies / 2 * timber.SECTIONS[f.rafter][0] - hg.beam_set_back_in + 0.25)
    put(w, "seat long enough to reach past the top cut", hg.seat_in, hg.beam_top_cut_in[0])
    w = "Post base"
    put(w, "bolt to the end of the post (7 diameters)", ba.bolt_above_post_end_in, 7 * ba.bolt_dia_in)
    put(w, "anchor to the edge of the plate (AISC table J3.4)", min(ba.anchor_edge_in, (ba.base_plate_ns_in - ba.anchor_spacing_ns_in) / 2), 1.0)
    return out


def plates(p: P, g: P, st: P, key: str) -> tuple[list[list[float]], float]:
    """Steel of one part: plates [width, length, thickness, count], and pounds of tube."""
    nsb, ewb, hg, hd, ba = st.ns_brace, st.ew_brace, st.hanger, st.head, st.base
    pw = g.post_w
    if key == "base":
        across = pw + 2 * (ba.side_plate_t_in + ba.anchor_beyond_side_plate_in + ba.anchor_edge_in)
        return [[across, ba.base_plate_ns_in, ba.base_plate_t_in, 1], [ba.side_plate_w_in, ba.bar_h_in + ba.bolt_above_post_end_in + 2, ba.side_plate_t_in, 2],
                [pw, ba.bar_h_in + ba.lip_h_in, ba.lip_t_in, 2], [ba.bar_w_in, pw, ba.bar_h_in, 1]], 0.0
    if key == "head":
        return [[pw + 2 * hd.plate_t_in, hd.height_in, hd.plate_t_in, 4], [pw + 1, pw + 1, 0.25, 1]], 0.0
    if key == "ns_foot":
        ln = max(q.foot_bolts[-1] for q in g.ns_cut.values()) + 1.5
        return [[*nsb.back_plate_in, nsb.back_plate_t_in, 1], [*nsb.far_plate_in, nsb.far_plate_t_in, 1], [nsb.plate_w_in, ln, nsb.plate_t_in, 2]], 0.0
    if key == "ns_head":
        along = (nsb.rafter_bolts_each_side - 1) * nsb.rafter_bolt_spacing_in + 6
        down = max(q.head_bolts[-1] for q in g.ns_cut.values()) + 1.5
        return [[nsb.plate_w_in, along, nsb.plate_t_in, 2], [nsb.plate_w_in, down, nsb.plate_t_in, 2]], 0.0  # the overlap of the two legs is left in
    if key in ("ew_south", "ew_north"):
        ke = g.brace_ew["S" if key == "ew_south" else "N"]
        tube = ke.length - (g.post_w / 2 + g.beam_d / 2) * math.sqrt(2)
        return [[*ewb.back_plate_in, ewb.back_plate_t_in, 1], [ewb.saddle_len_in, g.beam_w + 2 * ewb.saddle_t_in, ewb.saddle_bottom_t_in, 1],
                [ewb.saddle_len_in, max(ewb.beam_bolts_above_bottom_in) + 1.5, ewb.saddle_t_in, 2]], tube / 12 * ewb.lb_per_ft
    assert key == "hanger", key
    out = hg.beam_set_back_in + hg.bolt_from_beam_end_in + 1.5
    return [[g.beam_w + 2 * hg.plate_t_in, hg.height_in, hg.back_plate_t_in, 1], [out, hg.height_in, hg.plate_t_in, 2], [hg.beam_set_back_in + hg.seat_in, g.beam_w, hg.seat_t_in, 1]], 0.0


def steel_list(p: P, g: P) -> list[dict]:
    st = steel()
    npost, bays = len(g.post_x), len(g.post_x) - 1
    count = {"post": 2 * npost, "beam_end": 4 * bays, "ew_brace_line": 2 * bays}
    out = []
    for q in st.part:
        flat, tube = plates(p, g, st, q.key)
        lb = sum(w * h * t * n for w, h, t, n in flat) * STEEL_PCI + tube
        each = max(st.cost.usd_min_each, lb * st.cost.usd_per_lb)
        n = count[q.per]
        out.append({"part": q.name, "per_canopy": n, "weight_lb": round(lb, 1), "usd_each": round(each, 0), "bolts": n * q.bolts,
                    "usd_both": round((n * each + n * q.bolts * st.cost.bolts_usd_each) * p.layout.modules, 0)})
    return out


GONE = ("Simpson MPB", "Simpson SDS", "Simpson MSTA", "Strap nail", "heavy hex nut", "round washer", "plate washer")


def cost_adjustments(p: P, g: P, b: P) -> list[list]:
    """Hardware of the filed joints that this frame does not use, and the fabricated steel."""
    gone = sum(r["ext_cost_usd"] for r in b["items"] if r["category"] == "Structural hardware" and any(w in r["item"] for w in GONE))
    adj = [["Bought post bases, screws, straps, nuts and washers of the filed joints not needed", -gone]]
    for q in steel_list(p, g):
        adj.append([f"{q['per_canopy'] * p.layout.modules} x {q['part']}, about {q['weight_lb']:.0f} lb each, with bolts (guess)", q["usd_both"]])
    adj.append(["Anchor rods, four a post, with a setting template (guess)", 2 * len(g.post_x) * p.layout.modules * 60.0])
    return adj


def run(p: P) -> P:
    g = geometry.build(p)
    st = steel()
    assert p.model.beam_end_bolts_in == st.hanger.beam_set_back_in + st.hanger.bolt_from_beam_end_in, "the model and the hanger disagree on where the beam is held"
    rows = Rows()
    runs = analyses(p, g)
    sway = {}
    for tag, r in runs:
        member_rows(p, g, r, tag, rows)
        joint_rows(p, g, r, tag, rows, st)
        for ln, (ns, ew) in sway_rows(p, g, r, tag, rows).items():
            a = sway.get(ln, (0.0, 0.0))
            sway[ln] = (max(a[0], ns), max(a[1], ew))
    return P(g=g, rows=rows.list(), runs=runs, crossings=crossings(p, g, st), placements=placements(p, g, st), steel=steel_list(p, g), sway=sway)


def joint_sheet(p: P, g: P, name: str):
    """The steel parts at one interior south post, seen from both sides, to scale: a sketch of the concept."""
    from . import drawings as dr

    st = steel()
    f, ba, hd, nb, eb, hg = p.frame, st.base, st.head, st.ns_brace, st.ew_brace, st.hanger
    pw, th = g.post_w, g.theta
    s = dr.Sheet(f"Study option D: steel parts at an interior south post ({f.post})", name)
    z0, yp = g.z_pier_top, g.y_post_s
    zb = g.z_beam_s_top - g.beam_d / 2

    def rect(x0, y0, x1, y1, kind, depth, layer=None):
        s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], kind, depth, layer)

    def strip(a, b, w, kind, depth):  # a bar of width w along a line
        ln = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / ln * w / 2, (b[0] - a[0]) / ln * w / 2
        s.poly([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], kind, depth)

    def dot(x, y, d):
        s.circle((x, y), d / 2, "BOLTS", "#222222")

    pier = p.foundation.pier_dia_in / 2
    hb = (z0 + ba.base_plate_t_in, z0 + ba.base_plate_t_in + ba.bar_h_in)  # bar under the post
    post_bot = hb[1]
    bg = g.brace_ns.S
    ux, uz = (bg.b[0] - bg.a[0]) / bg.length, (bg.b[1] - bg.a[1]) / bg.length
    knd = timber.SECTIONS[f.brace_ns][1]
    cr = crossings(p, g, st)["S"]

    # ---- left: looking west (north to the right): the north-south plane
    def ztop(y):
        return g.zc(y) + g.rafter_d / 2 / math.cos(th)

    rect(-pier, z0 - 14, pier, z0, "pier", 0)
    rect(-ba.base_plate_ns_in / 2, z0, ba.base_plate_ns_in / 2, hb[0], "steel", 5)
    rect(-ba.bar_w_in / 2, hb[0], ba.bar_w_in / 2, hb[1], "steel", 5)
    s.poly([(-pw / 2, post_bot), (pw / 2, post_bot), (pw / 2, ztop(yp + pw / 2)), (-pw / 2, ztop(yp - pw / 2))], "post", 1)
    for sx in (-1, 1):
        a = sx * (pw / 2 + ba.lip_clear_in)
        rect(min(a, a + sx * ba.lip_t_in), hb[0], max(a, a + sx * ba.lip_t_in), hb[0] + ba.bar_h_in + ba.lip_h_in, "steel", 5)
    rect(-ba.side_plate_w_in / 2, hb[0], ba.side_plate_w_in / 2, post_bot + ba.bolt_above_post_end_in + 2, "steel", 4)
    dot(0, post_bot + ba.bolt_above_post_end_in, ba.bolt_dia_in)
    face = pw / 2
    z_in = bg.a[1] + face * uz / ux
    cut = g.ns_cut.S

    def along(t):  # a point on the brace's centreline, measured from the post's face
        return face + t * ux, z_in + t * uz

    whole = cut.face_to_rafter
    strip(along(cut.start), along(whole - cut.stop), knd, "brace", 3)
    strip(along(nb.back_plate_t_in / ux), along(cut.foot_bolts[-1] + 1.5), nb.plate_w_in, "steel", 4)
    h2 = nb.back_plate_in[1] / 2
    for sx, t_ in ((-1, nb.far_plate_t_in), (1, nb.back_plate_t_in)):
        rect(min(sx * face, sx * (face + t_)), z_in - h2, max(sx * face, sx * (face + t_)), z_in + h2, "steel", 5)
    for z in cr["north_south_bolts_z_in"]:
        s.line((-face - 1.2, z), (face + 1.2, z), "BOLTS", "--", 1.2, "#222222")
    for z in cr["east_west_bolts_z_in"]:
        dot(0, z, st.steel.bolt_dia_in)
    for t_ in [*cut.foot_bolts, *(whole - q for q in cut.head_bolts)]:
        dot(*along(t_), st.steel.bolt_dia_in)
    y1 = bg.b[0] - yp + 16
    c, sn = math.cos(th), math.sin(th)
    s.poly([(y - 0.0, g.zc(yp + y) + sg * g.rafter_d / 2 / c) for y, sg in ((-g.y_post_s, -1), (y1, -1), (y1, 1), (-g.y_post_s, 1))], "rafter", 3.5)
    zh = ztop(yp)
    rect(-pw / 2 - hd.plate_t_in, zh - hd.height_in - 0.5, pw / 2 + hd.plate_t_in, zh - 1.8, "steel", 3.8)
    for q in hd.bolts_below_top_in:
        dot(0, zh - q, hd.bolt_dia_in)
    ub = (bg.b[0] - yp, bg.b[1])
    strip((ub[0] - 6 * c, ub[1] - 6 * sn), (ub[0] + 6 * c, ub[1] + 6 * sn), nb.plate_w_in, "steel", 3.9)
    strip(along(whole), along(whole - cut.head_bolts[-1] - 1.5), nb.plate_w_in, "steel", 3.9)
    for k in (-1, 0, 1):
        dot(ub[0] + nb.rafter_bolt_spacing_in * k * c, ub[1] + nb.rafter_bolt_spacing_in * k * sn, nb.rafter_bolt_dia_in)
    s.text((20, z0 - 24), "LOOKING WEST: the north-south plane", 9)
    s.leader((pw / 2, hb[0] + 2), (pier + 2, z0 + 12), "rocking shoe: 3 in bar under the post, stops on\nthe north and south faces, one 1 in bolt for uplift", 7)
    s.leader((face + 6, z_in - 3), (30, z_in - 12), f"foot bracket, {nb.post_bolts} bolts through the post,\nplate on the far face", 7)
    s.leader((pw / 2, zh - 8), (-22, zh + 14), "sleeve round the post top,\ntwo 7/8 in bolts through rafters and post", 7, "right")
    s.leader(ub, (ub[0] + 12, ub[1] - 14), "a flat plate on the inner face of each rafter pair, down the brace;\nthe brace is as wide as the post,\nso it fills the space between them", 7)

    # ---- right: looking north: the east-west plane
    ox = 130.0
    rect(ox - pier, z0 - 14, ox + pier, z0, "pier", 0)
    half = pw / 2 + ba.side_plate_t_in + ba.anchor_beyond_side_plate_in + ba.anchor_edge_in
    rect(ox - half, z0, ox + half, hb[0], "steel", 5)
    rect(ox - pw / 2, hb[0], ox + pw / 2, hb[1], "steel", 5)
    rect(ox - pw / 2, post_bot, ox + pw / 2, zh, "post", 1)
    n = p.model.bent_rafter_plies // 2
    rb = timber.SECTIONS[f.rafter][0]
    ew = g.brace_ew.S
    ked = eb.tube_deep_in
    for sx in (-1, 1):
        def X(v, sx=sx):
            return ox + sx * v

        def bar(u0, z_0, u1, z_1, kind, depth, X=X):
            rect(min(X(u0), X(u1)), z_0, max(X(u0), X(u1)), z_1, kind, depth)

        bar(pw / 2, hb[0], pw / 2 + ba.side_plate_t_in, post_bot + ba.bolt_above_post_end_in + 2, "steel", 5)
        anchor = pw / 2 + ba.side_plate_t_in + ba.anchor_beyond_side_plate_in
        s.line((X(anchor), z0 - 12), (X(anchor), hb[0] + 2), "BOLTS", "-", 2.0, "#222222")
        bar(pw / 2, zh - hd.height_in - 0.5, pw / 2 + hd.plate_t_in, zh - 0.5, "steel", 6)
        for k in range(n):
            u = pw / 2 + hd.plate_t_in + rb * k
            bar(u, zh - g.rafter_d / math.cos(th), u + rb, zh, "rafter", 5)
        bot, back = zb - g.beam_d / 2, pw / 2 + hg.beam_set_back_in
        cl, cd_ = hg.beam_top_cut_in
        s.poly([(X(back), bot), (X(62), bot), (X(62), bot + g.beam_d), (X(back + cl), bot + g.beam_d), (X(back + cl), bot + g.beam_d - cd_), (X(back), bot + g.beam_d - cd_)], "beam", 2)
        bar(pw / 2, bot - hg.seat_t_in, back + hg.bolt_from_beam_end_in + 1.5, bot + hg.height_in - hg.seat_t_in, "steel", 3)
        for h in hg.bolt_heights_in:
            dot(X(back + hg.bolt_from_beam_end_in), bot + h, st.steel.bolt_dia_in)
        zf = ew.z_post + pw / 2
        at = ew.drop - g.beam_d / 2
        strip((X(pw / 2 + 0.4), zf + 0.4), (X(at - 0.3), bot - 0.3), ked, "steel", 2.5)
        bar(pw / 2, zf - eb.back_plate_in[1] / 2, pw / 2 + eb.back_plate_t_in, zf + eb.back_plate_in[1] / 2, "steel", 4)
        mid = ew.drop - eb.saddle_centre_in
        bar(mid - eb.saddle_len_in / 2, bot - eb.saddle_bottom_t_in, mid + eb.saddle_len_in / 2, bot, "steel", 3)
        bar(mid - eb.saddle_len_in / 2, bot, mid + eb.saddle_len_in / 2, bot + max(eb.beam_bolts_above_bottom_in) + 1.5, "steel", 3)
        for h in eb.beam_bolts_above_bottom_in:
            q = h - g.beam_d / 2
            dot(X(ew.drop + q), zb + q, st.steel.bolt_dia_in)
    for h in hg.post_bolt_heights_in:
        s.line((ox - pw / 2 - 1.2, zb - g.beam_d / 2 + h), (ox + pw / 2 + 1.2, zb - g.beam_d / 2 + h), "BOLTS", "--", 1.2, "#222222")
    for z in cr["east_west_bolts_z_in"]:
        s.line((ox - pw / 2 - 1.2, z), (ox + pw / 2 + 1.2, z), "BOLTS", "--", 1.2, "#222222")
    for z in cr["north_south_bolts_z_in"]:
        dot(ox, z, st.steel.bolt_dia_in)
    s.line((ox - pw / 2 - 1.5, post_bot + ba.bolt_above_post_end_in), (ox + pw / 2 + 1.5, post_bot + ba.bolt_above_post_end_in), "BOLTS", "--", 1.4, "#222222")
    s.text((ox, z0 - 24), "LOOKING NORTH: the east-west plane", 9)
    s.leader((ox + pw / 2 + 5, zb), (ox + 66, zb + 18), "beam hanger on each side, beam set back\nfor the bolt heads", 7)
    s.leader((ox + ew.drop, zb - 2), (ox + 66, zb - 16), "brace: two slim steel tubes side by side, welded to\na saddle under the beam and to a plate on the post", 7)
    s.leader((ox + pw / 2 + 0.3, ew.z_post + pw / 2 - 3), (ox + 40, ew.z_post - 12), f"post plates, {len(eb.post_bolts_from_centre_in)} bolts through the post,\nreached through the slot between the tubes", 7)
    s.dim((ox - 58, 0), (ox - 58, zb - g.beam_d / 2), 0, f"{zb - g.beam_d / 2:.0f}\" clear")
    s.line((-40, 0), (ox + 75, 0), "GRADE", "-", 1.4, "#4a6b2a")
    s.text((60, z0 - 30), "A concept to show how the parts fit, drawn to scale from design/open_frame.toml. Not designed by an engineer. Welds, bends and tolerances are not shown.", 8)
    return s
