"""NDS 2018 allowable stress design checks for sawn lumber members and dowel connections."""

from __future__ import annotations

import math
import tomllib
from functools import lru_cache

from .geometry import SECTIONS
from .params import ROOT, P, _wrap


@lru_cache(maxsize=1)
def materials() -> P:
    with open(ROOT / "design" / "materials.toml", "rb") as f:
        return _wrap(tomllib.load(f))


def section(name: str, plies: int = 1) -> P:
    """Section properties, inches. Strong axis x (bending about the thickness direction)."""
    t, d = SECTIONS[name]
    b = t * plies
    return P(name=name, plies=plies, b=b, d=d, a=b * d, sx=b * d**2 / 6, ix=b * d**3 / 12,
             sy=plies * d * t**2 / 6, iy=plies * d * t**3 / 12,  # plies not composite about the weak axis
             j=plies * torsion_constant(t, d))  # plies not composite in torsion


def torsion_constant(b: float, d: float) -> float:
    """Saint-Venant torsion constant of a solid rectangle, in4 (Roark): 0.1406 b^4 for a square."""
    s, ln = sorted((b, d))
    return ln * s**3 * (1 / 3 - 0.21 * s / ln * (1 - s**4 / (12 * ln**4)))


def slip_modulus(d: float) -> float:
    """Load-slip modulus of one dowel fastener in a wood-to-wood joint, lb/in per shear plane (NDS 11.3.6)."""
    return 180000 * d**1.5


def adjusted(name: str, cd: float) -> P:
    """Adjusted design values (psi) before stability factors."""
    m = materials()
    v, w = m.lumber[name], m.wet_service
    if v.get("timber"):
        cm = P(fb=w.timber_all, ft=w.timber_all, fv=w.timber_all, fc_perp=w.timber_all, fc=w.timber_all, e=w.timber_all)
    else:
        cm = P(fb=1.0 if v.fb <= w.fb_limit else w.fb, ft=w.ft, fv=w.fv, fc_perp=w.fc_perp,
               fc=1.0 if v.fc <= w.fc_limit else w.fc, e=w.e)
    return P(fb=v.fb * cd * cm.fb, ft=v.ft * cd * cm.ft, fv=v.fv * cd * cm.fv, fc_perp=v.fc_perp * cm.fc_perp,
             fc=v.fc * cd * cm.fc, e=v.e * cm.e, emin=v.emin * cm.e, cfu=v.cfu, cm=cm)


def beam_buckling_stress(emin: float, b: float, d: float, lu: float) -> float:
    """FbE, NDS 3.3.3.8: the critical buckling design value for bending. Infinite where the section cannot roll over."""
    if d <= b or lu <= 0:
        return math.inf
    # NDS Table 3.3.3, uniformly distributed load on a single span
    le = 2.06 * lu if lu / d < 7 else 1.63 * lu + 3 * d if lu / d <= 14.3 else 1.84 * lu
    rb = math.sqrt(le * d / b**2)
    assert rb <= 50, f"slenderness RB = {rb:.1f} exceeds 50"
    return 1.20 * emin / rb**2


def beam_stability(fb_star: float, emin: float, b: float, d: float, lu: float) -> float:
    """CL, NDS 3.3.3. lu = unbraced length of the compression edge, inches."""
    fbe = beam_buckling_stress(emin, b, d, lu)
    if math.isinf(fbe):
        return 1.0
    r = fbe / fb_star
    return (1 + r) / 1.9 - math.sqrt(((1 + r) / 1.9) ** 2 - r / 0.95)


def column_stability(fc_star: float, emin: float, le_over_d: float, c: float = 0.8) -> tuple[float, float]:
    """(Cp, FcE), NDS 3.7.1."""
    if le_over_d <= 0:
        return 1.0, math.inf
    assert le_over_d <= 50, f"le/d = {le_over_d:.1f} exceeds 50"
    fce = 0.822 * emin / le_over_d**2
    r = fce / fc_star
    cp = (1 + r) / (2 * c) - math.sqrt(((1 + r) / (2 * c)) ** 2 - r / c)
    return cp, fce


def member_check(name: str, plies: int, cd: float, *, axial: float = 0.0, mx: float = 0.0, my: float = 0.0,
                 v: float = 0.0, lu_x: float = 0.0, le_x: float = 0.0, le_y: float = 0.0, net_factor: float = 1.0,
                 net_sx: float | None = None, net_sy: float | None = None, cr: float = 1.0, stability_b: float | None = None) -> P:
    """Stress interaction for one load combination.

    axial: lb, compression positive. mx, my: lb-in about the strong and weak axis.
    lu_x: unbraced length for lateral-torsional buckling. le_x, le_y: effective column
    lengths for buckling in the strong and weak direction. net_factor: net / gross
    section at the critical point (notches, bolt holes); net_sx / net_sy override it for
    the two section moduli. cr: repetitive member factor on Fb (NDS 4.3.9). stability_b: breadth used for
    lateral stability, when the plies of a built-up member are not to be counted as one piece.
    """
    s = section(name, plies)
    f = adjusted(name, cd)
    a = s.a * net_factor
    sx = s.sx * (net_factor if net_sx is None else net_sx)
    sy = s.sy * (net_factor if net_sy is None else net_sy)
    fbx_star = f.fb * cr
    b_st = s.b if stability_b is None else stability_b
    cl = beam_stability(fbx_star, f.emin, b_st, s.d, lu_x)
    rb_fbe = beam_buckling_stress(f.emin, b_st, s.d, lu_x)
    fbx = fbx_star * cl
    fby = f.fb * f.cfu * cr
    fb1, fb2 = abs(mx) / sx, abs(my) / sy
    out = P(fb1=fb1, fb2=fb2, fbx_allow=fbx, fby_allow=fby, cl=cl, fv=1.5 * abs(v) / a, fv_allow=f.fv)
    out.shear_ratio = out.fv / out.fv_allow
    if axial > 0:  # compression
        fc = axial / a
        cpx, fce1 = column_stability(f.fc, f.emin, le_x / s.d)
        cpy, fce2 = column_stability(f.fc, f.emin, le_y / s.b)
        cp = min(cpx, cpy)
        t3 = 1 - fc / fce2 - (fb1 / rb_fbe) ** 2
        if fc >= fce1 or fc >= fce2 or t3 <= 0:
            ratio = math.inf  # beyond elastic buckling: fails
        else:
            # the interaction squares the axial term; a member in compression alone is governed by fc / Fc' itself
            ratio = max((fc / (f.fc * cp)) ** 2 + fb1 / (fbx * (1 - fc / fce1)) + fb2 / (fby * t3), fc / (f.fc * cp))
        out.update(fc=fc, fc_allow=f.fc * cp, cp=cp)
    else:  # tension or none
        ft = -axial / a
        ratio = ft / f.ft + fb1 / fbx_star + fb2 / fby
        # compression edge: strong-axis bending close to rolling over magnifies the weak-axis term (NDS 3.9.2 with no axial load)
        t3 = 1 - (fb1 / rb_fbe) ** 2
        ratio = max(ratio, math.inf if t3 <= 0 else (fb1 - ft) / fbx + fb2 / (fby * t3))
        out.update(ft=ft, ft_allow=f.ft)
    out.ratio = ratio
    return out


# ---- dowel-type connections, NDS chapter 12 ------------------------------------

def dowel_bearing(d: float, angle_deg: float, g: float | None = None) -> float:
    """Fe (psi) at an angle to grain, Hankinson (NDS 12.3.4)."""
    g = materials().general.specific_gravity if g is None else g
    fpar = 11200 * g
    fperp = 6100 * g**1.45 / math.sqrt(d)
    t = math.radians(angle_deg)
    return fpar * fperp / (fpar * math.sin(t) ** 2 + fperp * math.cos(t) ** 2)


def bolt_z(d: float, lm: float, ls: float, angle_m: float, angle_s: float, double_shear: bool, fyb: float | None = None) -> P:
    """Reference lateral design value Z (lb) of one bolt, NDS Table 12.3.1A yield limit equations.

    lm, ls: main and side member thickness. angle_*: load-to-grain angle in each member.
    """
    fyb = materials().general.bolt_fyb if fyb is None else fyb
    fem, fes = dowel_bearing(d, angle_m), dowel_bearing(d, angle_s)
    return _yield_modes(d, lm, ls, fem, fes, 1 + 0.25 * max(angle_m, angle_s) / 90, fyb, double_shear)


def _yield_modes(d, lm, ls, fem, fes, kth, fyb, double_shear) -> P:
    """The yield limit equations of NDS Table 12.3.1A for given bearing strengths of the main and side members."""
    re, rt = fem / fes, lm / ls
    k1 = (math.sqrt(re + 2 * re**2 * (1 + rt + rt**2) + rt**2 * re**3) - re * (1 + rt)) / (1 + re)
    k2 = -1 + math.sqrt(2 * (1 + re) + 2 * fyb * (1 + 2 * re) * d**2 / (3 * fem * lm**2))
    k3 = -1 + math.sqrt(2 * (1 + re) / re + 2 * fyb * (2 + re) * d**2 / (3 * fem * ls**2))
    root = math.sqrt(2 * fem * fyb / (3 * (1 + re)))
    if double_shear:
        modes = {"Im": d * lm * fem / (4 * kth), "Is": 2 * d * ls * fes / (4 * kth),
                 "IIIs": 2 * k3 * d * ls * fem / ((2 + re) * 3.2 * kth), "IV": 2 * d**2 / (3.2 * kth) * root}
    else:
        modes = {"Im": d * lm * fem / (4 * kth), "Is": d * ls * fes / (4 * kth), "II": k1 * d * ls * fes / (3.6 * kth),
                 "IIIm": k2 * d * lm * fem / ((1 + 2 * re) * 3.2 * kth), "IIIs": k3 * d * ls * fem / ((2 + re) * 3.2 * kth),
                 "IV": d**2 / (3.2 * kth) * root}
    mode = min(modes, key=modes.get)
    return P(z=modes[mode], mode=mode, modes=modes)


FE_STEEL = 1.5 * 58000  # dowel bearing strength of ASTM A36 plate, psi (1.5 Fu; the 87,000 psi of NDS Tables 12B and 12G)


def bolt_z_steel(d: float, wood_t: float, steel_t: float, angle: float, plates: str) -> P:
    """Reference Z (lb) of one bolt joining wood to A36 plate, angle: load to grain in the wood.
    plates: "one side" (single shear, wood main member), "both sides" (double shear, wood main member) or "middle"
    (double shear, one plate between two pieces of wood_t each)."""
    fyb, few, kth = materials().general.bolt_fyb, dowel_bearing(d, angle), 1 + 0.25 * angle / 90
    if plates == "middle":
        return _yield_modes(d, steel_t, wood_t, FE_STEEL, few, kth, fyb, True)
    assert plates in ("one side", "both sides"), plates
    return _yield_modes(d, wood_t, steel_t, few, FE_STEEL, kth, fyb, plates == "both sides")


def bolt_allow(d, lm, ls, angle_m, angle_s, double_shear, cd=1.6, n=1, cm=None) -> float:
    """Adjusted capacity (lb) of n bolts in wet service. cm overrides the usual wet-service factor."""
    cm = materials().wet_service.bolt if cm is None else cm
    return n * bolt_z(d, lm, ls, angle_m, angle_s, double_shear).z * cd * cm


def row_spacing_min(d: float, lm: float, ls_total: float) -> float:
    """Least spacing between rows of bolts loaded across the grain, NDS Table 12.5.1D. l/D uses the shorter of
    the bolt's length in the main member and its total length in the side members."""
    ln = min(lm, ls_total)
    if ln / d <= 2:
        return 2.5 * d
    return (5 * ln + 10 * d) / 8 if ln / d < 6 else 5 * d


def connection_shear_allow(name: str, cd: float, de: float, within_5d: bool, plies: int = 1) -> float:
    """Adjusted shear capacity (lb) of a member where bolts load it across the grain, NDS 3.4.3.3.

    de: from the loaded edge of the member to the centre of the bolt farthest from that edge (the member depth
    less the distance from the unloaded edge to the nearest bolt). within_5d: the connection is closer than five
    member depths to the end of the member, rule (a), which adds the factor (de/d)^2; otherwise rule (b).
    """
    t, d = SECTIONS[name]
    v = 2 / 3 * adjusted(name, cd).fv * t * plies * de
    return v * (de / d) ** 2 if within_5d else v


def lag_withdrawal(d: float, thread_in: float, cd: float = 1.6) -> float:
    """Adjusted withdrawal capacity (lb), NDS 12.2.1, wet service."""
    m = materials()
    return 1800 * m.general.specific_gravity**1.5 * d**0.75 * thread_in * cd * m.wet_service.lag_withdrawal


def group_action(d: float, n: int, spacing: float, ea_main: float, ea_side: float) -> float:
    """Cg for n dowels in a row, wood-to-wood, NDS Eq. 11.3-1."""
    if n <= 1:
        return 1.0
    gamma = 180000 * d**1.5
    u = 1 + gamma * spacing / 2 * (1 / ea_main + 1 / ea_side)
    m = u - math.sqrt(u**2 - 1)
    r = min(ea_side / ea_main, ea_main / ea_side)
    return m * (1 - m ** (2 * n)) / (n * ((1 + r * m**n) * (1 + m) - 1 + m ** (2 * n))) * (1 + r) / (1 - m)


def nail_z(d: float, ls: float, length: float, g: float | None = None) -> P:
    """Reference lateral design value Z (lb) of one nail in single shear, NDS Table 12.3.1A (D < 0.25 in).

    ls: side member thickness; the nail penetrates length - ls into the main member.
    """
    m = materials()
    g = m.general.specific_gravity if g is None else g
    fe = 16600 * g**1.84
    fyb = m.general.nail_fyb
    kd = 2.2 if d <= 0.17 else 10 * d + 0.5
    lm = length - ls
    assert lm >= 6 * d, "nail penetration below 6 diameters"
    re, rt = 1.0, lm / ls
    k1 = (math.sqrt(re + 2 * re**2 * (1 + rt + rt**2) + rt**2 * re**3) - re * (1 + rt)) / (1 + re)
    k2 = -1 + math.sqrt(2 * (1 + re) + 2 * fyb * (1 + 2 * re) * d**2 / (3 * fe * lm**2))
    k3 = -1 + math.sqrt(2 * (1 + re) / re + 2 * fyb * (2 + re) * d**2 / (3 * fe * ls**2))
    modes = {"Im": d * lm * fe / kd, "Is": d * ls * fe / kd, "II": k1 * d * ls * fe / kd,
             "IIIm": k2 * d * lm * fe / ((1 + 2 * re) * kd), "IIIs": k3 * d * ls * fe / ((2 + re) * kd),
             "IV": d**2 / kd * math.sqrt(2 * fe * fyb / (3 * (1 + re)))}
    mode = min(modes, key=modes.get)
    z = modes[mode] * min(1.0, lm / (10 * d))  # penetration factor, NDS 12.1.6.5 (2018: built into the minimum penetration)
    return P(z=z, mode=mode, modes=modes, penetration=lm)


def notched_shear_allow(name: str, cd: float, notch_depth: float) -> float:
    """Adjusted shear capacity (lb) of a member notched on the bearing face at a support, NDS 3.4.3.2(a)."""
    b, d = SECTIONS[name]
    dn = d - notch_depth
    return 2 / 3 * adjusted(name, cd).fv * b * dn * (dn / d) ** 2


def torsion_stress(name: str, torque: float) -> float:
    """Maximum shear stress (psi) from torsion on a solid rectangular section (Saint-Venant)."""
    b, d = sorted(SECTIONS[name])
    k = {1.0: 0.208}.get(round(d / b, 3))
    if k is None:  # Roark: tau = T (3 + 1.8 b/d) / (b^2 d)
        return torque * (3 + 1.8 * b / d) / (b**2 * d)
    return torque / (k * b**3)
