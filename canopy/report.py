"""Regenerate every deliverable from design/params.toml.

    python -m canopy.report            # everything
    python -m canopy.report --no-cad   # skip the STEP model and renders (faster)
    python -m canopy.report --no-guide # skip the build-guide pictures (faster)

Writes docs/*.md, docs/calcs/*, docs/guide/*, bom/*.csv, cad/*.step and cad/drawings/*.
docs/review.md and docs/open_questions.md are written by hand and are not touched.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

from . import (
    bom,
    cad,
    design,
    docs,
    drawings,
    electrical,
    geometry,
    guide,
    loads,
    params,
    solar,
)
from .params import ROOT, P


def _plain(o):
    """Convert results to JSON-friendly values."""
    if hasattr(o, "keys"):
        return {k: _plain(o[k]) for k in o if not callable(o[k])}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        try:
            return _plain(o.item())
        except (ValueError, AttributeError):
            return str(o)
    if isinstance(o, float):
        return None if math.isinf(o) or math.isnan(o) else round(o, 4)
    if isinstance(o, (int, str, bool)) or o is None:
        return o
    return str(o)


def _csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or list(rows[0].keys())
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})


def options_study(p: P, g: P) -> list[dict]:
    """Size of each way of arranging the panels owned; for the layout decision."""
    lay = p.layout
    th = math.radians(lay.tilt_deg)
    n = p.panel.count_owned
    pl, pw_ = g.panel_l / 12, g.panel_w / 12
    gap_c, gap_r = lay.col_gap_in / 12, lay.row_gap_in / 12
    low = g.z_low_edge / 12

    def size(rows, cols):
        slope = rows * pl + (rows - 1) * gap_r
        return cols * pw_ + (cols - 1) * gap_c, slope, low + slope * math.sin(th), slope * math.cos(th)

    spacing = solar.row_shading_spacing_ft(p)
    w4, _s4, h4, d4 = size(4, n // 4)
    w2, _s2, h2, d2 = size(2, n // 2)
    wm, _sm, hm, dm = size(2, n // 4)
    return [
        {"option": "A", "layout": f"One canopy, 4 rows x {n // 4}", "length_ft": w4, "depth_ft": d4, "high_edge_ft": h4, "mutual_shading": "none",
             "verdict": "Rejected: high edge near 20 ft, rafters over 25 ft long, wind load on the frame roughly doubles per post line"},
        {"option": "B", "layout": f"One canopy, 2 rows x {n // 2}", "length_ft": w2, "depth_ft": d2, "high_edge_ft": h2, "mutual_shading": "none",
             "verdict": "Workable: same parts as C in one 75 ft run; no chance to build one and learn, no lane"},
        {"option": "C", "layout": f"Two canopies, 2 rows x {n // 4}, end to end (chosen)", "length_ft": g.site_length / 12, "depth_ft": dm, "high_edge_ft": hm,
             "mutual_shading": "none", "verdict": "Chosen: two identical builds, one inverter each, drive-through lane between"},
        {"option": "D", "layout": f"Two canopies, 2 rows x {n // 4}, one behind the other", "length_ft": wm, "depth_ft": 2 * dm + spacing, "high_edge_ft": hm,
             "mutual_shading": f"needs {spacing:.0f} ft between rows to clear the winter-solstice midday shadow; still shades early and late in winter",
             "verdict": "Rejected: loses winter production and uses more ground for no structural saving"},
    ]


def _taller_frame(p: P, d: P) -> P:
    """The same checks with the frame raised to the alternative clear height (not built; reported in the proposal)."""
    alt = design.run(params.load(**{"frame.clear_height_in": p.frame.clear_height_alt_in}))
    changed = [(a, b) for a, b in zip(alt.rows, d.rows, strict=True) if abs(a.ratio - b.ratio) > 0.005]
    worst, before = max(changed, key=lambda t: t[0].ratio)
    return P(clear_in=p.frame.clear_height_alt_in, worst=worst, worst_before=before.ratio, failing=[r for r in alt.rows if r.ratio > 1.0])


def run(with_cad: bool = True, out_root: Path = ROOT, with_guide: bool = True) -> P:
    p = params.load()
    g = geometry.build(p)
    d = design.run(p)
    taller = _taller_frame(p, d)
    e = electrical.run(p, g)
    b = bom.build(p, g, e)
    sol = P(
        base=solar.simulate(p),
        unshaded=solar.simulate(p, shading=False),
        monofacial=solar.simulate(p, shading=False, bifacial=False),
        tilt=solar.tilt_sweep(p).to_dict("records"),
        azimuth=solar.azimuth_sweep(p).to_dict("records"),
        setback=solar.setback_sweep(p).to_dict("records"),
        row_spacing_ft=solar.row_shading_spacing_ft(p),
    )
    pv = json.loads((ROOT / "references/weather/pvwatts_v8_crosscheck_tilt25.json").read_text())
    sol.pvwatts_kwh = float(sum(pv["ac_monthly_kwh"]))
    sol.pvwatts_tilt = float(pv["inputs"]["tilt"])  # the saved response is for this tilt: compare the two models at it
    sol.crosscheck = solar.simulate(p, tilt=sol.pvwatts_tilt, shading=False)
    sol.crosscheck_mono = solar.simulate(p, tilt=sol.pvwatts_tilt, shading=False, bifacial=False)
    sol.pvwatts_losses_pct = float(pv["inputs"]["losses"])
    opts = options_study(p, g)
    ctx = P(p=p, g=g, d=d, e=e, b=b, sol=sol, opts=opts, taller=taller, geo=geometry.summary(p, g), lsum=loads.summary(p, g))

    # ---- tables ---------------------------------------------------------------
    bom_dir = out_root / "bom"
    _csv(bom_dir / "bom.csv", b["items"])
    _csv(bom_dir / "cut_list.csv", b.cut_list)
    _csv(bom_dir / "hardware.csv", b.hardware)
    _csv(bom_dir / "owned_equipment.csv", docs.OWNED_EQUIPMENT)
    calc = out_root / "docs" / "calcs"
    check_rows = [dict(discipline="structural", **{k: r[k] for k in ("group", "item", "check", "demand", "capacity", "unit", "ratio", "combo", "ref", "note")})
                  for r in d.rows]
    check_rows += [dict(discipline="electrical", **{k: r[k] for k in ("group", "item", "check", "demand", "capacity", "unit", "ratio", "combo", "ref", "note")})
                   for r in e.rows]
    _csv(calc / "checks.csv", check_rows)
    _csv(calc / "reactions.csv", [{"combination": cb, "post": node, "fx_east_lb": v[0], "fy_up_lb": v[1], "fz_south_lb": v[2], "mx_lb_in": v[3], "mz_lb_in": v[4]}
                                  for cb, nodes in d.info.reactions.items() for node, v in nodes.items()])
    # the reactions behind the post-base row: bases as springs of the published stiffness, for both torsion cases of the posts
    _csv(calc / "reactions_spring_base.csv", [
        {"posts_torsional_stiffness": "solid" if case == "solid" else f"{p.design_criteria.post_torsion_sway_factor:g} of solid", "combination": cb, "post": node,
         "fx_east_lb": v[0], "fy_up_lb": v[1], "fz_south_lb": v[2], "mx_lb_in": v[3], "mz_lb_in": v[4]}
        for case, by_combo in d.info.reactions_spring.items() for cb, nodes in by_combo.items() for node, v in nodes.items()])
    _csv(calc / "members.csv", [{"id": m.id, "role": m.role, "section": m.section, "length_in": m.length_in, "stock_ft": m.stock_ft,
                                     "x0": m.p0[0], "y0": m.p0[1], "z0": m.p0[2], "x1": m.p1[0], "y1": m.p1[1], "z1": m.p1[2]} for m in g.members])
    _csv(calc / "bolts.csv", [{"use": q.use, "post": q.post or "", "axis": "east-west" if q.axis == "x" else "north-south", "dia_in": q.dia,
                               "x": q.pos[0], "y": q.pos[1], "z": q.pos[2], "grip_in": q.grip, "pieces_in": " + ".join(f"{t:g}" for t in q.plies)} for q in g.bolts])
    _csv(calc / "screws.csv", [{"use": q.use, "at": q.post, "driven_from": "west face" if q.side == "W" else "east face", "length_in": q.length,
                                "x": q.pos[0], "y": q.pos[1], "z": q.pos[2]} for q in g.screws]
         + [{"use": q.use, "at": f"{'south' if q.line == 'S' else 'north'} beam, {'west' if q.side == 'W' else 'east'} of the joint at x = {q.joint_x:g}",
             "driven_from": f"{q.face} face", "length_in": q.length, "x": q.pos[0], "y": q.pos[1], "z": q.pos[2]} for q in g.ply_screws])
    hourly = sol.base.hourly_ac_kw
    monthly_rows = [{"month": i + 1, "ac_kwh": sol.base.monthly_kwh[i], "ac_kwh_unshaded": sol.unshaded.monthly_kwh[i]} for i in range(12)]
    _csv(calc / "solar_monthly.csv", monthly_rows)
    results = {
        "geometry": ctx.geo,
        "loads": {"wind": _plain(d.wind), "snow": _plain(d.snow), "dead": _plain(d.dead), "seismic": _plain(d.info.seismic), "module_weight_lb": float(d.info.weight_lb)},
        "structural": {"max_ratio": float(d.max_ratio), "deflections_in": _plain(d.defl), "checks": [_plain(r) for r in d.rows]},
        "electrical": {"max_ratio": float(e.max_ratio), "values": _plain({k: v for k, v in e.items() if k != "rows"}), "checks": [_plain(r) for r in e.rows]},
        "solar": {"annual_kwh": sol.base.annual_kwh, "specific_yield_kwh_per_kw": sol.base.specific_yield, "monthly_kwh": sol.base.monthly_kwh,
                   "winter_kwh": sol.base.winter_kwh, "rear_gain": sol.base.rear_gain, "wiring_loss": sol.base.wiring_loss, "peak_ac_kw": sol.base.peak_ac_kw,
                   "unshaded_kwh": sol.unshaded.annual_kwh, "monofacial_kwh": sol.monofacial.annual_kwh, "pvwatts_v8_kwh": sol.pvwatts_kwh,
                   "hours_simulated": len(hourly), "tilt_sweep": sol.tilt, "azimuth_sweep": sol.azimuth, "setback_sweep": sol.setback},
        "bom": {"cost_by_category": b.cost_by_category, "cost_total": b.cost_total, "concrete_yd3": b.concrete_yd3},
        "layout_options": opts,
    }
    (calc / "results.json").write_text(json.dumps(_plain(results), indent=1) + "\n")

    # ---- documents -------------------------------------------------------------
    for name, text in docs.build_all(ctx).items():
        path = out_root / "docs" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    # ---- illustrated build guide ----------------------------------------------------
    kit = guide.Kit(p, g, b)
    (out_root / "docs" / "build_guide.md").write_text(guide.markdown(kit, docs.failing_banner(ctx) + docs.open_notice(ctx)))
    (out_root / "docs" / "guide").mkdir(parents=True, exist_ok=True)
    (out_root / "docs" / "guide" / "steps.json").write_text(guide.steps_json(kit))
    if with_guide:
        guide.render(kit, out_root / "docs" / "guide")

    # ---- CAD and drawings --------------------------------------------------------
    drawings.make_all(p, g, out_root / "cad" / "drawings", e)
    if with_cad:
        cad.run(p, out_root / "cad")
    ctx.results = results
    return ctx


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--no-cad", action="store_true", help="skip the STEP model and OpenSCAD renders")
    ap.add_argument("--no-guide", action="store_true", help="skip the build-guide pictures")
    a = ap.parse_args()
    ctx = run(with_cad=not a.no_cad, with_guide=not a.no_guide)
    worst = max(ctx.d.rows, key=lambda r: r.ratio)
    print(f"structural: {len(ctx.d.rows)} checks, worst {worst.ratio:.2f} ({worst.item}: {worst.check})")
    print(f"electrical: {len(ctx.e.rows)} checks, worst {ctx.e.max_ratio:.2f}")
    print(f"solar: {ctx.sol.base.annual_kwh:,.0f} kWh/yr ({ctx.sol.base.specific_yield:,.0f} kWh/kW)")
    print(f"materials to buy: about ${ctx.b.cost_total:,.0f}")
    failing = [r for r in list(ctx.d.rows) + list(ctx.e.rows) if r.ratio > 1.0]
    for r in failing:
        print(f"FAILS: {r.item}: {r.check} = {r.ratio:.2f}")
    raise SystemExit(1 if failing else 0)


if __name__ == "__main__":
    main()
