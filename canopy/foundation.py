"""Concrete pier checks: uplift, bearing, lateral embedment (IBC 2021 / OBC 2024 chapter 18)."""

from __future__ import annotations

import math

from .params import P


def embedment_required_ft(shear_lb: float, h_ft: float, dia_ft: float, lateral_psf_per_ft: float, doubled: bool = True) -> float:
    """IBC 1807.3.2.1 nonconstrained pole: required depth, iterated because S1 depends on depth."""
    if shear_lb <= 0:
        return 0.0
    d = 3.0
    for _ in range(100):
        s1 = lateral_psf_per_ft * (2 if doubled else 1) * min(d, 12.0) / 3
        a = 2.34 * shear_lb / (s1 * dia_ft)
        d_new = 0.5 * a * (1 + math.sqrt(1 + 4.36 * h_ft / a))
        if abs(d_new - d) < 1e-4:
            break
        d = 0.5 * (d + d_new)
    return d


WATER_PCF = 62.4


def pier(p: P, g: P, groundwater_at_grade: bool = False) -> P:
    """Weights and soil resistances of one pier. groundwater_at_grade adds `buoyant_weight_lb`: the pier's weight with
    the part below grade under water."""
    fd = p.foundation
    dia = fd.pier_dia_in / 12
    depth = fd.pier_depth_in / 12
    proj = g.z_pier_top / 12
    area = math.pi * dia**2 / 4
    weight = area * (depth + proj) * fd.concrete_pcf
    # no skin friction above the frost line, nor against the smooth form tube, whichever reaches deeper
    no_grip = max(fd.ignore_top_soil_in, fd.form_tube_length_in - g.z_pier_top)
    eff = max(depth - no_grip / 12, 0)
    friction = fd.soil_cohesion_psf * math.pi * dia * eff
    net_weight = area * depth * (fd.concrete_pcf - fd.soil_pcf) + area * proj * fd.concrete_pcf
    out = P(dia_ft=dia, depth_ft=depth, area_ft2=area, weight_lb=weight, friction_lb=friction, net_weight_lb=net_weight,
            bearing_lb=fd.soil_bearing_psf * area, volume_ft3=area * (depth + proj), no_grip_in=no_grip)
    if groundwater_at_grade:
        out.buoyant_weight_lb = weight - area * depth * WATER_PCF
    return out


def cage(p: P, g: P) -> P:
    """Reinforcing cage of one pier: tie elevations (z, inches, grade = 0) and vertical bar length."""
    fd = p.foundation
    top, bot = g.z_pier_top - fd.rebar_top_cover_in, -fd.pier_depth_in + fd.rebar_cover_in
    ties, z = [], top
    while z > bot:
        ties.append(z)
        z -= fd.rebar_tie_top_spacing_in if len(ties) < fd.rebar_tie_top_count else fd.rebar_tie_spacing_in
    return P(tie_z=ties, vertical_top=top, vertical_bot=bot, vertical_len_in=top - bot)
