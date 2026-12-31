"""Checks of the parking study's braced sheds (canopy/parking.py): members, joints, bases, piers, sway, racking.

Each row is the worst of the runs in parking.RUNS: bent rafters gripping the posts or giving (with softened posts), and the post-top screws
holding against turning, on hinged bases free to twist; and, for the post bases, piers and posts, the bases holding with their published stiffness.
The list is long enough to size the frame and find what governs; what it leaves out is named in LEFT_OUT and printed in the document.
"""

from __future__ import annotations

import itertools
import math

import numpy as np

from . import access, foundation, loads, parking, timber
from .geometry import SECTIONS
from .open_frame import Rows
from .params import P

HOLE = 1 / 16
LEFT_OUT = (
    "plies of a beam sharing their load, and the screws between plies at a butt joint",
    "racking for conditions its makers do not publish: rails up the slope, clamp and T-bolt slip along the rail, wind on an open roof",
    "reinforcement, anchorage and frost of the piers (E-7, E-8, E-15)",
    "turning held by the screw groups at the ends of the diagonals, which the frame model takes as pins",
    "the frame while it is being built, beyond the bracing order in the erection notes",
    "vehicle impact on a post or a diagonal",
    "fatigue and loosening of screws under reversing wind",
)


def _member_on(r: P, name: str, at: str, combo: str) -> np.ndarray:
    """Force (east, north, up) that a member running through or ending at node `at` puts on that node."""
    tot = np.zeros(3)
    for sm in r.model.members[name].sub_members.values():
        for off, nd in ((0, sm.i_node), (6, sm.j_node)):
            if nd.name == at:
                fo = sm.F(combo)
                tot += np.array([-float(fo[off, 0]), float(fo[off + 2, 0]), -float(fo[off + 1, 0])])
    return tot


def _roof_pull(r: P, rafter: str, combo: str) -> float:
    i = int(rafter[2:])
    names = [q.name for q in r.meta.roof if i in (q.n, q.s)]
    return max((abs(float(v)) for n in names for v in (r.model.members[n].max_axial(combo), r.model.members[n].min_axial(combo))), default=0.0)


def member_rows(p: P, c: P, g: P, r: P, tag: str, rows: Rows, posts_only: bool = False) -> None:
    k = c.common
    pw = g.post_w
    nf = (pw - p.frame.beam_bolt_dia_in - HOLE) / pw
    lu = g.rafter_lu
    span = (g.y_beam["N"] - g.y_beam["S"]) / math.cos(g.theta)

    def worst(item, name, kinds, fn, ref, note=""):
        for cb in r.combos:
            if cb.kind not in kinds:
                continue
            for n, mz, my, v, _ in parking.stations(r, name, cb.name):
                chk = fn(cb.cd, n, mz, my, v)
                rows.put("Members", item, "bending and axial together", chk.ratio, 1.0, "ratio", cb.name, name, tag, ref, note)
                rows.put("Members", item, "shear", chk.shear_ratio, 1.0, "ratio", cb.name, name, tag, "NDS 3.4", "")

    for q in r.meta.posts:
        h = g.zc(g.y_post[q.line]) - g.z_pier_top
        worst(f"{'South' if q.line == 'S' else 'North'} post 8x8 No.2", q.name, ("frame",),
              lambda cd, n, mz, my, v, h=h: timber.member_check("8x8", 1, cd, axial=n, mx=mz, my=my, v=v, le_x=h, le_y=h, net_sx=nf, net_sy=nf), "NDS 3.9",
              f"buckling length the full height, {h:.0f} in")
    if posts_only:
        return
    gap = g.rafter_gap
    for q in r.meta.beams:
        ln = max(b - a for a, b in itertools.pairwise(g.post_x))
        rise = g.zc(g.y_beam[q.line]) - g.z_beam_top[q.line] + g.beam_d / 2  # the model's beam lies this far above the real one: its axial force is moved back
        worst("Beam 3-2x12", q.name, ("frame", "cc"), lambda cd, n, mz, my, v, ln=ln, rise=rise: timber.member_check("2x12", 3, cd, axial=n, mx=abs(mz) + abs(n) * rise, my=my, v=v, lu_x=gap, le_x=ln, le_y=gap, cr=1.15), "NDS 3.9, Cr 4.3.9")
    for q in r.meta.rafters:
        if q.bent:
            cs = math.cos(g.theta)
            boxed = [sorted((g.y_post[ln] / cs, (g.y_post[ln] + sg * (g.post_w / 2 + k.roof_block_length_in)) / cs)) for ln, sg in (("S", 1), ("N", -1))] if g.roof else []
            wide = pw + g.rafter_b
            for cb in r.combos:
                if cb.kind != "frame":
                    continue
                for n, mz, my, v, x in parking.stations(r, q.name, cb.name):
                    solid = any(a - 0.01 <= x <= b + 0.01 for a, b in boxed)  # post and screwed block fill the gap: the two planks work as a couple
                    for sg in (-1, 1):
                        chk = timber.member_check("2x12", 1, cb.cd, axial=n / 2 + (sg * abs(my) / wide if solid else 0.0), mx=mz / 2, my=0.0 if solid else my / 2, v=v / 2, lu_x=lu, le_x=span, le_y=lu)
                        rows.put("Members", "Bent rafter 2x12", "bending and axial together", chk.ratio, 1.0, "ratio", cb.name, q.name, tag, "NDS 3.9",
                                 "equal shares: a rail over a post line stands on blocks between the two; between post and block the sideways bending is a couple in the two planks")
                        rows.put("Members", "Bent rafter 2x12", "shear", chk.shear_ratio, 1.0, "ratio", cb.name, q.name, tag, "NDS 3.4")
                    if solid:
                        rows.put("Roof bracing", "Block to the bent rafters", f"{k.roof_block_screws_each_side} SDS 1/4 x 4-1/2 through each rafter: pull, its turning effect and the couple", _roof_pull(r, q.name, cb.name) * (0.5 + 6.4 / wide) + abs(my) / wide,
                                 k.roof_block_screws_each_side * p.connectors.sds_wood_lateral_lb * timber.materials().wet_service.screw * cb.cd, "lb", cb.name, q.name, tag, "ICC-ES ESR-2236 Table 3 x 0.7",
                                 "half the pull a side, the couple of a pull 6.4 in below the rafters' centre, and the sideways bending; added")
        else:
            worst("Field rafter 2x12", q.name, ("frame", "cc"), lambda cd, n, mz, my, v, k_=q.plies: timber.member_check("2x12", k_, cd, axial=n, mx=mz, my=my, v=v, lu_x=lu, le_x=span, le_y=lu, stability_b=1.5), "NDS 3.9")
    for q in r.meta.diag:
        dt, dd = SECTIONS[q.sec]
        apart = pw + dt
        e = timber.adjusted(q.sec, 1.0).emin
        part = max(b - a_ for a_, b in itertools.pairwise([0.0, *q.spacers, 1.0]))  # longest part between spacers
        a = part * q.length
        label = f"{'North-south' if q.role == 'diag_ns' else 'East-west'} diagonal, pair of {q.sec}{', outer' if q.pack else ''}"
        i1 = dd * dt**3 / 12
        pe = math.pi**2 * e * 2 * dd * dt * (apart / 2) ** 2 / q.length**2  # both planks acting together through the spacers
        pv = 2 * math.pi**2 * e * i1 / a**2 / 2  # what the planks' bending between spacers lets through, halved for slip of the spacer screws
        pcr = 1 / (1 / pe + 1 / pv)
        for cb in r.combos:
            if cb.kind != "frame":
                continue
            for n, mz, my, v, _ in parking.stations(r, q.name, cb.name):
                for sg in (-1, 1):
                    chk = timber.member_check(q.sec, 1, cb.cd, axial=n / 2 + sg * abs(my) / apart, mx=mz / 2, my=abs(my) * part**2, v=v / 2, lu_x=a, le_x=q.length, le_y=a)
                    rows.put("Members", label, "one plank between spacers, bending and axial", chk.ratio, 1.0, "ratio", cb.name, q.name, tag, "NDS 3.9", f"spacers {a:.0f} in apart")
                rows.put("Members", label, "buckling of the pair as a ladder", max(n, 0), pcr, "lb", cb.name, q.name, tag, "Engesser, NDS Emin", "spacer slip taken as halving the shear stiffness")
    xs = sorted([*g.post_x, *g.field_x])
    for q in r.meta.roof:
        dx, dy = abs(q.b[0] - q.a[0]), abs(q.b[1] - q.a[1]) / math.cos(g.theta)
        ln = math.hypot(dx, dy)
        free = max(b - a for a, b in itertools.pairwise(xs)) * ln / dx
        for cb in r.combos:
            if cb.kind != "frame":
                continue
            mem = r.model.members[q.name]
            for n in (float(mem.max_axial(cb.name)), float(mem.min_axial(cb.name))):
                chk = timber.member_check(k.roof_diagonal, 1, cb.cd, axial=n, le_x=free, le_y=free)
                rows.put("Members", f"Roof diagonal {k.roof_diagonal}", "compression or tension", chk.ratio, 1.0, "ratio", cb.name, q.name, tag, "NDS 3.7, 3.8", f"held at each rafter it crosses, {free:.0f} in free")


def joint_rows(p: P, c: P, g: P, r: P, tag: str, rows: Rows) -> None:
    k, f, cn = c.common, p.frame, p.connectors
    wet = timber.materials().wet_service
    pw = g.post_w
    sds = cn.sds_wood_lateral_lb * wet.screw
    de = pw / 2 + max(k.screw_columns_in)
    npost = len(g.post_x)
    d = f.beam_bolt_dia_in
    e_post, e_beam = timber.adjusted("8x8", 1.0).e * pw * pw, timber.adjusted("2x12", 1.0).e * g.beam_w * g.beam_d
    cg = timber.group_action(d, k.beam_bolts_per_end, k.beam_bolt_spacing_in, e_post, e_beam)
    z_up = timber.bolt_z(d, pw, g.beam_w, 0, 90, False).z * wet.bolt * cg * k.beam_bolts_per_end
    z_blk = timber.bolt_z(d, pw, g.beam_w, 0, 0, False).z * wet.bolt * cg * k.seat_block_bolts
    apart = min(1.0, k.beam_bolt_spacing_in / (4 * d))  # NDS 12.5.1: the smallest geometry factor counts
    end_butt = min(apart, (pw / 4 - k.beam_slot_half_in) / (4 * d))  # bolts a quarter post width from a butted beam end, less the slot
    nc, nr = k.cleat_screw_columns, k.cleat_screw_rows
    cl = [(3.0 * (i - (nc - 1) / 2), 3.0 * (t - (nr - 1) / 2)) for i in range(nc) for t in range(nr)]
    cl2 = sum(x * x + z * z for x, z in cl)
    cleat_worst = max(math.hypot(1 / len(cl) + k.cleat_offset_in * z / cl2, k.cleat_offset_in * x / cl2) for x, z in cl)  # share of the push on the worst screw
    group = parking.top_group(p, g)
    washer = (3.0**2 - math.pi * (d + HOLE) ** 2 / 4) * timber.adjusted("8x8", 1.0).fc_perp
    nail = timber.nail_z(f.nail_dia_in, f.nail_length_in / 3, f.nail_length_in * math.cos(math.radians(30))).z * 0.83 * wet.nail
    beam_perp, raft_perp = timber.adjusted("2x12", 1.0).fc_perp, timber.adjusted("2x12", 1.0).fc_perp
    diag = {q.name: q for q in r.meta.diag}
    for cb in r.combos:
        # field rafters on the beams
        for i, _x in enumerate(g.field_x):
            for ln in "SN":
                ew, ns, up = _member_on(r, f"RF{i}", f"RF{i}_{ln}", cb.name)
                lift, down = max(up, 0.0), max(-up, 0.0)
                at = f"RF{i}{ln}"
                j = "Field rafter on the beam"
                ties = k.ties_per_field_seat * cn.h10a_uplift_lb * cn.connector_wet_factor
                rows.put("Rafter seats", j, "uplift, two H10AZ", lift, ties, "lb", cb.name, at, tag, "ICC-ES ESR-2613 x 0.7", "ties carry no other load")
                rows.put("Rafter seats", j, "bearing across the grain", down / (g.rafter_b * k.rafter_seat_in), raft_perp, "psi", cb.name, at, tag, "NDS 3.10")
                rows.put("Rafter seats", j, f"push along the slope and sideways, {k.field_seat_toe_nails} x 16d toe-nails", math.hypot(ns if ns < 0 or lift else 0.0, ew), k.field_seat_toe_nails * nail * cb.cd, "lb", cb.name, at, tag,
                         "NDS 12.1.6, 12.5.4.1", "a push to the north with the rafter bearing goes through the birdsmouth heel")
        if cb.kind != "frame":
            continue
        ks = sds * cb.cd
        for q in diag.values():
            mem = r.model.members[q.name]
            force = max(abs(float(mem.max_axial(cb.name))), abs(float(mem.min_axial(cb.name))))
            j = f"{'North-south' if q.role == 'diag_ns' else 'East-west'} diagonal to the post{', outer pair' if q.pack else ''}"
            n_sc, sdd = q.screws, q.screw_lb * wet.screw
            engaged = 2 * (q.screw_len - SECTIONS[q.sec][0] - q.pack) / pw  # share of the post's breadth that the screws reach
            rows.put("Diagonals", j, f"{n_sc} SDS 1/4 x {'6' if q.pack else '3-1/2' if q.screw_len < 4 else '4-1/2'}, {n_sc // 2} a side", force, n_sc * sdd * cb.cd, "lb", cb.name, q.name, tag, "ESR-2236 4.1.6, NDS yield mode IV x 0.7" if q.pack else "ICC-ES ESR-2236 Table 3 x 0.7", f"{force / (n_sc * sdd * cb.cd) * 0.7 / 0.4:.2f} if the wet factor were 0.4")
            for nm in (r.model.members[q.name].i_node.name, r.model.members[q.name].j_node.name):
                post = nm.split("_")[0]
                v = 0.0
                for sm in r.model.members[post].sub_members.values():
                    for nd, x in ((sm.i_node, 1e-3), (sm.j_node, sm.L() - 1e-3)):
                        if nd.name == nm:
                            v = max(v, abs(float(sm.shear("Fy", x, cb.name))), abs(float(sm.shear("Fz", x, cb.name))))
                rows.put("Diagonals", f"Post at {'a north-south' if q.role == 'diag_ns' else 'an east-west'} diagonal's screws", "splitting: shear beside the joint", v, timber.connection_shear_allow("8x8", cb.cd, de, True) * engaged, "lb", cb.name, nm, tag, "NDS 3.4.3.3",
                         f"screws spread over the post: effective depth {de:.1f} in, near the end; only the {100 * engaged:.0f} % of the breadth that the screws reach is counted")
        for q in r.meta.roof:
            mem = r.model.members[q.name]
            force = max(abs(float(mem.max_axial(cb.name))), abs(float(mem.min_axial(cb.name))))
            rows.put("Roof bracing", "Roof diagonal to its block", f"{k.roof_diagonal_screws} SDS 1/4 x 4-1/2", force, k.roof_diagonal_screws * ks, "lb", cb.name, q.name, tag, "ICC-ES ESR-2236 Table 3 x 0.7")
        for q in r.meta.posts:
            fo = parking.end_force(r, q.name, q.top, cb.name)  # what the post puts on the rafters
            word = "South" if q.line == "S" else "North"
            per = k.post_top_screws_each_side
            dn = abs(fo[4]) / pw
            tw = abs(fo[5]) / pw
            side = math.hypot(abs(fo[1]) / 2 + tw, abs(fo[2]) / 2 + dn)
            rows.put("Post tops", f"Bent rafters to the {word.lower()} posts", f"{per} SDS 1/4 x 4-1/2 a side: lift or load, thrust, roll and twist", side, per * ks, "lb", cb.name, q.name, tag, "ICC-ES ESR-2236 Table 3 x 0.7",
                     f"equal shares; bearing of these rafters on the beam is not counted; {side / (per * ks) * 0.7 / 0.4:.2f} at a wet factor of 0.4")
            turn = abs(fo[3]) * group.rmax / group.r2  # on the worst screw; nothing where the joint is run as a hinge
            rows.put("Post tops", f"Bent rafters to the {word.lower()} posts", "worst screw, with the turning the tight group holds", side / per + turn, ks, "lb", cb.name, q.name, tag, "ICC-ES ESR-2236 Table 3 x 0.7",
                     "added in a straight line; the group as a spring of its load-slip stiffness")
            tot_dn = 0.0
            for lk in q.links:
                six = parking.end_force(r, lk.name, lk.at, cb.name)
                fb = -six[:3]  # on the beam end; the post gets the opposite
                ew, ns, up = -fb  # on the post
                tot_dn += max(-up, 0.0)
                butt = q.interior
                rows.put("Beams to posts", "Beam bolts, 3/4 in", "lift", max(up, 0.0), z_up * cb.cd * (end_butt if butt else apart), "lb",
                         cb.name, lk.name, tag, "NDS 12.3, 12.5.1", "slots are level, so the bolts carry no east-west push; the seat block takes the download")
                rows.put("Beams to posts", "Cleat beside the post", f"east-west push, worst of {len(cl)} SDS 1/4 x 4-1/2", abs(ew) * cleat_worst, ks, "lb", cb.name, lk.name, tag, "ICC-ES ESR-2236 Table 3 x 0.7", f"push taken {k.cleat_offset_in:g} in off the middle")
                rows.put("Beams to posts", "Cleat beside the post", "its end bearing on the side of the post", abs(ew) / (2 * (k.cleat_height_in / 2 - k.cleat_offset_in) * SECTIONS["2x10"][0]), timber.adjusted("8x8", 1.0).fc_perp, "psi", cb.name, lk.name, tag, "NDS 3.10", f"even pressure on {2 * (k.cleat_height_in / 2 - k.cleat_offset_in):.2f} in of its height, the push {k.cleat_offset_in:g} in off the middle")
                out = ns if q.line == "N" else -ns
                rows.put("Beams to posts", "Beam bolts, 3/4 in", "beam pulled off or prised off the post: worst bolt, bearing under its plate washer", max(out, 0.0) / k.beam_bolts_per_end + abs(six[5]) / (pw / 2) / k.beam_bolts_per_end + abs(six[3]) / (g.beam_d / 2 + k.beam_bolt_spacing_in), washer, "lb", cb.name, lk.name, tag, "NDS 3.10", "pull, turning about the plumb line on the post's half breadth, and rolling about the beam's lower edge on the top bolt; added")
                rows.put("Beams to posts", "Beam end at its bolts", "splitting when lifted", max(up, 0.0), timber.connection_shear_allow("2x12", cb.cd, g.beam_d / 2 + k.beam_bolt_spacing_in * (k.beam_bolts_per_end - 1) / 2, True, 3), "lb", cb.name, lk.name, tag, "NDS 3.4.3.3")
            rows.put("Beams to posts", "Seat block bolts, 3/4 in", "download", tot_dn, z_blk * cb.cd, "lb", cb.name, q.name, tag, "NDS 12.3")
            rows.put("Beams to posts", "Beam on its seat block", "bearing across the grain", tot_dn / (g.beam_w * SECTIONS["2x8"][1]), beam_perp, "psi", cb.name, q.name, tag, "NDS 3.10")
        for ln in "SN":
            for i in range(1, npost - 1):
                pull = max(-float(r.model.members[f"BM{ln}{i - 1}"].axial(r.model.members[f"BM{ln}{i - 1}"].L() - 1e-3, cb.name)), -float(r.model.members[f"BM{ln}{i}"].axial(1e-3, cb.name)), 0.0)
                rows.put("Beams to posts", "Strap across a beam butt joint (MSTA36Z)", "the whole pull of one beam end", pull, min(cn.strap_steel_lb, cn.strap_nails_per_side * cn.strap_nail_lb * wet.nail), "lb", cb.name, f"{ln}{i}", tag, "ICC-ES ESR-2105 Table 3")


def base_rows(p: P, c: P, g: P, r: P, tag: str, rows: Rows, info: P) -> None:
    k, cn, fd = c.common, p.connectors, p.foundation
    ped = k.pedestal_square_in / 12
    above, below = g.z_pier_top / 12, k.pedestal_below_grade_in / 12
    dia, depth = fd.pier_dia_in / 12, fd.pier_depth_in / 12
    area = math.pi * dia**2 / 4
    soil_vol = area * (depth - below) + ped**2 * below
    vol = area * (depth - below) + ped**2 * (above + below)
    weight = vol * fd.concrete_pcf
    net = weight - (area * (depth - below) + ped**2 * below) * fd.soil_pcf
    friction = fd.soil_cohesion_psf * math.pi * dia * max(depth - fd.ignore_top_soil_in / 12, 0)
    info.pier = P(volume_ft3=vol, weight_lb=weight, friction_lb=friction)
    for cb in r.combos:
        if cb.kind != "frame":
            continue
        for b, (rx, ry, rz, mx, mz) in r.reactions[cb.name].items():
            v, mo = math.hypot(rx, rz), math.hypot(mx, mz) / 12
            up, dn = max(-ry, 0.0), max(ry, 0.0)
            rows.put("Bases and piers", "Simpson MPB88Z", "axial, shear and moment added", max(up / cn.mpb_uplift_lb, dn / cn.mpb_download_lb) + v / cn.mpb_lateral_lb + mo / cn.mpb_moment_lbft, 1.0, "ratio", cb.name, b, tag,
                     "ICC-ES ESR-3050, wet service", "a hinge carries no moment; the moment is that of the run with the published stiffness")
            info.uplift = max(info.get("uplift", 0.0), up)
            info.shear = max(info.get("shear", 0.0), v)
            info.moment = max(info.get("moment", 0.0), mo)
            rows.put("Bases and piers", "Concrete pier", "uplift against 0.6 of its own weight, no soil friction", up, 0.6 * weight, "lb", cb.name, b, tag, "ASCE 7 2.4.1", f"pier {weight:.0f} lb; {up / (0.6 * weight + friction):.2f} with the assumed skin friction")
            wet_w = weight - 62.4 * soil_vol
            info.uplift_flooded_no_friction = max(info.get("uplift_flooded_no_friction", 0.0), up / (0.6 * wet_w))
            rows.put("Bases and piers", "Concrete pier", "uplift with water up to grade, 0.6 of the buoyant weight and the assumed skin friction", up, 0.6 * wet_w + friction, "lb", cb.name, b, tag, "ASCE 7 2.4.1, ASSUMED soil", f"{up / (0.6 * wet_w):.2f} without the friction")
            rows.put("Bases and piers", "Concrete pier", "end bearing, friction not counted", (dn + net) / area, fd.soil_bearing_psf, "psf", cb.name, b, tag, "IBC Table 1806.2, ASSUMED soil")
            for dbl, word in ((True, "soil pressure doubled for a post that may move 1/2 in"), (False, "soil pressure not doubled")):
                need = foundation.embedment_required_ft(v, above + mo / max(v, 1.0), dia, fd.soil_lateral_psf_per_ft, doubled=dbl) if v else 0.0
                if dbl:
                    rows.put("Bases and piers", "Concrete pier", f"depth for the side load, {word}", need, depth, "ft", cb.name, b, tag, "IBC 1807.3.2.1, ASSUMED soil")
                else:
                    info.depth_single = max(info.get("depth_single", 0.0), need)


def sway_rows(p: P, c: P, g: P, r: P, tag: str, rows: Rows, info: P) -> None:
    dc = p.design_criteria
    h = g.zc(g.y_post["S"]) - g.z_pier_top
    # slip: SDS screws at both ends of a diagonal, from their load-slip stiffness (NDS 11.3.6 form), taken at the diagonal's worst force
    gamma = 180000 * p.connectors.sds_shank_dia_in**1.5
    for cb in r.combos:
        if cb.kind != "frame" or "W" not in cb.name:
            continue
        slip = {}
        for q in r.meta.diag:
            mem = r.model.members[q.name]
            f = max(abs(float(mem.max_axial(cb.name))), abs(float(mem.min_axial(cb.name))))
            slip[q.role] = max(slip.get(q.role, 0.0), 2 * f / (q.screws * gamma) / math.cos(math.radians(q.angle)))
        shear = [abs(sum(v[i] for v in r.reactions[cb.name].values())) for i in (0, 2)]
        load = sum(max(v[1], 0.0) for v in r.reactions[cb.name].values())
        for way, ax, sh, role in (("east-west", "DX", shear[0], "diag_ew"), ("north-south", "DZ", shear[1], "diag_ns")):
            for ln in "SN":
                hl = g.zc(g.y_post[ln]) - g.z_pier_top
                move = max(abs(float(getattr(r.model.nodes[q.top], ax)[cb.name])) for q in r.meta.posts if q.line == ln) + slip.get(role, 0.0)
                rows.put("Sway", f"{'South' if ln == 'S' else 'North'} posts, {way}", f"0.6 W with screw slip, against height/{dc.sway_limit_with_slip}", move, hl / dc.sway_limit_with_slip, "in", cb.name, ln, tag, "ASSUMED limit")
                info[f"sway_{way}_{ln}"] = max(info.get(f"sway_{way}_{ln}", 0.0), move)
                if sh > 500:
                    rows.put("Sway", f"Second-order effect, {way}", "load x sway / (shear x height), against 0.10", load * move / (sh * h), 0.10, "ratio", cb.name, ln, tag, "", "all the load at the worst line's sway")


def racking_rows(p: P, c: P, g: P, meta: P, rows: Rows) -> None:
    """Rails, L-feet and panels under component pressures; simple figures, none of them covered by the maker's certificate for an open roof."""
    w, cn, f = meta.wind, p.connectors, p.frame
    cs, sn = math.cos(g.theta), math.sin(g.theta)
    qg = w.qh_psf * w.g
    dl = meta.dead_psf
    snow = meta.snow.ps_psf * cs
    span = max(b - a for a, b in itertools.pairwise(sorted(set(g.post_x) | set(g.field_x)))) if g.rail_u else c.common.lfoot_spacing_in
    trib = (g.slope_len / 4 if g.rail_u else g.array_w / len(g.rail_x)) / 12
    area = span / 12 * trib
    pos, neg = loads.cc_coefficient(w, area, 3)
    down = max(dl * cs + 0.6 * qg * pos, dl * cs + 0.45 * qg * pos + 0.75 * snow * cs) * trib / 12
    up = (0.6 * qg * abs(neg) - 0.6 * dl * cs) * trib / 12
    m = max(down, up) * span**2 / 8
    rows.put("Racking", "Rail XR100", f"bending over {span:.0f} in, corner pressure", m, p.rail.fy_psi / 1.65 * p.rail.sx_in3, "lb-in", "C&C", "corner", "-", "Aluminum Design Manual")
    wet = timber.materials().wet_service.lag_withdrawal
    rows.put("Racking", "L-foot and lag", "lift, corner pressure", up * span * f.rail_continuity_factor, min(cn.lfoot_uplift_lb * wet, timber.lag_withdrawal(p.rail.lag_dia_in, p.rail.lag_thread_in)), "lb", "C&C", "corner", "-", "IronRidge GF-1 letter x 0.7")
    rows.put("Racking", "L-foot and lag", "pull down the slope", (dl + snow) * sn * area * f.rail_continuity_factor, cn.lfoot_lateral_lb * wet, "lb", "D+S", "corner", "-", "IronRidge GF-1 letter x 0.7",
             "along the rail where rails run up the slope: slip of rail and clamps has no published value" if g.rail_x else "")
    pan = p.panel.length_mm * p.panel.width_mm / 25.4**2 / 144
    ppos, pneg = loads.cc_coefficient(w, pan, 3)
    allow = p.panel.test_load_pa * 0.0208854 / p.panel.test_load_safety_factor
    rows.put("Racking", "Panel", "lift, corner pressure, clamps at the quarter points of the long edges", 0.6 * qg * abs(pneg) - 0.6 * dl * cs, allow, "psf", "C&C", "corner", "-", "Aptos test load / 1.5")
    rows.put("Racking", "Panel", "press, corner pressure", max(dl + 0.6 * qg * ppos, dl + 0.45 * qg * ppos + 0.75 * snow), allow, "psf", "C&C", "corner", "-", "Aptos test load / 1.5")


def run_one(cid: str, tag: str, extra: dict | None = None, opts: dict | None = None, common: dict | None = None) -> tuple[list[dict], dict]:
    """One concept in one run: rows and information. A picklable unit of work."""
    c = parking.inputs()
    c.common.update(common or {})
    con = parking.concept(cid)
    p = parking.parameters(c, con, extra)
    g = parking.build(p, c, con)
    kw = {**parking.RUNS[tag], **(opts or {})}
    r = parking.solve(p, c, con, g, **kw)
    rows, info = Rows(), P()
    held = bool(kw.get("base"))
    member_rows(p, c, g, r, tag, rows, posts_only=held)
    base_rows(p, c, g, r, tag, rows, info)
    if not held:
        joint_rows(p, c, g, r, tag, rows)
        sway_rows(p, c, g, r, tag, rows, info)
        racking_rows(p, c, g, r.meta, rows)
    info.update(ns_drag_lb=r.meta.ns_drag_lb, ew_drag_lb=r.meta.ew_drag_lb, dead_psf=r.meta.dead_psf, max_move_in=r.stiff, tag=tag)
    info.diagonals = {q.name: [max(float(r.model.members[q.name].max_axial(cb.name)) for cb in r.combos if cb.kind == "frame"),
                               min(float(r.model.members[q.name].min_axial(cb.name)) for cb in r.combos if cb.kind == "frame")] for q in [*r.meta.diag, *r.meta.roof]}
    return rows.list(), info


def play(cid: str, weak: float, j) -> dict:
    """Post base with the cleats standing clear by what a green post shrinks: between the frame with tight cleats and the one with idle cleats,
    in the share the gap takes of the free movement. An estimate, printed beside the base row; not a limit of this study."""
    c = parking.inputs()
    con = parking.concept(cid)
    p = parking.parameters(c, con)
    g = parking.build(p, c, con)
    cn = p.connectors
    gap = c.common.post_shrink_ratio * g.post_w / 2
    tight, idle = (parking.solve(p, c, con, g, weak=weak, j=j, base=True, loose=q) for q in (False, True))
    out = {"gap_in": gap, "ratio": 0.0, "tight_ratio": 0.0, "sway_in": 0.0}
    for cb in tight.combos:
        if cb.kind != "frame":
            continue
        free = []  # mean free movement of each beam line: the line that moves least closes last
        for ln in "SN":
            d = [abs(float(idle.model.nodes[lk.name.replace("LK", "H")].DX[cb.name]) - float(idle.model.nodes[lk.at].DX[cb.name])) for q in idle.meta.posts if q.line == ln for lk in q.links]
            free.append(sum(d) / len(d))
        t = min(1.0, gap / max(min(free), 1e-6))
        for b in tight.meta.bases:
            for key, s in (("tight_ratio", 0.0), ("ratio", t)):
                rx, ry, rz, mx, mz = ((1 - s) * np.array(tight.reactions[cb.name][b]) + s * np.array(idle.reactions[cb.name][b])).tolist()
                v = max(max(-ry, 0) / cn.mpb_uplift_lb, max(ry, 0) / cn.mpb_download_lb) + math.hypot(rx, rz) / cn.mpb_lateral_lb + math.hypot(mx, mz) / 12 / cn.mpb_moment_lbft
                if v > out[key]:
                    out[key] = v
                    if s:
                        out.update(combo=cb.name, where=b)
        for q in tight.meta.posts:
            out["sway_in"] = max(out["sway_in"], abs((1 - t) * float(tight.model.nodes[q.top].DX[cb.name]) + t * float(idle.model.nodes[q.top].DX[cb.name])))
    return out


def merge(parts: list) -> tuple[list[dict], dict]:
    """Worst row of each check over the runs."""
    best: dict = {}
    info: dict = {"runs": {}}
    for rows, inf in parts:
        for q in rows:
            key = (q["group"], q["item"], q["check"])
            if key not in best or q["ratio"] > best[key]["ratio"]:
                best[key] = q
        info["runs"][inf["tag"]] = {k: v for k, v in inf.items() if k != "tag"}
    return list(best.values()), info


__all__ = ["LEFT_OUT", "access", "merge", "play", "run_one"]
