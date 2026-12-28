"""DC-side checks: string sizing against the inverter, conductor sizing, voltage drop, wire take-off.

Code basis: NEC 2023 (adopted in Ohio in 2024), Article 690.
"""

from __future__ import annotations

import math

from .params import P


def _row(rows, item, check, value, limit, unit, kind="max", ref="", note=""):
    """kind 'max': value must be <= limit. 'min': value must be >= limit."""
    ratio = value / limit if kind == "max" else limit / value
    rows.append(P(group="Electrical", item=item, check=check, demand=float(value), capacity=float(limit), unit=unit,
                  ratio=float(ratio), kind=kind, ref=ref, note=note, combo=""))


def run(p: P, g: P) -> P:
    e, pn, inv = p.electrical, p.panel, p.inverter
    n = e.panels_per_string
    rows: list[P] = []
    out = P()

    def voc(t_c):
        return n * pn.voc_v * (1 + pn.tc_voc_pct_per_c / 100 * (t_c - 25))

    def vmp(t_cell):
        return n * pn.vmp_v * (1 + pn.tc_pmax_pct_per_c / 100 * (t_cell - 25))

    out.voc_stc = n * pn.voc_v
    out.voc_cold = voc(e.t_min_c)
    out.voc_record = voc(e.t_record_min_c)
    out.vmp_stc = n * pn.vmp_v
    out.vmp_hot = vmp(e.t_max_c + e.cell_rise_c)
    out.vmp_cold = vmp(e.t_min_c + 10)  # cold, sunny: cell about 10 C above ambient
    _row(rows, "String voltage", f"Voc at {e.t_min_c} C vs inverter over-voltage protection", out.voc_cold, inv.vdc_protect, "V",
         ref="NEC 690.7(A); EG4 spec sheet")
    _row(rows, "String voltage", f"Voc at record low {e.t_record_min_c} C vs inverter maximum", out.voc_record, inv.vdc_max, "V",
         ref="EG4 spec sheet")
    _row(rows, "String voltage", "Vmp, hot day, vs bottom of full-power MPPT window", out.vmp_hot, inv.mppt_full_power_v[0], "V", "min",
         ref="EG4 spec sheet")
    _row(rows, "String voltage", "Vmp, cold sunny day, vs top of MPPT window", out.vmp_cold, inv.mppt_full_power_v[1], "V",
         ref="EG4 spec sheet")
    out.max_panels_per_string = max(k for k in range(1, 30)
                                    if k * pn.voc_v * (1 + pn.tc_voc_pct_per_c / 100 * (e.t_min_c - 25)) <= inv.vdc_protect)

    bif = 1 + e.bifacial_current_gain_max
    out.isc_design = pn.isc_a * bif
    out.i_max = 1.25 * out.isc_design  # NEC 690.8(A)(1)
    out.i_conductor = 1.25 * out.i_max  # NEC 690.8(B)(1)
    _row(rows, "String current", "1.25 x Isc (with rear-side gain) vs MPPT short-circuit rating", out.i_max, inv.mppt_isc_a, "A",
         ref="NEC 690.8(A); EG4 spec sheet", note=f"one string per MPPT; rear-side gain taken as {100 * e.bifacial_current_gain_max:.0f} %")
    _row(rows, "String current", "Imp (with rear-side gain) vs MPPT usable current", pn.imp_a * bif, inv.mppt_rated_a, "A", ref="EG4 spec sheet")
    _row(rows, "String current", "1.25 x Isc vs module series fuse rating (no fuses needed)", out.i_max, pn.max_series_fuse_a, "A",
         ref="NEC 690.9(A)", note="single string per circuit: no source of backfeed current")
    _row(rows, "DC isolator", "1.25 x maximum current vs switch rating", out.i_conductor, e.isolator_rating_a, "A", ref="IMO manual, UL 508i table",
         note="each string through one pole in the positive and one in the negative")
    amp90 = 55.0  # NEC Table 310.16, 8 AWG copper, 90 C
    amp_term = {60: 40.0, 75: 50.0}[e.terminal_temp_c]
    ccc = 2 * e.strings // e.conduits
    fill_adj = 0.7 if 7 <= ccc <= 9 else (0.8 if 4 <= ccc <= 6 else 1.0)
    temp_adj = next(fac for limit, fac in ((30, 1.0), (35, 0.96), (40, 0.91), (45, 0.87), (50, 0.82)) if e.t_max_c <= limit)  # Table 310.15(B)(1), 90 C
    out.ccc_per_conduit, out.fill_adj, out.temp_adj = ccc, fill_adj, temp_adj
    out.ampacity_derated = amp90 * temp_adj * fill_adj
    _row(rows, "Conductors (8 AWG Cu)", f"maximum current vs derated ampacity ({ccc} conductors per conduit)", out.i_max, out.ampacity_derated, "A",
         ref="NEC 690.8(B)(2), 310.15")
    _row(rows, "Conductors (8 AWG Cu)", f"1.25 x maximum current vs {e.terminal_temp_c} C terminal ampacity", out.i_conductor, amp_term, "A",
         ref="NEC 690.8(B)(1), 110.14(C)")

    # lengths: each canopy has its isolator on a lane-side post and its own conduit to the building;
    # the west canopy's conduit also crosses the lane
    riser = 12.0
    one_way = riser + e.run_trench_ft + e.run_extra_ft
    out.home_run_one_way_ft = one_way
    out.home_run_longest_ft = one_way + e.lane_crossing_ft
    loop = 2 * out.home_run_longest_ft + e.string_return_ft
    r = loop / 1000 * e.r_ohm_per_kft
    out.loop_ft, out.loop_ohm = loop, r
    out.vdrop_v = pn.imp_a * (1 + e.bifacial_current_gain) * r
    out.vdrop_pct = 100 * out.vdrop_v / out.vmp_stc
    _row(rows, "Conductors (8 AWG Cu)", "voltage drop at full power, longest string", out.vdrop_pct, e.vdrop_target_pct, "%",
         note=f"{loop:.0f} ft loop, {r:.3f} ohm, Imp with {100 * e.bifacial_current_gain:.0f} % rear-side gain; target, not a code limit")

    half = e.strings / 2  # strings per canopy = strings returning in each colour
    net = e.strings * one_way + half * e.lane_crossing_ft + half * (e.string_return_ft + e.string_lead_ft)
    out.wire_net_per_color_ft = net
    out.wire_needed_per_color_ft = net * (1 + e.wire_waste_frac)
    out.wire_short_per_color_ft = max(0.0, out.wire_needed_per_color_ft - e.wire_owned_ft_per_color)
    out.wire_units_to_buy = math.ceil(out.wire_short_per_color_ft / 500)
    fixed = half * e.lane_crossing_ft + half * (e.string_return_ft + e.string_lead_ft)

    def trench_for(length_per_color):
        return (length_per_color / (1 + e.wire_waste_frac) - fixed) / e.strings - riser - e.run_extra_ft

    out.trench_max_with_owned_ft = trench_for(e.wire_owned_ft_per_color)
    out.trench_max_after_purchase_ft = trench_for(e.wire_owned_ft_per_color + 500 * out.wire_units_to_buy)
    out.egc_ft = e.conduits * one_way + e.lane_crossing_ft

    a_wire = math.pi / 4 * e.wire_od_in**2
    out.conduit_fill_in2 = ccc * a_wire + e.egc_area_in2
    _row(rows, "Conduit", f"fill, {ccc} x 8 AWG PV wire + {e.egc_awg} AWG ground in 1-1/2 in Schedule 80 PVC", out.conduit_fill_in2,
         e.conduit_fill_area_40pct_in2, "in2", ref="NEC Chapter 9 Tables 1 and 4, 40 %", note=f"wire diameter {e.wire_od_in} in assumed")
    out.egc = f"{e.egc_awg} AWG copper"
    out.mc4_pairs_needed = e.strings  # one field-made connector at each end of each string
    out.dc_kw_per_inverter = e.strings / inv.count * n * pn.pmax_w / 1000
    _row(rows, "Inverter loading", "array DC power per inverter vs recommended maximum", out.dc_kw_per_inverter * 1000, inv.pv_max_w, "W",
         ref="EG4 spec sheet")
    # temperature below which open-circuit voltage is above the top of the MPPT range (to confirm with the manufacturer)
    out.t_voc_above_mppt_c = 25 + (inv.mppt_full_power_v[1] / out.voc_stc - 1) / (pn.tc_voc_pct_per_c / 100)
    out.ac_nameplate_kw = inv.count * inv.ac_max_w / 1000
    out.rows = rows
    out.max_ratio = max(r_.ratio for r_ in rows)
    return out
