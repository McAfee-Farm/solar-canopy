"""First look at the simplest canopy (S6): galvanized steel posts standing in concrete, a timber roof on top, no diagonals and no post bases.

    python -m canopy.simplest        # under a minute; writes docs/study/simplest/results.csv and S6_iso.png

It borrows the frame, loads and combinations of the parking study (layout E22 with its diagonals left out) and swaps the posts for steel tubes held at the pier.
The drag is still that of 8x8 posts and doubled bent rafters, which is more than the real thing has. Checked here: post, sway, pier depth, beam, forces at the post tops.
NOT checked here: the saddles, the rafters and their ties for this spacing, and the concrete around the post. A concept, not a design.
"""

from __future__ import annotations

import csv
import math
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import foundation, guide_pic, parking, timber
from . import render3d as r3
from .geometry import SECTIONS
from .params import ROOT, P

OUT = ROOT / "docs" / "study" / "simplest"
TUBE = P(name="HSS 6x6x1/4", side=6.0, a=5.24, i=28.6, z=11.2, fy=50.0)  # AISC Manual Table 1-12, ASTM A500 Grade C
E_STEEL = 29e6
PIER_DIA_FT = 3.0  # the auger on the farm
RAFTERS = 10
CASES = [  # clear height under the low beam, wind mph, harsh wind readings (E-9, E-18), spring of the pier against turning lb-in/rad (ASSUMED soft case)
    (66.0, 115, False, 1e9), (78.0, 115, False, 1e9), (90.0, 115, False, 1e9), (78.0, 115, True, 1e9), (78.0, 107, True, 1e9), (78.0, 115, False, 2e7)]


def concept(c: P) -> P:
    e = next(q for q in c.concepts if q.id == "E22")
    return P({**e, "id": "S6", "title": "steel posts, no diagonals", "posts_x": [-144.0, 0.0, 144.0], "beam_end_x": 224.0, "rear": [], "roof": []})


def setup(clear: float, wind: float) -> tuple[P, P, P, P]:
    c = parking.inputs()
    c.common.update(clear_height_in=clear)
    con = concept(c)
    p = parking.parameters(c, con, {"design_criteria.wind_speed_mph": wind})
    return p, c, con, parking.build(p, c, con)


def run(clear: float, wind: float, harsh: bool, spring: float) -> dict:
    p, c, con, g = setup(clear, wind)
    m, meta = parking.model(p, c, con, g, weak=0.1, drop=tuple(q.name for q in g.pairs), **({"ribs": True, "shelter": 0.5} if harsh else {}))
    ew = timber.adjusted("8x8", 1.0).e  # the model's posts are wood: scale the section instead
    s = m.sections["post"]
    s.A = TUBE.a * 490 / timber.materials().general.density_pcf
    s.Iy = s.Iz = TUBE.i * E_STEEL / ew
    s.J = 1.6 * TUBE.i * 11.2e6 / (ew / 16)
    for b in meta.bases:
        m.def_support(b, True, True, True, False, True, False)
        m.def_support_spring(b, "RX", spring)
        m.def_support_spring(b, "RZ", spring)
    m.analyze_linear(check_statics=False)
    o = dict.fromkeys(("moment_lbft", "shear_lb", "uplift_lb", "download_lb", "sway_in", "pier_ft_doubled", "pier_ft_single"), 0.0)

    def top(key, v):
        o[key] = max(o[key], float(v))

    for cb in meta.combos:
        if cb.kind != "frame":
            continue
        for b in meta.bases:
            n = m.nodes[b]
            rx, ry, rz, mx, mz = (float(getattr(n, a)[cb.name]) for a in ("RxnFX", "RxnFY", "RxnFZ", "RxnMX", "RxnMZ"))
            v, mo = math.hypot(rx, rz), math.hypot(mx, mz) / 12
            top("moment_lbft", mo)
            top("shear_lb", v)
            top("uplift_lb", -ry)
            top("download_lb", ry)
            for key, dbl in (("pier_ft_doubled", True), ("pier_ft_single", False)):
                if v > 1:
                    top(key, foundation.embedment_required_ft(v, g.z_pier_top / 12 + mo / v, PIER_DIA_FT, p.foundation.soil_lateral_psf_per_ft, doubled=dbl))
        for q in meta.posts:
            n = m.nodes[q.top]
            top("sway_in", math.hypot(float(n.DX[cb.name]), float(n.DZ[cb.name])))
    cap = TUBE.z * TUBE.fy * 1000 / 1.67 / 12
    tall = (g.z_post_top["N"] - g.z_pier_top) / 12
    return {"clear_height_in": clear, "wind_mph": wind, "harsh_wind": harsh, "pier_spring_lbin_per_rad": f"{spring:.0e}", **{a: round(b, 2 if b < 100 else 0) for a, b in o.items()},
            "post_bending_ratio": round(o["moment_lbft"] / cap, 2), "post_bending_if_each_stood_alone": round(o["shear_lb"] * tall / cap, 2)}


def picture(clear: float = 78.0) -> None:
    p, _, con, g = setup(clear, 115)
    slope, up = np.array([0, math.cos(g.theta), math.sin(g.theta)]), np.array([0, -math.sin(g.theta), math.cos(g.theta)])
    t, d = SECTIONS["2x12"]
    frame = []
    for ln in "SN":
        y, zt = g.y_beam[ln], g.z_beam_top[ln]
        for q in (-1, 0, 1):
            frame.append(r3.Solid(f"b{ln}{q}", r3.box((0, y + q * t, zt - d / 2), (1, 0, 0), (0, 0, 1), (2 * con.beam_end_x, t, d)), "built"))
        for i, x in enumerate(g.post_x):
            frame.append(r3.Solid(f"p{ln}{i}", r3.box((x, y, (zt - d) / 2), (0, 0, 1), (0, 1, 0), (zt - d, TUBE.side, TUBE.side)), "steel"))
            for s in (-1, 1):
                frame.append(r3.Solid(f"s{ln}{i}{s}", r3.box((x, y + s * (1.5 * t + 0.125), zt - d + 4), (1, 0, 0), (0, 0, 1), (6, 0.25, 8)), "steel_new"))
            frame.append(r3.Solid(f"c{ln}{i}", r3.prism((x, y, 0), (x, y, 4), 18, 32), "concrete", True))
    for i in range(RAFTERS):
        x = -g.array_w / 2 + 6 + i * (g.array_w - 12) / (RAFTERS - 1)
        frame.append(r3.Solid(f"r{i}", r3.box(np.array([x, 0, g.zc(0)]) + g.lr / 2 * slope, slope, up, (g.lr, t, d)), "new"))
    lift = d / 2 + p.frame.stack_rafter_to_panel_in + g.panel_t / 2
    roof = [r3.Solid(f"q{i}", r3.box(np.array([x + w / 2, 0, g.zc(0)]) + (u + h / 2) * slope + lift * up, (1, 0, 0), up, (w, h, g.panel_t)), "panel") for i, (x, u, w, h) in enumerate(g.panels)]
    focus = [v for q in [*frame, *roof] for f in q.faces for v in f]
    pic = guide_pic.Pic()
    pic.view([*frame, *roof], r3.Camera(150, 28), focus, (20, 100, 780, 800), margin=8)
    pic.view(frame, r3.Camera(35, 20), focus, (800, 100, 780, 800), margin=8)
    pic.text((20, 24), "FIRST IDEA - NOT FOR CONSTRUCTION. Not designed or reviewed yet. The construction hold stands.", 14, color=guide_pic.RED, weight="bold")
    pic.text((20, 62), f"S6: one canopy on six steel posts, no diagonals, {con.tilt_deg:g} degrees, {clear:g} in clear under the low beam", 17, weight="bold")
    pic.text((410, 880), "from the south-east, with its 20 panels", 15, ha="center")
    pic.text((1190, 880), "from the north-east, without the panels", 15, ha="center")
    pic.text((20, 940), "Grey posts: 6 in galvanized steel tube, standing in 36 in round concrete. Red: steel saddles. Yellow: rafters. Light: beams.", 13)
    pic.text((20, 970), "Blocking, ties, bolts, rails and the concrete below the ground are not drawn. The second canopy is the same.", 13)
    pic.save(OUT / "S6_iso.png")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(min(len(CASES), os.cpu_count() or 2)) as ex:
        rows = list(ex.map(run, *zip(*CASES, strict=True)))
    with (OUT / "results.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    picture()
    for q in rows:
        print(q)


if __name__ == "__main__":
    main()
