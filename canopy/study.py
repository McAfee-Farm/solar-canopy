"""Comparison study: the design as filed against variants of its geometry, loading and bracing.

    python -m canopy.study                 # every variant in design/variants.toml
    python -m canopy.study filed r10_wide  # only the named ones (the comparison document is then not rewritten)
    python -m canopy.study --jobs 4        # number of processes (default: one per variant, up to the CPU count)

Writes docs/study/variants.json (everything), docs/study/variants.csv (one line per variant),
docs/study/rows.csv (every check row of every variant) and docs/study/comparison.md.

Nothing here changes the design: variants are parameter overrides held in design/variants.toml.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import (
    access,
    bom,
    design,
    electrical,
    foundation,
    frame,
    geometry,
    loads,
    open_frame,
    params,
    timber,
)
from .params import ROOT, P

VARIANTS_FILE = ROOT / "design" / "variants.toml"
OUT = ROOT / "docs" / "study"


def adopted_loads(path: Path = VARIANTS_FILE) -> dict:
    """The parameter overrides that make up the loading adopted for design development."""
    with open(path, "rb") as fh:
        return dict(tomllib.load(fh)["adopted_loads"])


def load_variants(path: Path = VARIANTS_FILE) -> list[dict]:
    with open(path, "rb") as fh:
        doc = tomllib.load(fh)
    vs = doc["variant"]
    for v in vs:
        v.setdefault("loads", "filed")
        assert v["loads"] in ("filed", "adopted"), v["id"]
        if v["loads"] == "adopted":
            v["set"] = {**doc["adopted_loads"], **v.get("set", {})}
    ids = [v["id"] for v in vs]
    assert len(ids) == len(set(ids)), "variant ids must be unique"
    for v in vs:
        v.setdefault("kind", "rows")
        v.setdefault("set", {})
        v.setdefault("target", "")
        assert v["kind"] in ("rows", "screen", "open"), v["id"]
    return vs


def variant_params(v: dict) -> P:
    return params.load(**v["set"])


def _num(x, nd=4):
    """Rounded number for the outputs. An infinite ratio (a member with no stability left) is written as null."""
    return None if x is None or not math.isfinite(float(x)) else round(float(x), nd)


def _components(cn: P, react) -> dict:
    rx, ry, rz, mx, mz = (float(q) for q in react)
    axial = max(max(-ry, 0) / cn.mpb_uplift_lb, max(ry, 0) / cn.mpb_download_lb)
    return {"axial_lb": _num(ry, 1), "shear_lb": _num(math.hypot(rx, rz), 1), "moment_lbft": _num(math.hypot(mx, mz) / 12, 1),
            "axial_share": _num(axial), "shear_share": _num(math.hypot(rx, rz) / cn.mpb_lateral_lb),
            "moment_share": _num(math.hypot(mx, mz) / 12 / cn.mpb_moment_lbft)}


def applies(r: P, mo: P) -> bool:
    """False for a check row about a part the variant does not have, or built on that part's geometry."""
    if mo.knee_ns_idle and ("N-S brace" in r.item or (r.item == "Frame sway, north-south" and "bolt slip" in r.check)):
        return False
    return not (mo.knee_ew_idle and ("E-W brace" in r.item or "foot block" in r.item.lower() or ("Frame sway, east-west" in r.item and "bolt slip" in r.check)))


def base_worst(cn: P, runs: list[P], which: str = "base_reactions") -> dict:
    """The post base with the highest three-term sum over the frame combinations of the given runs (the two torsion
    runs), with the concurrent reaction behind it. which: "base_reactions" is what the base itself carries;
    "reactions" is everything at that support, study diagonals included (the convention of review round 9)."""
    best = None
    for tag, r in runs:
        for cb in r.combos:
            if cb.kind != "frame":
                continue
            for b, react in r[which][cb.name].items():
                ratio = design._base_inter(cn, *react)
                if best is None or ratio > best["ratio"]:
                    best = {"ratio": float(ratio), "combo": cb.name, "base": b, "torsion_run": tag, **_components(cn, react)}
    best["ratio"] = _num(best["ratio"])
    return best


def foot_clearance(r: P) -> float:
    """How far from the post's centreline the wall diagonals land on their piers, at most (in)."""
    return max((math.hypot(a.dx, a.dz) for a in r.meta.anchors), default=0.0)


def concurrent_embedment_row(piers: dict) -> dict:
    """The pier embedment as one check, from shear and moment that act together. It takes the place of the two rows of
    design.py, which join the largest shear of any pier and combination with the largest moment of any other."""
    e = piers["embed"]
    return {"group": "Post bases and piers", "item": "Concrete pier", "check": "embedment, shear and moment acting together, signed", "demand": _num(e["doubled_ft"], 3), "capacity": e["depth_ft"],
            "unit": "ft", "ratio": _num(e["ratio_doubled"]), "combo": e["combo"], "note": f"{e['shear_lb']:.0f} lb and {e['moment_at_grade_lbft']:.0f} lb-ft at grade, pier {e['base'].split('_')[0]}", "applies": True}


def second_order_row(p: P, g: P, runs: list) -> dict:
    """How much the load on the leaning posts adds to the sway, which the linear model leaves out: worst of the runs."""
    way, q, cn, tag = max((q for tag, r in runs for q in ((w, v, c, tag) for w, v, c in open_frame.second_order(g, r))), key=lambda e: e[1])
    return {"group": "Frame", "item": "Frame sway, second-order effect", "check": f"load x sway / (shear x height), {way}, against 0.10", "demand": _num(q), "capacity": 0.10, "unit": "ratio",
            "ratio": _num(q / 0.10), "combo": cn, "note": f"above 1.00 the forces of the linear model are too low ({tag})", "applies": True}


def pier_demands(p: P, g: P, runs: list[P]) -> dict:
    """Pier checks from concurrent reactions: for every pier and every frame combination the uplift, the download, the
    embedment that the shear and moment acting together need, and the twist about the pier's own axis. Moments keep
    their signs and are carried down to grade as vectors: a horizontal force at the pier top adds to one component of
    the moment or takes from it. Reported with and without the soil credits.
    `runs` holds the pinned and the spring-base models: the pinned one gives the larger uplift."""
    fd = p.foundation
    pr = foundation.pier(p, g)
    gw = foundation.pier(p, g, groundwater_at_grade=True)
    out = {"uplift": None, "download": None, "embed": None, "twist": None}
    for tag, r in runs:
        for cb in r.combos:
            if cb.kind != "frame":
                continue
            for b, react in r.pier_reactions[cb.name].items():
                rx, ry, rz, mx, mz = (float(q) for q in react)
                v = math.hypot(rx, rz)
                mo = math.hypot(mx + g.z_pier_top * rz, mz - g.z_pier_top * rx) / 12  # at grade, lb-ft
                up = max(-ry, 0.0)
                tw = float(r.pier_torque[cb.name][b]) / 12
                if out["uplift"] is None or up > out["uplift"]["demand_lb"]:
                    out["uplift"] = {"demand_lb": up, "combo": cb.name, "base": b, "torsion_run": tag, "concurrent_shear_lb": v, "concurrent_moment_at_grade_lbft": mo}
                if out["download"] is None or ry > out["download"]["demand_lb"]:
                    out["download"] = {"demand_lb": ry, "combo": cb.name, "base": b, "torsion_run": tag}
                if out["twist"] is None or abs(tw) > abs(out["twist"]["torque_lbft"]):
                    out["twist"] = {"torque_lbft": tw, "combo": cb.name, "base": b, "torsion_run": tag}
                if v > 1.0:
                    h = mo / v  # the height at which the shear alone would give the same moment at grade
                    d1 = foundation.embedment_required_ft(v, h, pr.dia_ft, fd.soil_lateral_psf_per_ft, doubled=True)
                    if out["embed"] is None or d1 > out["embed"]["doubled_ft"]:
                        out["embed"] = {"doubled_ft": d1, "single_ft": foundation.embedment_required_ft(v, h, pr.dia_ft, fd.soil_lateral_psf_per_ft, doubled=False),
                                        "shear_lb": v, "moment_at_grade_lbft": mo, "combo": cb.name, "base": b, "torsion_run": tag}
    up = out["uplift"]
    up.update(weight_lb=pr.weight_lb, friction_lb=pr.friction_lb,
              ratio_with_friction=up["demand_lb"] / (0.6 * pr.weight_lb + pr.friction_lb),
              ratio_weight_only=up["demand_lb"] / (0.6 * pr.weight_lb),
              ratio_buoyant_weight_only=up["demand_lb"] / (0.6 * gw.buoyant_weight_lb),
              ratio_buoyant_with_friction=up["demand_lb"] / (0.6 * gw.buoyant_weight_lb + pr.friction_lb))
    dn = out["download"]
    dn.update(ratio_bearing_and_friction=(dn["demand_lb"] + pr.net_weight_lb) / (pr.bearing_lb + pr.friction_lb),
              ratio_bearing_only=(dn["demand_lb"] + pr.net_weight_lb) / pr.bearing_lb)
    em = out["embed"]
    em.update(depth_ft=pr.depth_ft, ratio_doubled=em["doubled_ft"] / pr.depth_ft, ratio_single=em["single_ft"] / pr.depth_ft)
    tw = out["twist"]
    tw["shaft_friction_torque_lbft"] = pr.friction_lb * pr.dia_ft / 2  # the soil's grip on the shaft, at the pier's radius; uses the same friction as uplift
    tw["ratio"] = abs(tw["torque_lbft"]) / tw["shaft_friction_torque_lbft"]
    out["pier"] = {"dia_in": fd.pier_dia_in, "depth_in": fd.pier_depth_in, "volume_ft3": pr.volume_ft3, "excavation_in": fd.pier_depth_in + fd.gravel_base_in}
    return json.loads(json.dumps(out, default=float), parse_float=lambda s: round(float(s), 3))


def wind_summary(p: P, g: P, meta: P) -> dict:
    w = meta.wind
    h = g.mean_roof_height / 12
    return {"qh_psf": _num(w.qh_psf, 2), "mean_roof_height_ft": _num(h, 2),
            # Fig. 27.3-4 to 27.3-7 are for 0.25 <= h/L <= 1.0, L being the roof's plan length along the wind
            "h_over_l_ns": _num(h / (g.plan_depth / 12), 3), "h_over_l_ew": _num(h / (g.array_w / 12), 3),
            "ew_lateral_lb": _num(meta.ew_drag_lb, 0), "ew_parts_lb": {k: _num(v, 0) for k, v in meta.ew_parts_lb.items()},
            "ns_roof_horizontal_asd_lb": _num(max(abs(r.horizontal_lb) for r in loads.summary(p, g).resultants), 0),
            "ns_member_drag_lb": _num(meta.ns_drag_lb, 0)}


# Allowances for parts the bill of materials does not know (ASSUMED; none is a quote). See docs/open_questions.md W-4.
ALLOW = {
    "wall_brace_end_hardware_usd": 45.0,  # three 3/4 in bolts about 14 in long with nuts and washers, at the bill's bolt prices
    "pier_anchor_usd": 150.0,             # a fabricated anchor for a diagonal's foot on its pier: NOT DESIGNED, a guess
}
WALL_BRACE_TRIM_IN = 24.0  # a diagonal is bought this much longer than its working length: the laps at both ends and the trim


def wall_stock_ft(length_in: float) -> int:
    """Length to buy for one diagonal, in the even feet timbers are sold in."""
    return 2 * math.ceil((length_in + WALL_BRACE_TRIM_IN) / 24)


def wall_brace_checks(p: P, runs: list) -> dict | None:
    """Screening of the study's timber wall diagonals, each one in each combination: bending from its own weight and the
    wind on it together with its axial force (column stability over its whole length both ways), shear, and the number of
    bolts its end would need. The ends are pins; nothing here checks the end joints."""
    r0 = runs[0][1]
    names = [n for n, fr in r0.forces.items() if fr.group == "wall_brace"]
    if not names:
        return None
    sec = frame.model_options(p).wall_brace_section
    side, post_w = timber.SECTIONS[sec][0], timber.SECTIONS[p.frame.post][0]
    members = []
    for name in names:
        mem = r0.model.members[name]
        ln = float(mem.L())
        ang = math.degrees(math.asin(min(1.0, abs(mem.j_node.Y - mem.i_node.Y) / ln)))  # from horizontal; the post grain is plumb
        e = {"member": name, "length_in": ln, "stock_ft": wall_stock_ft(ln), "ratio": -1.0, "shear_ratio": 0.0, "compression_lb": 0.0, "tension_lb": 0.0, "bolts": 0.0}
        for _tag, r in runs:
            for cb in r.combos:
                if cb.kind != "frame":
                    continue
                f = r.forces[name].by_combo[cb.name]
                z1 = timber.bolt_allow(p.frame.brace_bolt_dia_in, post_w, side, 90 - ang, 0, False, cd=cb.cd, n=1)
                force = max(f["c"], f["t"])
                if force / z1 > e["bolts"]:
                    e.update(bolts=force / z1, bolt_force_lb=force, one_bolt_lb=z1, bolt_combo=cb.name)
                e["compression_lb"], e["tension_lb"] = max(e["compression_lb"], f["c"]), max(e["tension_lb"], f["t"])
                for ax in (f["c"], -f["t"]):
                    chk = timber.member_check(sec, 1, cb.cd, axial=ax, mx=f["mz"], my=f["my"], v=f["v"], le_x=ln, le_y=ln)
                    e["shear_ratio"] = max(e["shear_ratio"], chk.shear_ratio)
                    if chk.ratio > e["ratio"]:
                        e.update(ratio=chk.ratio, combo=cb.name, axial_lb=ax, moment_lbft=math.hypot(f["mz"], f["my"]) / 12)
        e["bolts_needed_per_end"] = math.ceil(e.pop("bolts"))
        members.append({k: (_num(v, 3) if isinstance(v, float) else v) for k, v in e.items()})
    worst = max(members, key=lambda e: math.inf if e["ratio"] is None else e["ratio"])
    return {"section": sec, "count_per_canopy": len(members), "members": members, "worst": worst["member"], "ratio": worst["ratio"],
            "shear_ratio": max(e["shear_ratio"] for e in members), "bolts_needed_per_end": max(e["bolts_needed_per_end"] for e in members)}


def as_built(p: P, g: P) -> P:
    """The geometry without the parts a variant leaves out: knee braces, their bolts, and the packing behind the feet of
    absent east-west braces. The cut list, the spares and the hardware then come out for what would really be bought."""
    mo = frame.model_options(p)
    out = P(g)
    gone = [w for w, idle in (("brace_ns", mo.knee_ns_idle), ("brace_ew", mo.knee_ew_idle), ("foot_block", mo.knee_ew_idle)) if idle]
    uses = [w for w, idle in (("N-S brace", mo.knee_ns_idle), ("E-W brace", mo.knee_ew_idle), ("Foot block", mo.knee_ew_idle)) if idle]
    out.members = [m for m in g.members if m.role not in gone]
    if mo.knee_ew_idle:  # where seat and foot block are one piece, only the seat remains
        cut = p.frame.seat_block_length_in
        out.members = [geometry.Member(m.id, m.role, m.section, (*m.p0[:2], max(m.p0[2], m.p1[2] - cut)), m.p1, m.depth_dir, m.note) if m.role == "seat_block" else m
                       for m in out.members]
    out.bolts = [q for q in g.bolts if not any(q.use.startswith(w) for w in uses)]
    return out


def cost(p: P, g: P, wb: dict | None) -> dict:
    """Materials to buy for BOTH canopies: the bill of materials for this variant's own parts (what it leaves out is
    neither cut nor spared), then the parts the bill does not know. Unit prices are the bill's (estimates, not quotes)."""
    mo = frame.model_options(p)
    built = as_built(p, g)
    b = bom.build(p, built, electrical.run(p, g))
    n = p.layout.modules
    adj = []
    if wb:
        k = wb["count_per_canopy"] * n
        for ft in sorted({e["stock_ft"] for e in wb["members"]}):
            q = sum(1 for e in wb["members"] if e["stock_ft"] == ft) * n
            adj.append([f"{q} wall diagonals, {wb['section']} x {ft} ft (allowance)", q * ft * bom.PRICE_PER_FT[wb["section"]]])
        adj.append([f"Bolts for {2 * k} diagonal ends (allowance)", 2 * k * ALLOW["wall_brace_end_hardware_usd"]])
        if mo.wall_brace_foot_in == 0:
            adj.append([f"{k} anchors for the diagonals on their piers: not designed, a guess", k * ALLOW["pier_anchor_usd"]])
    if p.foundation.pier_dia_in == 36:
        rent = next(r["ext_cost_usd"] for r in b["items"] if "auger" in r["item"] and r["category"].startswith("Equipment rental"))
        adj.append(["Auger rental not needed if the farm's 36 in auger reaches the depth (O-18)", -rent])
        tube = next(r["ext_cost_usd"] for r in b["items"] if r["item"].startswith("Form tube"))
        adj.append(["36 in form tubes instead of 30 in (the bill prices 30 in; scaled by diameter, a guess)", tube * (36 / 30 - 1)])
    if mo.ew_system == "centred":
        adj += open_frame.cost_adjustments(p, built, b)
    total = b.cost_total + sum(a[1] for a in adj)
    count = {}
    for m in built.members:
        count[m.role] = count.get(m.role, 0) + n
    if wb:
        count["wall_diagonal"] = wb["count_per_canopy"] * n
    return {"bill_usd": _num(b.cost_total, 0), "adjustments": [[a, _num(x, 0)] for a, x in adj], "total_usd": _num(total, 0),
            "concrete_yd3": _num(b.concrete_yd3, 1), "by_category": {k: _num(x, 0) for k, x in b.cost_by_category.items()},
            "timber_pieces": dict(sorted(count.items())), "bolts": len(built.bolts) * n}


def access_summary(p: P, g: P) -> list[dict]:
    """What the minimum tractor can do on each path. The wall diagonals of the study are not in the geometry: a frame
    with a diagonal in every bent has no east-west passage, whatever the widths say."""
    mo = frame.model_options(p)
    out = []
    for r in access.rows(p, g):
        if not r["vehicle"].startswith("t2410"):
            continue
        blocked = (mo.wall_brace != "none" or mo.wall_x != "none") and r["path"].startswith("east-west")
        mid_blocked = (mo.wall_brace == "stalls" or mo.wall_x == "stalls") and "middle bay" in r["path"]
        row = {k: r[k] for k in ("path", "vehicle", "fits", "fits_with_allowances", "side_room_in", "side_room_after_allowances_in", "overhead_room_in",
                                 "overhead_room_after_allowances_in", "centreline_from_in", "centreline_to_in", "drive_from_in", "drive_to_in", "low_side", "high_side", "governs_low_side", "governs_high_side", "governs_overhead")}
        if blocked or mid_blocked:
            row.update({k: None for k in row if k.endswith("_in")})
            row.update(fits=False, fits_with_allowances=False, governs_low_side="wall diagonal", governs_high_side="wall diagonal", governs_overhead="")
        row["blocked"] = blocked or mid_blocked
        out.append(row)
    return out


def evaluate(v: dict) -> dict:
    """Run one variant. Returns plain data (JSON-ready)."""
    p = variant_params(v)
    g = geometry.build(p)
    cn, dc = p.connectors, p.design_criteria
    out = {"id": v["id"], "group": v.get("group", ""), "kind": v["kind"], "title": v["title"], "target": v["target"],
           "loads": v.get("loads", "filed"), "access": v.get("access", ""),
           "set": {k: v["set"][k] for k in sorted(v["set"])},
           "geometry": {"post_spacing_ns_in": _num(g.post_spacing_ns, 2), "bay_in": p.frame.bay_in, "clear_south_beam_in": _num(g.z_beam_s_bot, 2),
                        "clear_north_beam_in": _num(g.z_beam_n_bot, 2), "post_south_in": _num(g.z_post_s_top - g.z_post_bot, 1),
                        "post_north_in": _num(g.z_post_n_top - g.z_post_bot, 1), "rafter_in": p.frame.rafter_length_in,
                        "rafter_tail_beyond_panels_in": _num(max(-g.overhang_panel, 0.0), 2), "pier_dia_in": p.foundation.pier_dia_in}}
    kind, d = v["kind"], None
    if kind == "rows":
        try:
            d = design.run(p)
        except Exception as e:  # Pynite raises a bare Exception
            if "singular" not in str(e).lower():
                raise
        if d is None or max(r.defl[k] for r in (d.runs.pinned_solid, d.runs.pinned_soft) for k in ("drift_ns", "drift_ew")) > 120:  # sways ten feet: no stiffness
            # with hinged bases the frame can move without anything resisting: there are no forces to check. The spring-base
            # figures below are kept as a screening; they stand on the bending stiffness of the bases alone.
            kind = "screen"
            out["mechanism"] = "with bases that are hinges and free to twist this frame is a mechanism: nothing holds it up"
    out["kind_run"] = kind
    if kind == "open":
        o = open_frame.run(p)
        assert max(r.defl[k] for _t, r in o.runs for k in ("drift_ns", "drift_ew")) < 12, "the open frame is a mechanism"
        out["rows"] = [{**{k: q[k] for k in ("group", "item", "check", "unit", "combo", "where", "run", "ref", "note")}, "demand": _num(q["demand"], 5), "capacity": _num(q["capacity"], 5),
                        "ratio": _num(q["ratio"]), "applies": True} for q in o.rows]
        out["max_ratio"] = _num(max(q["ratio"] for q in o.rows))
        out["rows_over_1"] = sum(1 for q in o.rows if q["ratio"] > 1.0 + 1e-9)
        out["rows_over_085"] = sum(1 for q in o.rows if q["ratio"] > 0.85 + 1e-9)
        out["base_tight"] = None  # it has no moment base: the rocking shoe's own rows are in the list
        out["placements"] = o.placements
        out["bolt_crossings"], out["steel"] = o.crossings, o.steel
        out["drift"] = {"ns_in": _num(max(r.defl.drift_ns for _t, r in o.runs), 3), "ew_south_in": _num(max(r.defl.drift_ew_line["S"] for _t, r in o.runs), 3),
                        "ew_north_in": _num(max(r.defl.drift_ew_line["N"] for _t, r in o.runs), 3), "ns_with_slip_in": _num(max(a for a, _b in o.sway.values()), 3)}
        out["wind"] = wind_summary(p, g, o.runs[0][1].meta)
        out["piers"] = pier_demands(p, g, o.runs)
        out["max_base_twist_lbft"] = 0.0
    elif kind == "rows":
        runs = [("solid", d.runs.spring_solid), ("soft", d.runs.spring_soft)]
        pier_runs = [(k, r) for k, r in d.runs.items()]
        mo = frame.model_options(p)
        out["rows"] = [{"group": r.group, "item": r.item, "check": r.check, "demand": _num(r.demand, 3), "capacity": _num(r.capacity, 3), "unit": r.unit,
                        "ratio": _num(r.ratio), "combo": r.combo, "note": r.note, "applies": applies(r, mo)} for r in d.rows]
        out["base_tight"] = base_worst(cn, runs)
        # play is only that of the knee braces a variant still has; the bolts of a wall diagonal have none in this model
        play = {k: e for k, e in d.info.base_play.items()
                if not (mo.knee_ew_idle and k not in ("ns", "ns_half_play")) and not (mo.knee_ns_idle and k in ("ns", "ns_half_play", "both", "both_half_play"))}
        out["base_play"] = {k: {"ratio": _num(e.ratio), "combo": e.combo} for k, e in play.items()}
        out["base_play_worst"] = _num(max(e.ratio for e in play.values())) if play else None
        out["base_play_scope"] = "none" if not play else "east-west knee braces only" if mo.knee_ns_idle else "north-south knee braces only" if mo.knee_ew_idle else "all knee braces"
        out["base_strict"] = {k: _num(x) for k, x in d.info.base_strict.items()}
        out["base_twist_lbft"] = _num(d.info.base_twist_lbft, 1)
        out["post_top_screw"] = {"rot_ratio": _num(d.info.post_top.rot_ratio), "ratio_at_04": _num(d.info.post_top.ratio_at_04),
                                 "slip_total_lb": _num(d.info.post_top.slip_total_lb, 1), "screw_allow_lb": _num(d.info.post_top.screw_allow_lb, 1)}
        out["drift"] = {"ns_in": _num(d.defl.drift_ns, 3), "ew_south_in": _num(d.defl.drift_ew_line["S"], 3), "ew_north_in": _num(d.defl.drift_ew_line["N"], 3),
                        "ns_with_slip_in": _num(d.defl.drift_ns + d.info.sway_slip["NS"], 3)}
        out["weight_lb"] = _num(d.info.weight_lb, 0)
        out["wind"] = wind_summary(p, g, d.fe.meta)
        out["piers"] = pier_demands(p, g, pier_runs)
        out["wall_brace"] = wall_brace_checks(p, pier_runs)
        if mo.wall_brace_foot_clear_in:
            out["foot_clearance_in"] = _num(foot_clearance(pier_runs[0][1]), 1)
        for row in out["rows"]:
            if row["check"].startswith("embedment for base shear"):
                row["applies"] = False
                row["note"] = "not counted: replaced by the check from shear and moment acting together"
        out["rows"] += [concurrent_embedment_row(out["piers"]), second_order_row(p, g, pier_runs)]
        live = [r["ratio"] if r["ratio"] is not None else math.inf for r in out["rows"] if r["applies"]]
        out["max_ratio"] = _num(max(live))
        out["rows_over_1"], out["rows_over_085"] = (sum(1 for q in live if q > lim + 1e-9) for lim in (1.0, 0.85))
        out["rows_not_applicable"] = len(out["rows"]) - len(live)
        out["max_base_twist_lbft"] = _num(max(v for _t, r in pier_runs for cb in r.combos if cb.kind == "frame" for v in r.base_twist[cb.name].values()) / 12, 0)
    else:
        runs = [("solid", frame.analyze(p, g, base_spring=True)), ("soft", frame.analyze(p, g, base_spring=True, post_j_factor=dc.post_torsion_sway_factor))]
        # real timber diagonals stand on their own anchors: the base is charged with what it carries itself. The ideal
        # diagonals of the round 9 and 10 trials meet the post at its base and keep that round's convention
        out["base_tight"] = base_worst(cn, runs, "base_reactions" if frame.model_options(p).wall_brace != "none" else "reactions")
        out["base_post_only"] = base_worst(cn, runs, "post_reactions")
        out["top_move_in"] = _num(max(r.top_move[cb.name] for _t, r in runs for cb in r.combos if cb.kind == "frame"), 3)
        diag = {}
        for _t, r in runs:
            for name, dg in r.diagonals.items():
                for cb in r.combos:
                    if cb.kind != "frame":
                        continue
                    cmax, cmin = dg.by_combo[cb.name]
                    e = diag.setdefault(dg.kind, {"compression_lb": 0.0, "tension_lb": 0.0, "member_c": "", "member_t": ""})
                    if cmax > e["compression_lb"]:
                        e.update(compression_lb=cmax, member_c=f"{name} {cb.name}")
                    if -cmin > e["tension_lb"]:
                        e.update(tension_lb=-cmin, member_t=f"{name} {cb.name}")
        out["diagonals"] = {k: {kk: (_num(vv, 0) if isinstance(vv, float) else vv) for kk, vv in e.items()} for k, e in diag.items()}
        out["wind"] = wind_summary(p, g, runs[0][1].meta)
        out["piers"] = pier_demands(p, g, runs)
        out["wall_brace"] = wall_brace_checks(p, runs)
    if out["group"] in ("develop", "sensitivity") or out["id"] in ("filed", "r10_wide"):
        # the parts of a second beam line are not designed, so they cannot be priced
        out["cost"] = None if frame.model_options(p).ew_system == "paired" else cost(p, g, out.get("wall_brace"))
        out["access_rows"] = access_summary(p, g)
        out["middle_bay_south_width_at_rops_in"] = _num(access.widest_rectangle(p, g, 91.4, "south entry, middle bay")["width"], 2)
    return out


def _flat(r: dict) -> dict:
    b = r["base_tight"] or dict.fromkeys(("ratio", "combo", "base", "moment_lbft", "shear_lb", "axial_lb"))
    pu, pe = r["piers"]["uplift"], r["piers"]["embed"]
    return {"id": r["id"], "group": r["group"], "kind": r["kind"], "title": r["title"], "base_tight": b["ratio"], "base_combo": b["combo"], "base_post": b["base"],
            "base_moment_lbft": b["moment_lbft"], "base_shear_lb": b["shear_lb"], "base_axial_lb": b["axial_lb"],
            "base_play_worst": r.get("base_play_worst"), "mechanism_on_hinged_free_bases": "mechanism" in r, "max_row_ratio": r.get("max_ratio"), "rows_over_1": r.get("rows_over_1"),
            "pier_uplift_lb": pu["demand_lb"], "pier_uplift_ratio_with_friction": pu["ratio_with_friction"], "pier_uplift_ratio_weight_only": pu["ratio_weight_only"],
            "embed_doubled_ft": pe["doubled_ft"], "embed_single_ft": pe["single_ft"], "target": r["target"]}


def fingerprint() -> str:
    """Checksum of the values in every input file (not their comments): shows whether the stored results are current."""
    vals = {f.name: tomllib.loads(f.read_text()) for f in (params.PARAMS_FILE, ROOT / "design" / "materials.toml", VARIANTS_FILE, access.EQUIPMENT_FILE, open_frame.STEEL_FILE)}
    return hashlib.sha256(json.dumps(vals, sort_keys=True, default=str).encode()).hexdigest()


def write(results: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "inputs.json").write_text(json.dumps({"sha256_of_input_values": fingerprint()}, indent=1) + "\n")
    (OUT / "variants.json").write_text(json.dumps(results, indent=1, sort_keys=True) + "\n")
    flat = [_flat(r) for r in results]
    with (OUT / "variants.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(flat[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(flat)
    acc = [{"variant": r["id"], **a} for r in results for a in r.get("access_rows", [])]
    with (OUT / "access.csv").open("w", newline="") as fh:
        fields = list(dict.fromkeys(k for a in acc for k in a))
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(acc)
    # the access drawings of the two open frames (the filed frame's is cad/drawings/A1_access, written by the report)
    for vid, stamp in (("c_wide96", "STUDY TRIAL, not for construction: this frame does not pass its strength checks (docs/study/comparison.md)"),
                       ("d_open_8x8", "STUDY TRIAL, not for construction: a concept whose steel parts no engineer has designed (docs/study/comparison.md)")):
        pw = variant_params(next(v for v in load_variants() if v["id"] == vid))
        sheet = access.access_sheet(pw, geometry.build(pw), None, f"A1_access_{vid}")
        sheet.stamp = stamp
        sheet.save(OUT, size=(17, 11))
    pj = variant_params(next(v for v in load_variants() if v["id"] == "d_open_8x8"))
    joint = open_frame.joint_sheet(pj, geometry.build(pj), "D1_joints_d_open_8x8")
    joint.stamp = "STUDY SKETCH, not for construction or fabrication (docs/study/comparison.md)"
    joint.save(OUT, size=(17, 11))
    with (OUT / "rows.csv").open("w", newline="") as fh:
        fields = ["variant", "group", "item", "check", "demand", "capacity", "unit", "ratio", "combo", "applies", "note"]
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in results:
            for row in r.get("rows", []):
                w.writerow({"variant": r["id"], **row})


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ids", nargs="*", help="variant ids (default: all)")
    ap.add_argument("--jobs", type=int, default=0)
    ap.add_argument("--print", action="store_true", help="print one line per variant and write nothing")
    ap.add_argument("--doc-only", action="store_true", help="rewrite comparison.md from the stored variants.json without running anything")
    a = ap.parse_args(argv)
    from . import study_doc

    if a.doc_only:
        (OUT / "comparison.md").write_text(study_doc.markdown(json.loads((OUT / "variants.json").read_text())))
        return
    vs = load_variants()
    if a.ids:
        known = {v["id"] for v in vs}
        assert set(a.ids) <= known, sorted(set(a.ids) - known)
        vs = [v for v in vs if v["id"] in a.ids]
    import os

    jobs = a.jobs or min(len(vs), os.cpu_count() or 1)
    if jobs > 1:
        with ProcessPoolExecutor(jobs) as ex:
            results = list(ex.map(evaluate, vs))
    else:
        results = [evaluate(v) for v in vs]
    for r in results:
        f = _flat(r)
        print(f"{f['id']:32s} base {f['base_tight']} ({f['base_combo']}) play {f['base_play_worst']} max row {f['max_row_ratio']} over1 {f['rows_over_1']}"
              f" uplift {f['pier_uplift_lb']:.0f} lb")
    if a.print or a.ids:
        return
    write(results)
    (OUT / "comparison.md").write_text(study_doc.markdown(results))


if __name__ == "__main__":
    main()
