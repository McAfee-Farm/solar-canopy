"""Design loads: ASCE 7-16 wind on an open monoslope free roof, snow, dead, roof live.

Sign convention for net pressure coefficients CN (ASCE 7-16 Fig. 27.3-4): positive
acts toward the top surface (pushes the roof down), negative acts away (uplift).
gamma = 0: wind blows onto the HIGH edge (from the north for a south-facing array)
and produces uplift. gamma = 180: wind onto the low edge (from the south), downward.
"""

from __future__ import annotations

import itertools
import math

from .geometry import SECTIONS
from .params import P

# ASCE 7-16 Fig. 27.3-4, monoslope free roofs, MWFRS: (CNW, CNL)
# keys: roof angle -> (gamma, flow, case)
FIG_27_3_4 = {
    15.0: {(0, "clear", "A"): (-0.9, -1.3), (0, "clear", "B"): (-1.9, 0.0),
           (0, "obstructed", "A"): (-1.1, -1.5), (0, "obstructed", "B"): (-2.1, -0.6),
           (180, "clear", "A"): (1.3, 1.6), (180, "clear", "B"): (1.8, 0.6),
           (180, "obstructed", "A"): (0.4, -1.1), (180, "obstructed", "B"): (1.2, -0.3)},
    22.5: {(0, "clear", "A"): (-1.5, -1.6), (0, "clear", "B"): (-2.4, -0.3),
           (0, "obstructed", "A"): (-1.5, -1.7), (0, "obstructed", "B"): (-2.3, -0.9),
           (180, "clear", "A"): (1.7, 1.8), (180, "clear", "B"): (2.2, 0.7),
           (180, "obstructed", "A"): (0.5, -1.0), (180, "obstructed", "B"): (1.3, 0.0)},
    30.0: {(0, "clear", "A"): (-1.8, -1.8), (0, "clear", "B"): (-2.5, -0.5),
           (0, "obstructed", "A"): (-1.5, -1.8), (0, "obstructed", "B"): (-2.3, -1.1),
           (180, "clear", "A"): (2.1, 2.1), (180, "clear", "B"): (2.6, 1.0),
           (180, "obstructed", "A"): (0.6, -1.0), (180, "obstructed", "B"): (1.6, 0.1)},
    37.5: {(0, "clear", "A"): (-1.8, -1.8), (0, "clear", "B"): (-2.4, -0.6),
           (0, "obstructed", "A"): (-1.5, -1.8), (0, "obstructed", "B"): (-2.2, -1.1),
           (180, "clear", "A"): (2.1, 2.2), (180, "clear", "B"): (2.7, 1.1),
           (180, "obstructed", "A"): (0.7, -0.9), (180, "obstructed", "B"): (1.9, 0.3)},
}

# ASCE 7-16 Fig. 30.7-1, monoslope free roofs, components and cladding: (positive, negative)
# keys: roof angle -> flow -> zone 1 value for effective wind area > 4a^2.
# Zone 2 = 1.5 x zone 1 and zone 3 = 2.0 x zone 1 for small areas, as tabulated.
FIG_30_7_1_ZONE1 = {
    0.0: {"clear": (1.2, -1.1), "obstructed": (0.5, -1.2)},
    7.5: {"clear": (1.6, -1.4), "obstructed": (0.8, -1.7)},
    15.0: {"clear": (1.8, -1.9), "obstructed": (1.2, -2.1)},
    30.0: {"clear": (2.6, -2.5), "obstructed": (1.6, -2.3)},
    45.0: {"clear": (2.6, -2.3), "obstructed": (2.1, -1.9)},
}
FIG_30_7_1_ZONE2 = {
    0.0: {"clear": (1.8, -1.7), "obstructed": (0.8, -1.8)},
    7.5: {"clear": (2.4, -2.1), "obstructed": (1.2, -2.6)},
    15.0: {"clear": (2.7, -2.9), "obstructed": (1.8, -3.2)},
    30.0: {"clear": (3.9, -3.8), "obstructed": (2.4, -3.5)},
    45.0: {"clear": (3.9, -3.5), "obstructed": (3.2, -2.9)},
}
FIG_30_7_1_ZONE3 = {
    0.0: {"clear": (2.4, -3.3), "obstructed": (1.0, -3.6)},
    7.5: {"clear": (3.2, -4.2), "obstructed": (1.6, -5.1)},
    15.0: {"clear": (3.6, -3.8), "obstructed": (2.4, -4.2)},
    30.0: {"clear": (5.2, -5.0), "obstructed": (3.2, -4.6)},
    45.0: {"clear": (5.2, -4.6), "obstructed": (4.2, -3.8)},
}


def _interp(table: dict, angle: float, key):
    angles = sorted(table)
    if not angles[0] <= angle <= angles[-1]:
        raise ValueError(f"roof angle {angle} outside tabulated range")
    for a, b in itertools.pairwise(angles):
        if a <= angle <= b:
            f = (angle - a) / (b - a)
            va, vb = table[a][key], table[b][key]
            return tuple(x + f * (y - x) for x, y in zip(va, vb))
    raise AssertionError


def kz(height_ft: float, exposure: str = "C") -> float:
    """Velocity pressure exposure coefficient, ASCE 7-16 Table 26.10-1."""
    alpha, zg = {"B": (7.0, 1200.0), "C": (9.5, 900.0), "D": (11.5, 700.0)}[exposure]
    return 2.01 * (max(height_ft, 15.0) / zg) ** (2 / alpha)


def velocity_pressure(p: P, height_ft: float) -> float:
    """qh in psf, ASCE 7-16 Eq. 26.10-1."""
    c = p.design_criteria
    return 0.00256 * kz(height_ft, c.exposure) * c.kzt * c.kd * c.ke * c.wind_speed_mph**2


def wind(p: P, g: P) -> P:
    c = p.design_criteria
    tilt = p.layout.tilt_deg
    h_ft = g.mean_roof_height / 12
    qh = velocity_pressure(p, h_ft)
    w = P(h_ft=h_ft, kz=kz(h_ft, c.exposure), qh_psf=qh, g=c.gust_factor)
    w.patterns = []
    for gamma in (0, 180):
        for flow in ("clear", "obstructed"):
            for case in ("A", "B"):
                cnw, cnl = _interp(FIG_27_3_4, tilt, (gamma, flow, case))
                w.patterns.append(P(name=f"W{gamma}{flow[0].upper()}{case}", gamma=gamma, flow=flow, case=case,
                                    cnw=cnw, cnl=cnl, pw_psf=qh * c.gust_factor * cnw, pl_psf=qh * c.gust_factor * cnl))
    # components and cladding
    least = min(g.plan_depth, g.array_w) / 12
    a = max(min(0.1 * least, 0.4 * h_ft), 0.04 * least, 3.0)
    w.cc_a_ft = a
    w.cc = P()
    for zone, table in (("zone1", FIG_30_7_1_ZONE1), ("zone2", FIG_30_7_1_ZONE2), ("zone3", FIG_30_7_1_ZONE3)):
        pos = max(_interp(table, tilt, f)[0] for f in ("clear", "obstructed"))
        neg = min(_interp(table, tilt, f)[1] for f in ("clear", "obstructed"))
        w.cc[zone] = P(cn_pos=pos, cn_neg=neg, p_pos_psf=qh * c.gust_factor * pos, p_neg_psf=qh * c.gust_factor * neg)
    # East-west wind (along the canopy). Horizontal force from force coefficients on the members that
    # face the wind (ASCE 7-16 29.4), not less than the 27.1.5 minimum; roof pressure from Fig. 27.3-7.
    f = p.frame
    npost = 2 * (f.bays + 1)
    depth = (g.rafter_d + f.stack_rafter_to_panel_in + g.panel_t) / 12
    post_h = (g.z_post_s_top + g.z_post_n_top) / 2 / 12
    a_post = npost * post_h * g.post_w / 12
    a_edge = g.slope_len / 12 * depth  # windward rafter, rail ends and panel edge
    a_rafters = (len(g.rafter_x) - 1) * p.frame.rafter_length_in / 12 * g.rafter_d / 12  # rafters behind it
    brace_d = SECTIONS[f.brace_ns][1] / 12
    a_braces = (f.bays + 1) * (g.brace_ns.S.length + g.brace_ns.N.length) / 12 * brace_d  # one of each pair; its twin is in its lee
    qg = qh * c.gust_factor
    parts = [("posts", a_post, 1.0), ("windward roof edge", a_edge, 1.0), ("rafters behind the edge", a_rafters, c.ew_shielding_factor),
             ("north-south braces", a_braces, 1.0)]
    w.ew_parts = [P(name=n, area_ft2=a_, factor=k, force_lb=qg * c.ew_cf_member * a_ * k) for n, a_, k in parts]
    w.ew_cf_lb = sum(q.force_lb for q in w.ew_parts)
    w.ew_projected_ft2 = a_edge + a_post
    w.ew_min_lb = c.min_wind_psf * w.ew_projected_ft2
    w.ew_lateral_lb = max(w.ew_cf_lb, w.ew_min_lb)
    w.ew_roof = P(cn_neg=list(c.ew_roof_cn_neg), cn_pos=list(c.ew_roof_cn_pos), p_neg_psf=[qg * v for v in c.ew_roof_cn_neg],
                  p_pos_psf=[qg * v for v in c.ew_roof_cn_pos], zone_ft=h_ft)
    w.ew_patterns = [f"W{d}{sg}" for d in "EW" for sg in "+-"]
    return w


def ew_roof_pressure(w: P, g: P, pattern: str, x_in: float) -> float:
    """Roof pressure (psf, + toward the top surface) at east-west position x for wind along the canopy."""
    dist_ft = ((x_in if pattern[1] == "E" else -x_in) + g.array_w / 2) / 12  # from the windward edge
    zone = min(int(dist_ft // w.ew_roof.zone_ft), 2)
    return (w.ew_roof.p_pos_psf if pattern.endswith("+") else w.ew_roof.p_neg_psf)[zone]


def cc_coefficient(w: P, area_ft2: float, zone: int) -> tuple[float, float]:
    """(CN+, CN-) for a component with the given effective wind area in a roof zone."""
    a2 = w.cc_a_ft**2
    if area_ft2 > 4 * a2:
        z = "zone1"
    elif area_ft2 > a2:
        z = "zone1" if zone == 1 else "zone2"
    else:
        z = f"zone{zone}"
    return w.cc[z].cn_pos, w.cc[z].cn_neg


def snow(p: P, g: P) -> P:
    """Roof snow load on horizontal projection, ASCE 7-16 Ch. 7."""
    c = p.design_criteria
    pf = 0.7 * c.snow_ce * c.snow_ct * c.snow_is * c.ground_snow_psf
    tilt = p.layout.tilt_deg
    # Fig. 7.4-1c, cold roof Ct = 1.2: slippery 1.0 to 15 deg then linear to 0 at 70; otherwise 1.0 to 45 deg
    cs_slip = 1.0 if tilt <= 15 else max(0.0, 1 - (tilt - 15) / 55)
    cs_other = 1.0 if tilt <= 45 else max(0.0, 1 - (tilt - 45) / 25)
    cs = cs_slip if c.snow_slippery_reduction else cs_other
    return P(pf_psf=pf, cs=cs, cs_slippery=cs_slip, ps_psf=cs * pf, ps_slippery_psf=cs_slip * pf)


def dead(p: P, g: P) -> P:
    """Superimposed dead load on the roof surface (psf of slope area); framing self-weight is added by the frame model."""
    n = p.layout.rows * p.layout.cols
    panels = n * p.panel.weight_lb
    rails = len(g.rail_u) * g.rail_len / 12 * p.rail.weight_plf
    hardware = p.frame.hardware_lb_per_panel * n
    total = panels + rails + hardware
    return P(panels_lb=panels, rails_lb=rails, hardware_lb=hardware, total_lb=total, psf=total / g.area_ft2)


def seismic(p: P, weight_lb: float) -> P:
    """Equivalent lateral force, for comparison with wind only."""
    c = p.design_criteria
    cs = c.seismic_sds / c.seismic_r
    return P(cs=cs, v_lb=cs * weight_lb, v_asd_lb=0.7 * cs * weight_lb)


def combinations(w: P) -> list[P]:
    """ASD combinations, ASCE 7-16 2.4.1, with the NDS load duration factor of each.

    kind: 'frame' combinations use main-frame wind patterns and apply to everything;
    'cc' combinations use component pressures and apply to rafters, beams and their
    connections only.
    """
    out = [
        P(name="D", factors={"D": 1.0}, cd=0.9, kind="frame"),
        P(name="D+S", factors={"D": 1.0, "S": 1.0}, cd=1.15, kind="frame"),
        P(name="D+Lr", factors={"D": 1.0, "Lr": 1.0}, cd=1.25, kind="frame"),
    ]
    for pat in w.patterns:
        n = pat.name
        out += [
            P(name=f"D+0.6{n}", factors={"D": 1.0, n: 0.6}, cd=1.6, kind="frame"),
            P(name=f"D+0.45{n}+0.75S", factors={"D": 1.0, n: 0.45, "S": 0.75}, cd=1.6, kind="frame"),
            P(name=f"0.6D+0.6{n}", factors={"Dmin": 0.6, n: 0.6}, cd=1.6, kind="frame"),
        ]
    for n in w.ew_patterns:  # wind along the canopy: horizontal force with roof pressure up (-) or down (+)
        out += [
            P(name=f"D+0.6{n}", factors={"D": 1.0, n: 0.6}, cd=1.6, kind="frame"),
            P(name=f"D+0.45{n}+0.75S", factors={"D": 1.0, n: 0.45, "S": 0.75}, cd=1.6, kind="frame"),
            P(name=f"0.6D+0.6{n}", factors={"Dmin": 0.6, n: 0.6}, cd=1.6, kind="frame"),
        ]
    out += [
        P(name="D+0.6Wcc+", factors={"D": 1.0, "Wcc+": 0.6}, cd=1.6, kind="cc"),
        P(name="D+0.45Wcc++0.75S", factors={"D": 1.0, "Wcc+": 0.45, "S": 0.75}, cd=1.6, kind="cc"),
        P(name="0.6D+0.6Wcc-", factors={"Dmin": 0.6, "Wcc-": 0.6}, cd=1.6, kind="cc"),
    ]
    return out


def summary(p: P, g: P) -> P:
    w, s, d = wind(p, g), snow(p, g), dead(p, g)
    th = math.radians(p.layout.tilt_deg)
    # resultants for the governing uniform patterns, whole module, ASD (0.6 W)
    area = g.area_ft2
    res = []
    for pat in w.patterns:
        n = 0.6 * (pat.pw_psf + pat.pl_psf) / 2 * area  # normal force, + = down
        res.append(P(name=pat.name, normal_lb=n, vertical_lb=-n * math.cos(th), horizontal_lb=n * math.sin(th)))
    return P(wind=w, snow=s, dead=d, resultants=res)
