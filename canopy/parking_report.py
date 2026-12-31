"""Run the parking study and write docs/study/parking/:  python -m canopy.parking_report   (about a minute on 16 cores)

results.json (everything), concepts.csv, checks.csv, stalls.csv, cost.csv, solar.csv, sensitivity.csv, stakes.csv, drawings, comparison.md, field_sheet.md.
Inputs: design/parking.toml with the project's params, materials and equipment files. Nothing here changes the design as filed.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # one thread per process: the runs are spread over processes
    os.environ.setdefault(_v, "1")

import csv
import hashlib
import json
import math
import tomllib
from concurrent.futures import ProcessPoolExecutor

from . import bom, parking, parking_checks, parking_doc, parking_draw, solar
from .params import ROOT, P, _wrap

OUT = ROOT / "docs" / "study" / "parking"
INPUT_FILES = ("params.toml", "materials.toml", "equipment.toml", "parking.toml")
FT = 12.0
STOCK = {"2x6": (8, 10, 12, 14, 16, 18, 20)}  # ft; the longer 2x6 are ordinary stock, everything else 8 to 16


def fingerprint() -> str:
    """Of the input values, not of the files: comments may change."""
    vals = {n: tomllib.loads((ROOT / "design" / n).read_text()) for n in INPUT_FILES}
    return hashlib.sha256(json.dumps(vals, sort_keys=True).encode()).hexdigest()


# ---- quantities and cost -------------------------------------------------------------------------------------------------
def lumber(g: P, canopies: int) -> dict:
    """Stock lengths by first fit, longest piece first; one spare in twenty."""
    need: dict[str, list] = {}
    for q in g.members:
        extra = 1.0 if q.role in ("diag_ns", "diag_ew", "rafter_bent", "rafter_field", "post", "beam", "roof_diag") else 0.0
        need.setdefault(q.section, []).append(q.length + extra)
    out = {}
    for sec, pieces in sorted(need.items()):
        stock = STOCK.get(sec, (8, 10, 12, 14, 16))
        longest = stock[-1]
        bins: list[list[float]] = []
        for ln in sorted(pieces, reverse=True):
            assert ln <= longest * FT + 1e-6, f"{sec}: {ln:.0f} in is longer than {longest} ft stock"
            for b in bins:
                if sum(b) + len(b) * bom.KERF + ln <= longest * FT and ln < 8 * FT:
                    b.append(ln)
                    break
            else:
                bins.append([ln])
        lens = [next(s for s in stock if s * FT + 1e-6 >= sum(b) + (len(b) - 1) * bom.KERF) for b in bins]
        spare = math.ceil(len(lens) / 20)
        feet = (sum(lens) + spare * max(lens)) * canopies
        out[sec] = {"pieces": (len(lens) + spare) * canopies, "feet": feet, "usd": feet * bom.PRICE_PER_FT[sec],
                    "lengths": {f"{s} ft": lens.count(s) * canopies for s in sorted(set(lens))}}
    return out


def quantities(p: P, c: P, g: P) -> dict:
    k = c.common
    count = {r: sum(q.role == r for q in g.members) for r in sorted({q.role for q in g.members})}
    npost = len(g.post_x)
    beam_ends = 2 * (2 * (npost - 2) + 2)
    q = P(count=count, posts=2 * npost, piers=2 * npost, pairs=len(g.pairs), beam_bolts=beam_ends * k.beam_bolts_per_end, block_bolts=2 * npost * k.seat_block_bolts,
          sds_short=2 * sum(q.screws for q in g.pairs if q.role == "diag_ns" and not q.pack) + 4 * count.get("packing", 0), field_seats=2 * len(g.field_x), butt=2 * (npost - 2))
    q.sds_long = 2 * npost * 2 * k.post_top_screws_each_side + count.get("spacer", 0) * 8 + count.get("roof_block", 0) * 2 * k.roof_block_screws_each_side \
        + len(g.roof) * 2 * k.roof_diagonal_screws + count.get("pair_block", 0) * 4 + 2 * sum(q.screws for q in g.pairs if q.role == "diag_ew") + count["cleat"] * k.cleat_screw_columns * k.cleat_screw_rows
    q.sds_six = sum(2 * v.screws + 8 for v in g.pairs if v.pack)  # and four a side where the pairs cross
    if g.rail_u:
        q.rail_lines, rail_ln, feet_per_line = 4, g.array_w, npost + len(g.field_x) + npost  # a foot on every rafter it crosses
        q.rails = 12
        q.splices, q.mid, q.end, q.lfeet = 8, 4 * (g.cols - 1), 8, 4 * feet_per_line
    else:
        q.rail_lines, rail_ln = len(g.rail_x), g.slope_len
        q.lfeet = q.rail_lines * len([u for t in range(20) if (u := k.lfoot_spacing_in * (t + 0.5)) < g.lr - 6])  # as the blocks under them are laid out
        stock = p.rail.stock_length_in
        short = max(rail_ln - stock, 0) + 42.0  # joint moved into a span, clear of the end cantilever
        q.rails = q.rail_lines + math.ceil(q.rail_lines / (stock // short))
        q.splices, q.mid, q.end = q.rail_lines, q.rail_lines * (g.rows - 1), 2 * q.rail_lines
    q.rail_lugs = q.rail_lines
    ped = k.pedestal_square_in / 12
    dep = (g.con.pier_depth_in - k.pedestal_below_grade_in) / 12
    q.pier_ft3 = math.pi * (k.pier_dia_in / 24) ** 2 * dep + ped**2 * (g.z_pier_top + k.pedestal_below_grade_in) / 12
    q.concrete_yd3 = q.pier_ft3 * q.piers / 27
    q.excavation_yd3 = math.pi * (k.pier_dia_in / 24) ** 2 * (g.con.pier_depth_in + p.foundation.gravel_base_in) / 12 * q.piers / 27
    q.ties = 3 + math.ceil((g.con.pier_depth_in - 12) / p.foundation.rebar_tie_spacing_in)
    return q


def filed_bill() -> dict:
    """The filed bill of materials by category, and its auger rental, from bom/bom.csv."""
    cats: dict[str, float] = {}
    auger = 0.0
    with (ROOT / "bom" / "bom.csv").open() as fh:
        for r in csv.DictReader(fh):
            v = float(r["ext_cost_usd"])
            cats[r["category"]] = cats.get(r["category"], 0.0) + v
            if "auger" in r["item"] and r["category"].startswith("Equipment"):
                auger += v
    return {"categories": cats, "auger": auger}


def cost(p: P, c: P, g: P) -> dict:
    n = p.layout.modules
    k, co, q = c.common, c.cost, quantities(p, c, g)
    lum = lumber(g, n)
    bill = filed_bill()
    bolt = 2.2 + 0.72 * 14 + 0.75
    hw = [("MPB88Z post bases", q.posts * 300.0), ("3/4 in bolts with nuts", (q.beam_bolts + q.block_bolts) * bolt * co.waste),
          ("plate and round washers", (q.beam_bolts * 2 * 6.0 + q.block_bolts * 4 * 0.6) * co.waste), ("SDS 1/4 x 3-1/2 screws", q.sds_short * co.sds_short_usd * co.waste),
          ("SDS 1/4 x 6 screws", q.sds_six * co.sds_six_usd * co.waste), ("SDS 1/4 x 4-1/2 screws", q.sds_long * 1.10 * co.waste), ("H10AZ ties and nails", q.field_seats * k.ties_per_field_seat * (3.8 + 18 * 0.06) * co.waste),
          ("straps, nails, ply screws, preservative, flashing, pads, sealant", 960.0)]
    fnd = [("concrete, 12 % over", q.concrete_yd3 * 1.12 * 185.0), ("square top forms", q.piers * co.pedestal_form_usd),
           ("cage bars", q.piers * 8 * (g.con.pier_depth_in + 3) / 12 * 1.25 * 0.95), ("cage ties", q.piers * q.ties * 5.5), ("gravel, pads, wire, bagged mix", q.piers * 19.0)]
    rk = [("rails", q.rails * 68.0), ("splices", q.splices * 12.0), ("L-feet, lags and pads", q.lfeet * (6.3 + 1.6 + 0.5)), ("clamps", q.mid * 4.2 + q.end * 5.8), ("lugs and caps", q.rail_lugs * (co.extra_lug_usd + 2 * 1.35))]
    cats = bill["categories"]
    common = sum(v for a, v in cats.items() if a not in ("Lumber", "Structural hardware", "Foundations", "Racking")) - bill["auger"]
    groups = {"Timber": sum(v["usd"] for v in lum.values()), "Structural hardware": n * sum(v for _, v in hw), "Foundations": n * sum(v for _, v in fnd), "Racking": n * sum(v for _, v in rk),
              "Fabricated steel": 0.0, "Electrical, shutdown, site and rentals (as filed, no auger rental)": common}
    h = c.hours
    cnt = q.count
    blocks = sum(cnt.get(r, 0) for r in ("blocking", "pair_block", "roof_block", "spacer", "cleat")) + cnt["seat_block"] / 3 * 2
    hours = h.common + n * (q.piers * h.pier + q.posts * h.post + cnt["beam"] * h.beam_ply + (cnt["rafter_bent"] + cnt["rafter_field"]) * h.rafter + blocks * h.block + q.pairs * h.diagonal_pair
                            + len(g.roof) * h.roof_diagonal + 20 * h.panel + q.rail_lines * h.rail)
    return {"groups": groups, "total_usd": sum(groups.values()), "lumber": lum, "detail": {"hardware": [[a, n * b] for a, b in hw], "foundations": [[a, n * b] for a, b in fnd], "racking": [[a, n * b] for a, b in rk]},
            "hours": hours, "quantities": {a: b for a, b in q.items()}, "canopies": n}


def benchmarks(c: P) -> dict:
    """The design as filed and option D from the framing study, on the same common items, and a plain ground mount."""
    var = json.loads((ROOT / "docs" / "study" / "variants.json").read_text())
    var = var if isinstance(var, list) else var.get("variants", var)
    by = {v["id"]: v for v in (var.values() if isinstance(var, dict) else var) if isinstance(v, dict) and "id" in v}
    bill = filed_bill()
    cats = bill["categories"]
    electrical = sum(v for a, v in cats.items() if a.startswith(("Electrical", "Rapid")))
    gm = c.ground_mount
    h, t = c.hours, by["filed"]["cost"]["timber_pieces"]
    hours = h.common + 16 * (h.pier + h.post) + t["beam"] * h.beam_ply + (t["rafter_bent"] + t["rafter_field"]) * h.rafter + (t["blocking"] + t["blocking_seat"]) * h.block \
        + (t["brace_ew"] + t["brace_ns"]) * h.knee_brace + (t["seat_block"] + t["foot_block"]) / 3 * h.block * 2 + 40 * h.panel + 8 * h.rail
    filed = by["filed"]["cost"]
    return {"filed_usd": filed["total_usd"], "filed_same_auger_usd": filed["total_usd"] - bill["auger"], "filed_groups": filed["by_category"], "filed_hours": hours,
            "filed_rows_over": by["filed_adopted"]["rows_over_1"], "d_rows_over": by["d_open_8x8"]["rows_over_1"], "d_usd": by["d_open_8x8"]["cost"]["total_usd"], "d_same_auger_usd": by["d_open_8x8"]["cost"]["total_usd"] - bill["auger"],
            "ground_mount_usd": gm.kit_usd + gm.shipping_usd + gm.concrete_yd3 * 185.0 + electrical + 250.0, "electrical_usd": electrical}


# ---- energy ---------------------------------------------------------------------------------------------------------------
def energy(cid: str) -> dict:
    c = parking.inputs()
    if cid == "filed":
        from . import params
        p = params.load()
        r, open_sky = solar.simulate(p), solar.simulate(p, shading=False)
    else:
        con = parking.concept(cid)
        p = parking.parameters(c, con)
        g = parking.build(p, c, con)
        r, open_sky = solar.simulate(p, g=g), solar.simulate(p, shading=False, g=g)
    return {"annual_kwh": r.annual_kwh, "winter_kwh": r.winter_kwh, "monthly_kwh": r.monthly_kwh, "open_sky_kwh": open_sky.annual_kwh, "rear_gain": r.rear_gain}


# ---- running --------------------------------------------------------------------------------------------------------------
def tidy(v):
    """Rounded for the files, so that a rerun gives the same bytes on another machine."""
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, bool) or v is None or isinstance(v, (int, str)):
        return v
    if isinstance(v, float):
        return None if not math.isfinite(v) else (0.0 if abs(v) < 5e-4 else float(f"{v:.5g}"))
    if isinstance(v, dict):
        return {str(a): tidy(b) for a, b in v.items()}
    return [tidy(q) for q in v]


def shape(g: P) -> dict:
    return {"projection_ew_in": g.array_w, "projection_ns_in": g.plan_depth, "slope_len_in": g.slope_len, "rafter_in": g.lr, "post_x": g.post_x, "y_post": dict(g.y_post), "y_beam": dict(g.y_beam),
            "rear_drip_y": g.rear_drip, "front_drip_y": g.front_drip, "z_beam_top": dict(g.z_beam_top), "z_post_top": dict(g.z_post_top), "z_front_rafter_low": g.zc(g.lr * math.cos(g.theta)) - g.half_v,
            "rafter_gap_in": g.rafter_gap, "rail_x": g.rail_x, "rail_u": g.rail_u, "timbers": len(g.members), "mean_roof_height_in": g.mean_roof_height,
            "diagonals": {q.name: {"foot": list(q.a), "top": list(q.b), "angle_deg": q.angle, "cut_length_in": q.cut_length} for q in g.pairs}}


def run_all(jobs: int | None = None) -> dict:
    c = parking.inputs()
    sel = c.selected.id
    ids = [q.id for q in c.concepts]
    out: dict = {"inputs_sha256": fingerprint(), "selected": sel, "concepts": {}, "sensitivity": [], "benchmarks": benchmarks(c)}
    with ProcessPoolExecutor(jobs or min(os.cpu_count() or 4, 40)) as ex:
        runs = {(i, t): ex.submit(parking_checks.run_one, i, t) for i in ids for t in parking.RUNS}
        sens = {(s.key, t): ex.submit(parking_checks.run_one, s.get("concept", sel), t, dict(s.get("extra", {})), {a: tuple(b) if isinstance(b, list) else b for a, b in s.get("opts", {}).items()}, dict(s.get("common", {})))
                for s in c.sensitivity for t in parking.RUNS}
        gaps = {i: [ex.submit(parking_checks.play, i, w, j) for w, j in ((1.0, 1.0), (0.1, "sway"))] for i in (sel, "J15", c.current.id)}
        power = {i: ex.submit(energy, i) for i in [*ids, "filed"]}
        for con in c.concepts:
            p = parking.parameters(c, con)
            g = parking.build(p, c, con)
            rows, info = parking_checks.merge([runs[con.id, t].result() for t in parking.RUNS])
            rows.sort(key=lambda q: -q["ratio"] if math.isfinite(q["ratio"]) else -99.0)
            room = parking.parking(c, g)
            fit = parking.placements(p, c, g)
            out["concepts"][con.id] = {"title": con.title, "group": con.group, "layout": con.layout, "tilt_deg": con.tilt_deg, "con": dict(con), "shape": shape(g), "stalls": room.stalls, "tractor_stalls": room.tractor_stalls,
                                       "rows": rows, "rows_over_1": sum(not q["ratio"] <= 1.0 for q in rows), "max_ratio": rows[0]["ratio"], "info": info, "clashes": parking.clashes(g),
                                       "placements": fit, "placements_bad": sum(not q["ok"] for q in fit), "cost": cost(p, c, g), "energy": power[con.id].result()}
        for s in c.sensitivity:
            on = s.get("concept", sel)
            base = {(q["item"], q["check"]): q["ratio"] for q in out["concepts"][on]["rows"]}
            rows, info = parking_checks.merge([sens[s.key, t].result() for t in parking.RUNS])
            rows.sort(key=lambda q: -q["ratio"] if math.isfinite(q["ratio"]) else -99.0)
            hinge = [v for t, v in info["runs"].items() if t != "bases hold"]
            out["sensitivity"].append({"key": s.key, "concept": on, "name": s.name, "rows_over_1": sum(not q["ratio"] <= 1.0 for q in rows), "max_ratio": rows[0]["ratio"], "uplift_lb": max(v["uplift"] for v in hinge),
                                       "max_move_in": max(v["max_move_in"] for v in hinge),
                                       "worst": [{**{a: q[a] for a in ("item", "check", "ratio", "combo", "where")}, "base": base.get((q["item"], q["check"]))} for q in rows[:4]]})
        out["play"] = {i: max((q.result() for q in fs), key=lambda q: q["ratio"]) for i, fs in gaps.items()}
        out["filed_energy"] = power["filed"].result()
    return tidy(out)


def stakes(c: P, g: P) -> list[dict]:
    """Points to stake for one canopy, from its own centre line (east +) and the front (north) drip line (south -)."""
    pts = []

    def put(name, x, y, note=""):
        pts.append({"point": name, "east_ft": round(x / 12, 2), "south_of_front_drip_ft": round((g.front_drip - y) / 12, 2), "note": note})

    h = g.array_w / 2
    for a, x in (("W", -h), ("E", h)):
        put(f"front corner {a}", x, g.front_drip, "drip line of the panels")
        put(f"rear corner {a}", x, g.rear_drip, "drip line of the panels")
    for ln in "NS":
        for i, x in enumerate(g.post_x):
            put(f"post {ln}{i + 1}", x, g.y_post[ln], "pier centre, 36 in hole, 20 in square top")
    for s in parking.stalls(c, g):
        put(f"stall {s.bay + 1}: nose stop", s.x, s.rear_y + c.common.wheel_stop_clear_in, "nearest the nose may come")
    put("apron edge W", -h, g.front_drip + c.parking.apron_ft * 12, "level ground to here")
    put("apron edge E", h, g.front_drip + c.parking.apron_ft * 12, "level ground to here")
    return pts


def feet(v: float) -> str:
    from .drawings import ftin
    return ("-" if v < 0 else "") + ftin(abs(v) * 12)


def write_csv(path, rows: list[dict]) -> None:
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def write(res: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    con = res["concepts"]
    write_csv(OUT / "concepts.csv", [{"id": i, "title": v["title"], "tilt_deg": v["tilt_deg"], "panels": v["layout"], "roof_ew_ft": round(v["shape"]["projection_ew_in"] / 12, 1),
                                      "roof_ns_ft": round(v["shape"]["projection_ns_in"] / 12, 1), "tractor_stalls": v["tractor_stalls"], "rows": len(v["rows"]), "rows_over_1": v["rows_over_1"], "max_ratio": v["max_ratio"],
                                      "governing": f"{v['rows'][0]['item']}: {v['rows'][0]['check']}", "materials_usd": round(v["cost"]["total_usd"]), "annual_kwh": round(v["energy"]["annual_kwh"]), "winter_kwh": round(v["energy"]["winter_kwh"])}
                                     for i, v in con.items()])
    write_csv(OUT / "checks.csv", [{"concept": i, **q} for i, v in con.items() for q in v["rows"]])
    write_csv(OUT / "stalls.csv", [{"concept": i, "bay": s["bay"] + 1, "vehicle": t["vehicle"], "fits_inside_drip_line": t["fits"], "clear_width_above_in": s["width_above"], "clear_width_ground_in": s["width_ground"], "clear_depth_in": s["depth"],
                                    "side_room_after_allowances_in": t["side_room_after_allowances"], "outside_drip_line_in": t["outside_drip"], "headroom_after_allowance_in": t["headroom"], "one_side_free_in": t["one_side_bare"], "one_side_free_at_the_piers_in": t["one_side_pier"]}
                                   for i, v in con.items() for s in v["stalls"] for t in [s["tractor"], *s["cars"]]])
    write_csv(OUT / "cost.csv", [{"concept": i, "group": a, "usd_both_canopies": round(b)} for i, v in con.items() for a, b in v["cost"]["groups"].items()])
    write_csv(OUT / "solar.csv", [{"concept": i, "tilt_deg": v["tilt_deg"], **{m: round(e) for m, e in zip(solar.MONTHS, v["energy"]["monthly_kwh"])}, "annual_kwh": round(v["energy"]["annual_kwh"])} for i, v in con.items()])
    write_csv(OUT / "sensitivity.csv", [{"key": s["key"], "concept": s["concept"], "name": s["name"], "rows_over_1": s["rows_over_1"], "max_ratio": s["max_ratio"], "governing": f"{s['worst'][0]['item']}: {s['worst'][0]['check']}"} for s in res["sensitivity"]])
    c = parking.inputs()
    for cid in c.selected.draw:
        cc = parking.concept(cid)
        p = parking.parameters(c, cc)
        g = parking.build(p, c, cc)
        parking_draw.draw(p, c, g, OUT, full=cid != "E22")
        if cid == c.selected.id:
            pts = stakes(c, g)
            write_csv(OUT / "stakes.csv", pts)
            (OUT / "field_sheet.md").write_text(parking_doc.field_sheet(res, c, _wrap(res["concepts"][cid]), pts))
    (OUT / "comparison.md").write_text(parking_doc.markdown(res, c))


def main() -> None:
    res = run_all()
    write(res)
    for i, v in res["concepts"].items():
        print(f"{i:4} tractor stalls {v['tractor_stalls']}  rows over 1.00: {v['rows_over_1']} of {len(v['rows'])}  highest {v['max_ratio']}  ${v['cost']['total_usd']:,.0f}  {v['energy']['annual_kwh']:,.0f} kWh  clashes {len(v['clashes'])}  distances short {v['placements_bad']}")
    for s in res["sensitivity"]:
        print(f"  {s['key']:10} over 1.00: {s['rows_over_1']}  highest {s['max_ratio']}  {s['worst'][0]['item']}")


if __name__ == "__main__":
    main()
